# PaymentProof

**Did this USDC payment on Base really happen, and is it settled? GenLayer validators read the transaction receipt on
Base themselves, from two RPC operators, and record its token transfers as payments any contract can read with
`get_payment("<tx hash>:<log index>")` or `is_paid(payment_id, token, to, min_amount)`.**

"Pay on Base, unlock on GenLayer" needs one fact a GenLayer contract cannot see: that a transaction moved a token from
one address to another, succeeded, and sits in a block that will not be reorganised away. A screenshot proves nothing,
a block explorer is one more party to trust, and a receipt from a node that is behind (or a block later dropped) can
be wrong.

- **Two operators, one summary.** Every validator asks `sepolia.base.org` and Allnodes'
  `base-sepolia-rpc.publicnode.com` for the chain id, the receipt and their settled head. Code reduces each receipt to
  the status, block, block hash, sender and every `Transfer` of the token (log index, from, to, amount). Both
  summaries must be identical; otherwise the proof is `unreadable`.
- **Settled, not just mined.** The block must be at or below **both** operators' head of the tag fixed at deployment:
  `finalized` (no reorg can undo it; on Base Sepolia it trails the chain by hours at the moment) or `safe` (already
  posted to L1; about 20 minutes). Until then the proof is `pending` and can be tried again a minute later.
- **Permanent once final.** A `final` or `failed` result can never be proven again or changed.
- **No model, exact agreement.** Everything is decoded by code, and validators accept the leader only if their own
  reading is the same JSON.
- **Built to be called.** `get_payment` and `is_paid` are deterministic views. A GenLayer account and a Base account
  from one key share one address, so a consumer can also require that the payer is the caller.
  [`PaidAccess`](contracts/paid_access.py) sells passes that way.

## Live run

On GenLayer Studio, 7 December 2026, against real USDC transactions on Base Sepolia. Every call is in
[docs/REPRODUCTION.md](docs/REPRODUCTION.md). PaymentProof (`safe` head):
[`0x8e7B…B4a4`](https://explorer-studio.genlayer.com/address/0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4),
PaidAccess:
[`0x2321…F7C5`](https://explorer-studio.genlayer.com/address/0x232191368b28eF42cf6f0dbe8018F8D8642FF7C5).
Their deployed code is identical to this repository (`node scripts/verify-code.mjs <address> [file]`).

Run on 2026-12-07 on GenLayer Studio, reading the safe head of Base Sepolia. Every step, with its transactions, is in [docs/REPRODUCTION.md](docs/REPRODUCTION.md).

- PaymentProof: [`0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4`](https://explorer-studio.genlayer.com/address/0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4)
- PaidAccess (0.05 USDC for 30 days): [`0x232191368b28eF42cf6f0dbe8018F8D8642FF7C5`](https://explorer-studio.genlayer.com/address/0x232191368b28eF42cf6f0dbe8018F8D8642FF7C5)

| Step | Result |
|---|---|
| ReadEscrow paying ReadProof's `order_0` | `final`, 1 USDC transfer |
| ReadEscrow refunding a sponsor | `final`, 1 USDC transfer |
| An approval | `final`, no USDC moved |
| The same settlement asked for another token | `final`, none of that token moved |
| A transaction that does not exist | `not_found` |
| Proving a final result again | refused: already final |
| A fresh payment right after sending | `pending` (block not yet safe) |
| Redeeming before the proof is final | refused: prove the transaction first |
| Both payments once the block is safe | `final` |
| A stranger redeeming the buyer's payment | refused: only the payer |
| Redeeming an underpayment | refused: below the price |
| The buyer redeeming the payment | pass until 2027-01-06 |
| Redeeming the same payment twice | refused: already redeemed |

## Contract

[`contracts/payment_proof.py`](contracts/payment_proof.py)

| Call | Who | What happens |
|---|---|---|
| `prove(tx_hash, token)` | anyone | Validators read the transaction from both operators. A `final` result stores every transfer of `token` in it as a payment. |
| `get_payment(payment_id)` | view | `{id, tx, token, from, to, amount, block, payer, proven_at}` for `"<tx>:<log index>"`, or `null`. |
| `is_paid(payment_id, token, to, min_amount)` | view | The payment exists, in `token`, to `to`, for at least `min_amount`. |
| `get_proof(tx_hash, token)` | view | The latest result for a transaction and token, and how many times it was tried. |
| `list_payments(start, limit)` / `list_proofs(start, limit)` / `stats()` | view | 25 at a time; counts per outcome. |

### Outcomes

| Both operators | Outcome |
|---|---|
| same receipt, status 1, block at or below both heads | `final`: its transfers of the token become payments (none is also `final`) |
| same receipt, status 0, block settled | `failed`: nothing moved |
| receipt known to both, block not yet settled on both; or only one has it | `pending` |
| neither knows the transaction | `not_found` |
| one fails, answers for another chain, or their receipts differ | `unreadable` |

The operators' heads are used only to say whether the block is settled; they are never part of the result, so two
operators a few blocks apart still agree.

### Using it from another contract

```python
proof = gl.get_contract_at(Address(PAYMENT_PROOF))
p = json.loads(proof.view().get_payment(payment_id))
if p is None or p["to"] != MERCHANT or p["amount"] < PRICE or p["from"] != gl.message.sender_address.as_hex.lower():
    raise gl.vm.UserError("no matching payment")
# and remember payment_id, so it unlocks only once
```

`PaidAccess` is exactly that: a merchant sells 30-day passes for 0.05 USDC paid on Base. `redeem(payment_id)` checks
token, recipient, amount and that the caller made the payment, refuses a payment it has seen before, and grants or
extends the pass.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/genvm-lint check contracts/payment_proof.py
.venv/bin/genvm-lint check contracts/paid_access.py
.venv/bin/python -m pytest tests/direct -q        # 45 tests on real recorded Base receipts
```

Deploy and run the demo against Studio (the demo needs test ETH and USDC on Base Sepolia for its buyer key):

```bash
npm install
node scripts/deploy.mjs contracts/payment_proof.py safe
node scripts/deploy.mjs contracts/paid_access.py <proof> 0x036CbD53842c5426634e7929541eC2318f3dCF7e <merchant> 50000 30
node scripts/demo.mjs <proof> <access>
node scripts/reproduction.mjs                    # docs/REPRODUCTION.md
```

## Limits

- **Base Sepolia, ERC-20 `Transfer` events.** Native ETH transfers emit no event and are not covered; another chain
  means another deployment.
- **Two operators are not a light client.** They are independent companies and must agree at a settled head, but
  validators still trust that at least one of them reports Base honestly.
- **Consumers keep their own used-list.** PaymentProof says a payment happened; whether it was already spent on
  something is each consumer's record (as in `PaidAccess`).
- **Studio only** so far; proofs cost the caller's fees.

## Credits

Built with GenLayer Studio, genlayer-js, viem and genlayer-testing-suite. It grew out of checking the relayer's USDC
payouts in [ReadProof](https://github.com/bars26/genlayer-readproof) v2. MIT License.
