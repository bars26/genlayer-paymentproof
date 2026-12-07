# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""PaymentProof: did this ERC-20 payment on Base really happen, and is it final?

"Pay on Base, unlock on GenLayer" needs one fact a GenLayer contract cannot see: that a given transaction moved a
given token from one address to another, succeeded, and sits in a block that can no longer be reorganised. A payer's
screenshot proves nothing, a block explorer is one more party to trust, and a receipt from a node that is still
behind (or a block that is later dropped) can be wrong.

Here every validator reads the transaction receipt and Base Sepolia's finalized head itself, from two independent RPC
operators, and code turns the answers into one summary: the status, the block and its hash, and every Transfer event of
the token in that transaction (log index, from, to, amount). The two operators must give the same summary, and every
validator must arrive at the same one. Only a successful transaction in a block at or below both operators' head of the
tag fixed at deployment ("finalized", which no reorg can undo, or "safe", already posted to L1) is FINAL; until then it
is PENDING and can be proven again. A final result never changes.

Each Transfer of the token becomes a payment with a stable id, "<tx hash>:<log index>", that any GenLayer contract can
read in a deterministic view, so a consumer needs no nondet step of its own:

    get_payment(payment_id)  ->  {token, from, to, amount, block, tx}
    is_paid(payment_id, token, to, min_amount)  ->  bool

Because a GenLayer account and a Base account made from the same key have the same address, a consumer can also ask
that the payer is the one calling it (see contracts/paid_access.py). Consumers keep their own list of payments they
have used, so one payment cannot unlock the same thing twice.
"""

import json
import re
from dataclasses import dataclass

from genlayer import *

_Err = gl.vm.UserError

RPCS = ("https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com")  # two operators: Base and Allnodes
CHAIN_ID = "0x14a34"  # 84532, Base Sepolia
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"  # Transfer(address,address,uint256)
MAX_TRANSFERS = 16  # a payment transaction moves the token a few times at most
HEADS = ("finalized", "safe")
RETRY_SECONDS = 60  # a transaction that is not final yet can be proven again a minute later
_LIST_MAX = 25
_HEADERS = {"content-type": "application/json",
            "user-agent": "PaymentProof/1.0 (GenLayer; github.com/bars26/genlayer-paymentproof)"}

# outcomes
FINAL = "final"  # succeeded, in a finalized block; its transfers of the token are payments
FAILED = "failed"  # in a finalized block, but reverted: moved nothing
PENDING = "pending"  # mined, but not below both operators' finalized head yet
NOT_FOUND = "not_found"  # neither operator knows the transaction
UNREADABLE = "unreadable"  # an operator failed, answered for another chain, or the two disagree
DONE = (FINAL, FAILED)


def _plus(v, n: int) -> u256:
    return u256(int(v) + n)


def _days(day: str) -> int:
    y, m, d = int(day[0:4]), int(day[5:7]), int(day[8:10])
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045 - 2440588


def seconds(iso: str) -> int:
    return _days(iso[:10]) * 86400 + int(iso[11:13]) * 3600 + int(iso[14:16]) * 60 + int(iso[17:19])


def norm_address(raw, what: str = "address") -> str:
    a = str(raw or "").strip().lower()
    if not re.match(r"^0x[0-9a-f]{40}$", a):
        raise _Err(f"{what} must be 0x and 40 hex digits")
    return a


def norm_tx(raw) -> str:
    t = str(raw or "").strip().lower()
    if not re.match(r"^0x[0-9a-f]{64}$", t):
        raise _Err("tx_hash must be 0x and 64 hex digits")
    return t


def batch(tx_hash: str, head: str = "finalized") -> str:
    return json.dumps([
        {"jsonrpc": "2.0", "id": 1, "method": "eth_chainId", "params": []},
        {"jsonrpc": "2.0", "id": 2, "method": "eth_getTransactionReceipt", "params": [tx_hash]},
        {"jsonrpc": "2.0", "id": 3, "method": "eth_getBlockByNumber", "params": [head, False]},
    ])


def _hex_int(v) -> int:
    if not isinstance(v, str) or not re.match(r"^0x[0-9a-fA-F]{1,64}$", v):
        raise ValueError("not a hex number")
    return int(v, 16)


def _topic_address(t) -> str:
    if not isinstance(t, str) or not re.match(r"^0x0{24}[0-9a-fA-F]{40}$", t):
        raise ValueError("not an address topic")
    return "0x" + t[26:].lower()


def summarize(body: str, tx_hash: str, token: str) -> dict:
    """One operator's answer to batch() as a summary. Raises if the answer is malformed or an RPC part failed."""
    got = {r.get("id"): r for r in json.loads(body)}
    for i in (1, 2, 3):
        if i not in got or "error" in got[i] or "result" not in got[i]:
            raise ValueError(f"part {i} failed")
    chain, rc, head = got[1]["result"], got[2]["result"], got[3]["result"]
    finalized = _hex_int((head or {}).get("number"))
    if rc is None:
        return {"chain": chain, "found": False, "finalized": finalized}
    if str(rc.get("transactionHash", "")).lower() != tx_hash:
        raise ValueError("receipt for another transaction")
    transfers = []
    for log in rc.get("logs") or []:
        topics = log.get("topics") or []
        if str(log.get("address", "")).lower() != token or len(topics) != 3 or str(topics[0]).lower() != TRANSFER:
            continue
        if log.get("removed"):
            raise ValueError("removed log")
        transfers.append({"log_index": _hex_int(log.get("logIndex")), "from": _topic_address(topics[1]),
                          "to": _topic_address(topics[2]), "amount": _hex_int(log.get("data"))})
    if len(transfers) > MAX_TRANSFERS:
        raise ValueError("too many transfers")
    return {"chain": chain, "found": True, "finalized": finalized, "status": _hex_int(rc.get("status")),
            "block": _hex_int(rc.get("blockNumber")), "block_hash": str(rc.get("blockHash", "")).lower(),
            "payer": str(rc.get("from", "")).lower(), "transfers": sorted(transfers, key=lambda t: t["log_index"])}


def judge(answers: list, head: str = "finalized") -> dict:
    """The outcome, from both operators' summaries. Code decides it all; validators must match it exactly. Each
    operator's own finalized head is used only to say whether the block is final; it is not part of the result."""
    if not answers or any(a is None for a in answers):
        return {"outcome": UNREADABLE, "why": "an RPC operator did not answer"}
    if any(a["chain"] != CHAIN_ID for a in answers):
        return {"outcome": UNREADABLE, "why": "an RPC operator answered for another chain"}
    if not any(a["found"] for a in answers):
        return {"outcome": NOT_FOUND, "why": "no operator knows this transaction"}
    if not all(a["found"] for a in answers):
        return {"outcome": PENDING, "why": "one operator does not have the transaction yet"}
    core = [{k: v for k, v in a.items() if k not in ("finalized", "chain")} for a in answers]
    if any(c != core[0] for c in core):
        return {"outcome": UNREADABLE, "why": "the RPC operators disagree about the receipt"}
    s = core[0]
    if any(s["block"] > a["finalized"] for a in answers):
        return {"outcome": PENDING, "why": f"the block is not {head} yet"}
    if s["status"] != 1:
        return {"outcome": FAILED, "block": s["block"], "block_hash": s["block_hash"], "payer": s["payer"],
                "transfers": [], "why": "the transaction reverted"}
    return {"outcome": FINAL, "block": s["block"], "block_hash": s["block_hash"], "payer": s["payer"],
            "transfers": s["transfers"],
            "why": f"final; {len(s['transfers'])} transfer(s) of the token" if s["transfers"] else
                   "final, but it moved none of this token"}


def read_receipt(tx_hash: str, token: str, head: str) -> dict:
    """Run by every validator: both operators, then judge()."""
    answers = []
    for url in RPCS:
        try:
            res = gl.nondet.web.post(url, body=batch(tx_hash, head), headers=_HEADERS)
            body = res.body.decode("utf-8") if isinstance(res.body, (bytes, bytearray)) else res.body
            answers.append(summarize(body, tx_hash, token))
        except Exception:
            answers.append(None)
    return judge(answers, head)


@allow_storage
@dataclass
class Proof:
    key: str  # "tx|token"
    n: u256
    attempts: u256
    result_json: str  # the latest judge() result
    at: str  # when it was read


class PaymentProof(gl.Contract):
    head: str  # the block tag a payment must be at or below: "finalized" or "safe"
    proofs: TreeMap[str, Proof]
    order: TreeMap[str, str]  # "n" -> proof key
    payments: TreeMap[str, str]  # "<tx>:<log index>" -> JSON payment
    payment_order: TreeMap[str, str]  # "n" -> payment id
    count: u256
    n_payments: u256
    outcomes: TreeMap[str, u256]

    def __init__(self, head: str):
        """head: "finalized" (no reorg can undo it; on Base Sepolia it can lag hours) or "safe" (posted to L1)."""
        if head not in HEADS:
            raise _Err("head must be finalized or safe")
        self.head = head
        self.count, self.n_payments = u256(0), u256(0)

    def _now(self) -> str:
        return gl.message_raw["datetime"][:19]

    def _read(self, tx_hash: str, token: str) -> dict:
        head = self.head

        def run() -> str:
            return json.dumps(read_receipt(tx_hash, token, head), sort_keys=True)

        def validator_fn(leader) -> bool:
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return leader.calldata == run()
            except Exception:
                return False

        return json.loads(gl.vm.run_nondet(run, validator_fn))

    @gl.public.write
    def prove(self, tx_hash: str, token: str) -> str:
        """Anyone: validators read transaction `tx_hash` on Base Sepolia and record its transfers of `token`. A FINAL
        or FAILED result is permanent; anything else can be proven again a minute later. Returns the result."""
        tx_hash, token = norm_tx(tx_hash), norm_address(token, "token")
        key = f"{tx_hash}|{token}"
        now = self._now()
        p = self.proofs.get(key)
        if p is not None:
            last = json.loads(p.result_json)
            if last["outcome"] in DONE:
                raise _Err(f"already proven: {last['outcome']}")
            if seconds(now) - seconds(p.at) < RETRY_SECONDS:
                raise _Err("this transaction was read less than a minute ago")
        r = self._read(tx_hash, token)
        if p is None:
            p = Proof(key=key, n=self.count, attempts=u256(0), result_json="", at="")
            self.order[str(int(self.count))] = key
            self.count = _plus(self.count, 1)
        p.attempts = _plus(p.attempts, 1)
        p.result_json, p.at = json.dumps(r, sort_keys=True), now
        self.proofs[key] = p
        if r["outcome"] == FINAL:
            for t in r["transfers"]:
                pid = f"{tx_hash}:{t['log_index']}"
                self.payments[pid] = json.dumps({"id": pid, "tx": tx_hash, "token": token, "from": t["from"],
                                                 "to": t["to"], "amount": t["amount"], "block": r["block"],
                                                 "payer": r["payer"], "proven_at": now}, sort_keys=True)
                self.payment_order[str(int(self.n_payments))] = pid
                self.n_payments = _plus(self.n_payments, 1)
        self.outcomes[r["outcome"]] = _plus(self.outcomes.get(r["outcome"], u256(0)), 1)
        return json.dumps(dict(r, tx=tx_hash, token=token, at=now), sort_keys=True)

    @gl.public.view
    def get_proof(self, tx_hash: str, token: str) -> str:
        try:
            p = self.proofs.get(f"{norm_tx(tx_hash)}|{norm_address(token, 'token')}")
        except Exception:
            return "null"
        if p is None:
            return "null"
        return json.dumps({"key": p.key, "attempts": int(p.attempts), "at": p.at, "result": json.loads(p.result_json)},
                          sort_keys=True)

    @gl.public.view
    def get_payment(self, payment_id: str) -> str:
        """{id, tx, token, from, to, amount, block, payer, proven_at}, or null. Amounts in the token's smallest unit."""
        return self.payments.get(str(payment_id or "").strip().lower(), "null")

    @gl.public.view
    def is_paid(self, payment_id: str, token: str, to: str, min_amount: int) -> bool:
        raw = self.payments.get(str(payment_id or "").strip().lower())
        if raw is None:
            return False
        p = json.loads(raw)
        return (p["token"] == str(token or "").strip().lower() and p["to"] == str(to or "").strip().lower()
                and p["amount"] >= int(min_amount))

    @gl.public.view
    def list_payments(self, start: int, limit: int) -> str:
        total = int(self.n_payments)
        a = max(0, int(start))
        b = min(total, a + max(0, min(int(limit), _LIST_MAX)))
        return json.dumps({"total": total, "next": b,
                           "payments": [json.loads(self.payments[self.payment_order[str(i)]]) for i in range(a, b)]})

    @gl.public.view
    def list_proofs(self, start: int, limit: int) -> str:
        total = int(self.count)
        a = max(0, int(start))
        b = min(total, a + max(0, min(int(limit), _LIST_MAX)))
        out = []
        for i in range(a, b):
            p = self.proofs[self.order[str(i)]]
            r = json.loads(p.result_json)
            out.append({"key": p.key, "outcome": r["outcome"], "attempts": int(p.attempts), "at": p.at})
        return json.dumps({"total": total, "next": b, "proofs": out})

    @gl.public.view
    def stats(self) -> str:
        return json.dumps({"head": self.head, "proofs": int(self.count), "payments": int(self.n_payments),
                           "outcomes": {k: int(self.outcomes.get(k, u256(0))) for k in
                                        (FINAL, FAILED, PENDING, NOT_FOUND, UNREADABLE)}}, sort_keys=True)
