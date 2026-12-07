# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""PaidAccess: an example consumer of PaymentProof.

A merchant sells time-limited access passes on GenLayer for USDC paid on Base. The buyer sends USDC to the merchant's
Base address from their own wallet, has PaymentProof prove the transaction, then calls redeem(payment_id) here from
the same key. The pass is granted only if the payment is final, in the right token, to the merchant, at least the
price, made by the caller (a GenLayer account and a Base account from one key share one address), and never redeemed
before. The contract never reads Base itself: it trusts one deterministic view of PaymentProof.
"""

import json
import re

from genlayer import *

_Err = gl.vm.UserError
_DAY = 86400


def _iso_seconds(iso: str) -> int:
    y, m, d = int(iso[0:4]), int(iso[5:7]), int(iso[8:10])
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    days = d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045 - 2440588
    return days * _DAY + int(iso[11:13]) * 3600 + int(iso[14:16]) * 60 + int(iso[17:19])


def iso_of(secs: int) -> str:
    """Unix seconds -> '2026-12-07T20:00:00' (UTC), without datetime."""
    days, rest = secs // _DAY, secs % _DAY
    j = days + 2440588 + 32044
    g, dg = j // 146097, j % 146097
    c = (dg // 36524 + 1) * 3 // 4
    dc = dg - c * 36524
    b, db = dc // 1461, dc % 1461
    a = (db // 365 + 1) * 3 // 4
    da = db - a * 365
    y = g * 400 + c * 100 + b * 4 + a
    m = (da * 5 + 308) // 153 - 2
    d = da - (m + 4) * 153 // 5 + 122
    year, month, day = y - 4800 + (m + 2) // 12, (m + 2) % 12 + 1, d + 1
    return f"{year:04d}-{month:02d}-{day:02d}T{rest // 3600:02d}:{rest % 3600 // 60:02d}:{rest % 60:02d}"


def _addr(raw, what: str) -> str:
    a = str(raw or "").strip().lower()
    if not re.match(r"^0x[0-9a-f]{40}$", a):
        raise _Err(f"{what} must be an address")
    return a


class PaidAccess(gl.Contract):
    proof: Address  # the PaymentProof contract
    token: str
    merchant: str  # where buyers pay, on Base
    price: u256  # per pass, in the token's smallest unit
    pass_days: u256
    used: TreeMap[str, str]  # payment id -> buyer
    passes: TreeMap[str, str]  # buyer -> ISO time the pass runs until
    sold: u256

    def __init__(self, proof: str, token: str, merchant: str, price: int, pass_days: int):
        self.proof = Address(proof)
        self.token, self.merchant = _addr(token, "token"), _addr(merchant, "merchant")
        if not 0 < int(price) < 10**30 or not 1 <= int(pass_days) <= 366:
            raise _Err("price must be positive and pass_days 1 to 366")
        self.price, self.pass_days, self.sold = u256(int(price)), u256(int(pass_days)), u256(0)

    @gl.public.write
    def redeem(self, payment_id: str) -> str:
        """The buyer redeems one proven payment for a pass (or extends theirs). Returns the time the pass runs until."""
        pid = str(payment_id or "").strip().lower()
        if not re.match(r"^0x[0-9a-f]{64}:[0-9]{1,6}$", pid):
            raise _Err("payment_id must be <tx hash>:<log index>, as PaymentProof lists it")
        if pid in self.used:
            raise _Err("this payment was already redeemed")
        raw = gl.get_contract_at(self.proof).view().get_payment(pid)
        p = json.loads(raw)
        if p is None:
            raise _Err("PaymentProof has no final payment with this id: prove the transaction first")
        buyer = gl.message.sender_address.as_hex.lower()
        for ok, why in ((p["token"] == self.token, "the payment is in another token"),
                        (p["to"] == self.merchant, "the payment went to someone else"),
                        (p["amount"] >= int(self.price), "the payment is below the price"),
                        (p["from"] == buyer, "only the account that paid can redeem the payment")):
            if not ok:
                raise _Err(why)
        now_iso = gl.message_raw["datetime"][:19]
        now = _iso_seconds(now_iso)
        start = max(now, _iso_seconds(self.passes[buyer])) if buyer in self.passes else now
        until = start + int(self.pass_days) * _DAY
        iso = iso_of(until)
        self.passes[buyer] = iso
        self.used[pid] = buyer
        self.sold = u256(int(self.sold) + 1)
        return iso

    @gl.public.view
    def pass_until(self, account: str) -> str:
        return self.passes.get(str(account or "").strip().lower(), "")

    @gl.public.view
    def has_pass(self, account: str) -> bool:
        until = self.passes.get(str(account or "").strip().lower())
        return until is not None and until > gl.message_raw["datetime"][:19]

    @gl.public.view
    def redeemed_by(self, payment_id: str) -> str:
        return self.used.get(str(payment_id or "").strip().lower(), "")

    @gl.public.view
    def config(self) -> str:
        return json.dumps({"proof": self.proof.as_hex, "token": self.token, "merchant": self.merchant,
                           "price": int(self.price), "pass_days": int(self.pass_days), "sold": int(self.sold)})
