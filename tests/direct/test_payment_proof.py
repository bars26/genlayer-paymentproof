"""Direct-mode tests for PaymentProof and the PaidAccess example consumer."""

import json
import re
import sys

import pytest

from tests.direct.conftest import (ACCESS_PATH, APPROVE, ESCROW, FINALIZED, NOW, PROOF_PATH, REFUND, SETTLE, SHOW,
                                   SPONSOR, USDC, answer, at, receipt, serve)

RELAYER = "0xd879c461273bf091f15e315e5c8a9126ce9ce174"
LATER = "2026-12-07T20:01:30Z"
BLOCK = 0x417A72C
PAY = f"{SETTLE}:1"
OTHER_TOKEN = "0x" + "77" * 20


@pytest.fixture(scope="module")
def pure():
    source = open(PROOF_PATH).read()
    ns = dict(re=re, json=json, u256=int, _Err=ValueError)
    exec(source[source.index("RPCS = "):source.index("def read_receipt")], ns)
    return ns


@pytest.fixture
def p(direct_vm, direct_deploy, direct_alice):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    return direct_deploy(PROOF_PATH, "finalized")


def prove(vm, c, a=None, b=None, tx=SETTLE, token=USDC, **kw):
    serve(vm, a, b, **kw)
    return json.loads(c.prove(tx, token))


# --- plain functions ---------------------------------------------------------------------------------------------


def test_a_real_settlement_summarizes_to_one_transfer(pure):
    s = pure["summarize"](answer().decode(), SETTLE, USDC)
    assert s["found"] and s["status"] == 1 and s["block"] == BLOCK and s["payer"] == RELAYER
    assert s["transfers"] == [{"log_index": 1, "from": ESCROW, "to": SHOW, "amount": 500000}]


def test_other_tokens_and_events_are_ignored(pure):
    assert pure["summarize"](answer().decode(), SETTLE, OTHER_TOKEN)["transfers"] == []
    assert pure["summarize"](answer(tx=APPROVE).decode(), APPROVE, USDC)["transfers"] == []  # Approval only


def test_a_refund_pays_the_sponsor(pure):
    s = pure["summarize"](answer(tx=REFUND).decode(), REFUND, USDC)
    assert s["transfers"] == [{"log_index": 2, "from": ESCROW, "to": SPONSOR, "amount": 250000}]


def test_the_batch_asks_the_receipt_and_the_finalized_head(pure):
    b = json.loads(pure["batch"](SETTLE))
    assert [x["method"] for x in b] == ["eth_chainId", "eth_getTransactionReceipt", "eth_getBlockByNumber"]
    assert b[2]["params"] == ["finalized", False]


@pytest.mark.parametrize("bad", [
    answer(errors=(2,)),
    answer(rc=receipt(transactionHash="0x" + "00" * 32)),  # a receipt for another transaction
    b"not json",
    answer(rc=receipt(status="yes")),
])
def test_malformed_answers_raise(pure, bad):
    with pytest.raises(Exception):
        pure["summarize"](bad.decode(errors="replace"), SETTLE, USDC)


def test_a_removed_log_raises(pure):
    rc = receipt()
    rc["logs"][0]["removed"] = True
    with pytest.raises(Exception):
        pure["summarize"](answer(rc=rc).decode(), SETTLE, USDC)


def s_(pure, **kw):
    return pure["summarize"](answer(**kw).decode(), kw.get("tx", SETTLE), USDC)


@pytest.mark.parametrize("make, outcome, why", [
    (lambda P: [None, None], "unreadable", "did not answer"),
    (lambda P: [s_(P), None], "unreadable", "did not answer"),
    (lambda P: [s_(P, chain="0x2105")] * 2, "unreadable", "another chain"),
    (lambda P: [s_(P, rc=None)] * 2, "not_found", "no operator"),
    (lambda P: [s_(P), s_(P, rc=None)], "pending", "does not have"),
    (lambda P: [s_(P), s_(P, rc=receipt(blockHash="0x" + "99" * 32))], "unreadable", "disagree"),
    (lambda P: [s_(P), s_(P, finalized=BLOCK - 1)], "pending", "not finalized"),
    (lambda P: [s_(P, finalized=BLOCK)] * 2, "final", "1 transfer"),
    (lambda P: [s_(P, rc=receipt(status="0x0"))] * 2, "failed", "reverted"),
    (lambda P: [s_(P, tx=APPROVE)] * 2, "final", "none of this token"),
])
def test_code_decides_every_outcome(pure, make, outcome, why):
    r = pure["judge"](make(pure))
    assert r["outcome"] == outcome and why in r["why"]


def test_operators_may_be_at_different_finalized_heads(pure):
    r = pure["judge"]([s_(pure), s_(pure, finalized=FINALIZED + 50)])
    assert r["outcome"] == "final" and "finalized" not in r


def test_a_failed_transaction_lists_no_transfers(pure):
    r = pure["judge"]([s_(pure, rc=receipt(status="0x0"))] * 2)
    assert r["transfers"] == []


def test_a_safe_proof_asks_the_safe_head(pure):
    assert json.loads(pure["batch"](SETTLE, "safe"))[2]["params"] == ["safe", False]
    s = pure["summarize"](answer(finalized=BLOCK - 1).decode(), SETTLE, USDC)
    assert pure["judge"]([s, s], "safe")["why"] == "the block is not safe yet"


@pytest.mark.parametrize("head", ["latest", "", "SAFE"])
def test_deploy_takes_only_finalized_or_safe(direct_vm, direct_deploy, direct_alice, head):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    with direct_vm.expect_revert("head must be finalized or safe"):
        direct_deploy(PROOF_PATH, head)


# --- the contract ------------------------------------------------------------------------------------------------


def test_a_final_settlement_becomes_a_payment(p, direct_vm):
    r = prove(direct_vm, p)
    assert r["outcome"] == "final" and r["block"] == BLOCK and r["tx"] == SETTLE and r["at"] == NOW[:19]
    pay = json.loads(p.get_payment(PAY))
    assert pay == {"id": PAY, "tx": SETTLE, "token": USDC, "from": ESCROW, "to": SHOW, "amount": 500000,
                   "block": BLOCK, "payer": RELAYER, "proven_at": NOW[:19]}
    assert p.get_payment(PAY.upper().replace("0X", "0x")) != "null"
    assert p.is_paid(PAY, USDC, SHOW, 500000) is True
    assert p.is_paid(PAY, USDC, SHOW, 500001) is False
    assert p.is_paid(PAY, USDC, SPONSOR, 1) is False
    assert p.is_paid(PAY, OTHER_TOKEN, SHOW, 1) is False
    assert p.is_paid(f"{SETTLE}:2", USDC, SHOW, 1) is False  # log 2 is ReadEscrow's own Settled event


def test_final_results_are_permanent(p, direct_vm):
    prove(direct_vm, p)
    at(direct_vm, "2026-12-08T20:00:00Z")
    with direct_vm.expect_revert("already proven: final"):
        prove(direct_vm, p)
    failed = answer(rc=receipt(REFUND, status="0x0"), tx=REFUND)
    assert prove(direct_vm, p, failed, tx=REFUND)["outcome"] == "failed"
    at(direct_vm, "2026-12-09T20:00:00Z")
    with direct_vm.expect_revert("already proven: failed"):
        prove(direct_vm, p, answer(tx=REFUND), tx=REFUND)


def test_a_pending_payment_can_be_proven_again_a_minute_later(p, direct_vm):
    r = prove(direct_vm, p, answer(finalized=BLOCK - 10))
    assert r["outcome"] == "pending" and p.get_payment(PAY) == "null"
    at(direct_vm, "2026-12-07T20:00:59Z")
    with direct_vm.expect_revert("less than a minute ago"):
        prove(direct_vm, p)
    at(direct_vm, LATER)
    assert prove(direct_vm, p)["outcome"] == "final"
    assert json.loads(p.get_proof(SETTLE, USDC))["attempts"] == 2
    assert json.loads(p.list_payments(0, 25))["total"] == 1


def test_unknown_and_unreadable_transactions_record_nothing(p, direct_vm):
    assert prove(direct_vm, p, answer(rc=None))["outcome"] == "not_found"
    at(direct_vm, LATER)
    assert prove(direct_vm, p, answer(), b"<html>", status_b=502)["outcome"] == "unreadable"
    assert json.loads(p.list_payments(0, 25))["total"] == 0


def test_a_transaction_proves_separately_per_token(p, direct_vm):
    r = prove(direct_vm, p, token=OTHER_TOKEN)
    assert r["outcome"] == "final" and r["transfers"] == [] and "none of this token" in r["why"]
    assert prove(direct_vm, p)["outcome"] == "final"
    assert json.loads(p.list_payments(0, 25))["total"] == 1


def test_lists_and_stats(p, direct_vm):
    prove(direct_vm, p)
    prove(direct_vm, p, answer(tx=REFUND), tx=REFUND)
    prove(direct_vm, p, answer(tx=APPROVE), tx=APPROVE)
    prove(direct_vm, p, answer(rc=None), tx="0x" + "12" * 32)
    s = json.loads(p.stats())
    assert s == {"head": "finalized", "proofs": 4, "payments": 2,
                 "outcomes": {"final": 3, "failed": 0, "pending": 0, "not_found": 1, "unreadable": 0}}
    pays = json.loads(p.list_payments(0, 25))["payments"]
    assert [x["id"] for x in pays] == [PAY, f"{REFUND}:2"] and pays[1]["to"] == SPONSOR
    proofs = json.loads(p.list_proofs(1, 2))
    assert proofs["next"] == 3 and [x["outcome"] for x in proofs["proofs"]] == ["final", "final"]
    assert p.get_proof("0x12", USDC) == "null" and p.get_proof(SETTLE, OTHER_TOKEN) == "null"


@pytest.mark.parametrize("tx, token, why", [
    ("0x12", USDC, "tx_hash must be"),
    (SETTLE, "usdc", "token must be"),
])
def test_prove_validates_inputs(p, direct_vm, tx, token, why):
    serve(direct_vm)
    with direct_vm.expect_revert(why):
        p.prove(tx, token)


def test_validators_reject_a_leader_that_differs(p, direct_vm):
    serve(direct_vm)
    p.prove(SETTLE, USDC)
    stored = direct_vm._captured_validators[-1][0]
    assert direct_vm.run_validator() is True
    forged = json.loads(stored)
    forged["transfers"][0]["to"] = "0x" + "66" * 20  # a leader that redirects the payment
    assert direct_vm.run_validator(leader_result=json.dumps(forged, sort_keys=True)) is False
    assert direct_vm.run_validator(leader_error=Exception("leader failed")) is False
    serve(direct_vm, answer(finalized=BLOCK - 1))  # this validator's operators are not past the block yet
    assert direct_vm.run_validator() is False


# --- the example consumer ----------------------------------------------------------------------------------------

MERCHANT = SHOW
PRICE = 100000


class FakeProof:
    """Stands in for PaymentProof behind gl.get_contract_at: direct mode cannot call another contract."""

    def __init__(self):
        self.payments = {}

    def view(self):
        return self

    def get_payment(self, pid):
        return json.dumps(self.payments.get(pid))


def payment(buyer, pid=PAY, **change):
    p = {"id": pid, "tx": pid.split(":")[0], "token": USDC, "from": buyer, "to": MERCHANT, "amount": PRICE,
         "block": BLOCK, "payer": buyer, "proven_at": "2026-12-07T19:59:00"}
    p.update(change)
    return p


@pytest.fixture
def shop(direct_vm, direct_deploy, direct_alice, monkeypatch):
    fake = FakeProof()
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    c = direct_deploy(ACCESS_PATH, "0x" + "ab" * 20, USDC.upper().replace("0X", "0x"), MERCHANT, PRICE, 30)
    gl = sys.modules["genlayer.gl"] if "genlayer.gl" in sys.modules else sys.modules["genlayer"].gl
    monkeypatch.setattr(gl, "get_contract_at", lambda addr: fake, raising=False)
    return c, fake


def me(acct):
    return "0x" + bytes(acct).hex()


def test_a_proven_payment_buys_a_pass(shop, direct_vm, direct_alice):
    c, fake = shop
    with direct_vm.expect_revert("prove the transaction first"):
        c.redeem(PAY)
    fake.payments[PAY] = payment(me(direct_alice))
    assert c.redeem(PAY) == "2027-01-06T20:00:00"
    assert c.has_pass(me(direct_alice)) is True and c.redeemed_by(PAY) == me(direct_alice)
    with direct_vm.expect_revert("already redeemed"):
        c.redeem(PAY)
    at(direct_vm, "2027-01-06T20:00:01Z")
    assert c.has_pass(me(direct_alice)) is False


def test_a_second_payment_extends_the_pass(shop, direct_vm, direct_alice):
    c, fake = shop
    second = f"{'0x' + '34' * 32}:0"
    fake.payments[PAY] = payment(me(direct_alice))
    fake.payments[second] = payment(me(direct_alice), pid=second)
    c.redeem(PAY)
    assert c.redeem(second) == "2027-02-05T20:00:00"
    assert json.loads(c.config())["sold"] == 2


@pytest.mark.parametrize("change, why", [
    ({"token": "0x" + "77" * 20}, "another token"),
    ({"to": "0x" + "88" * 20}, "someone else"),
    ({"amount": PRICE - 1}, "below the price"),
])
def test_wrong_payments_are_refused(shop, direct_vm, direct_alice, change, why):
    c, fake = shop
    fake.payments[PAY] = payment(me(direct_alice), **change)
    with direct_vm.expect_revert(why):
        c.redeem(PAY)


def test_only_the_payer_redeems(shop, direct_vm, direct_alice, direct_bob):
    c, fake = shop
    fake.payments[PAY] = payment(me(direct_alice))
    direct_vm.sender = direct_bob
    with direct_vm.expect_revert("only the account that paid"):
        c.redeem(PAY)


def test_redeem_validates_the_id(shop, direct_vm):
    c, _ = shop
    for bad in ("", SETTLE, f"{SETTLE}:x", "0x12:1"):
        with direct_vm.expect_revert("payment_id must be"):
            c.redeem(bad)


@pytest.mark.parametrize("price, days", [(0, 30), (PRICE, 0), (PRICE, 367)])
def test_deploy_validates(direct_vm, direct_deploy, direct_alice, price, days):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    with direct_vm.expect_revert("price must be positive"):
        direct_deploy(ACCESS_PATH, "0x" + "ab" * 20, USDC, MERCHANT, price, days)


def test_config(shop):
    c, _ = shop
    assert json.loads(c.config()) == {"proof": json.loads(c.config())["proof"], "token": USDC, "merchant": MERCHANT,
                                      "price": PRICE, "pass_days": 30, "sold": 0}
    assert c.pass_until("0x" + "00" * 20) == ""
