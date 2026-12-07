"""Shared helpers for the direct-mode tests: both Base Sepolia RPC operators are mocked with real receipts recorded
from the chain (a ReadEscrow settlement, a refund and a USDC approval), edited where a test needs another answer."""

import copy
import json
import os
import re
import sys

PROOF_PATH = "contracts/payment_proof.py"
ACCESS_PATH = "contracts/paid_access.py"
NOW = "2026-12-07T20:00:00Z"
RPC_A, RPC_B = "https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com"
USDC = "0x036cbd53842c5426634e7929541ec2318f3dcf7e"
ESCROW = "0xd9ee1e081740c824f52552ce9c14e1be828d8f29"
SHOW = "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
SPONSOR = "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8"
SETTLE = "0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bbc912032"  # ReadEscrow paid 0.5 USDC to SHOW
REFUND = "0x3b3ced077638f4cb42b6c71a4461b072a7443431dc81547da15c19dace4525db"  # ReadEscrow refunded the sponsor
APPROVE = "0xfef6f4aa902be1c92984a486c04d7616ea695643b9df4f0f57645efde5636813"  # a USDC approval: no Transfer
_HERE = os.path.join(os.path.dirname(__file__), "..", "fixtures")
_SETTLE_BATCH = json.load(open(os.path.join(_HERE, "settle_355c.json")))
RECEIPTS = {
    SETTLE: next(r for r in _SETTLE_BATCH if r["id"] == 2)["result"],
    REFUND: json.load(open(os.path.join(_HERE, "rc_3b3c.json")))["result"],
    APPROVE: json.load(open(os.path.join(_HERE, "rc_fef6.json")))["result"],
}
FINALIZED = 0x418CE6A  # the finalized head when the fixtures were recorded


def receipt(tx=SETTLE, **change):
    r = copy.deepcopy(RECEIPTS[tx])
    r.update(change)
    return r


def answer(rc="default", tx=SETTLE, chain="0x14a34", finalized=FINALIZED, errors=()) -> bytes:
    rc = receipt(tx) if rc == "default" else rc
    parts = [{"jsonrpc": "2.0", "id": 1, "result": chain}, {"jsonrpc": "2.0", "id": 2, "result": rc},
             {"jsonrpc": "2.0", "id": 3, "result": {"number": hex(finalized), "hash": "0x" + "ab" * 32}}]
    for i in errors:
        parts[i - 1] = {"jsonrpc": "2.0", "id": i, "error": {"code": -32000, "message": "boom"}}
    return json.dumps(parts).encode()


def at(vm, ts):
    vm.warp(ts)
    raw = getattr(sys.modules.get("genlayer.gl"), "message_raw", None)
    if isinstance(raw, dict):
        raw["datetime"] = ts


def serve(vm, a=None, b=None, status_b=200):
    vm.clear_mocks()
    a = answer() if a is None else a
    b = a if b is None else b
    vm.mock_web("^" + re.escape(RPC_A) + "$", {"method": "POST", "response": {"status": 200, "headers": {}, "body": a}})
    vm.mock_web("^" + re.escape(RPC_B) + "$", {"method": "POST", "response": {"status": status_b, "headers": {}, "body": b}})
