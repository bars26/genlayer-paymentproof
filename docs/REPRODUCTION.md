# Live run

Run by `scripts/demo.mjs` on GenLayer Studio, reading Base Sepolia (chain 84532) through two RPC operators.

- proof: [`0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4`](https://explorer-studio.genlayer.com/address/0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4)
- access: [`0x232191368b28eF42cf6f0dbe8018F8D8642FF7C5`](https://explorer-studio.genlayer.com/address/0x232191368b28eF42cf6f0dbe8018F8D8642FF7C5)

Compare deployed code with this repository: `node scripts/verify-code.mjs <address> <contract file>`. The run comes from [`demo-run.json`](demo-run.json).

## ReadEscrow paying ReadProof's order_0

2026-12-07 19:20 UTC.

```json
{
 "outcome": "final",
 "why": "final; 1 transfer(s) of the token",
 "block": 68658988,
 "transfers": [
  {
   "amount": 500000,
   "from": "0xd9ee1e081740c824f52552ce9c14e1be828d8f29",
   "log_index": 1,
   "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
  }
 ],
 "payment": {
  "amount": 500000,
  "block": 68658988,
  "from": "0xd9ee1e081740c824f52552ce9c14e1be828d8f29",
  "id": "0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bbc912032:1",
  "payer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
  "proven_at": "2026-12-07T19:20:47",
  "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d",
  "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e",
  "tx": "0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bbc912032"
 },
 "is_paid_to_the_show": true
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bb, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:20:47", "block": 68658988, "block_hash": "0x8dacdad730f580b16c95f157bf40ca0c342ed2c2a9a5f796cd0c642bb8440413", "outcome": "final", "payer": "0xd879c461273bf091f15e315e5c8a9126ce9… | [0x3b93c2cf…](https://explorer-studio.genlayer.com/tx/0x3b93c2cfd08385c6ea3f02df10c50c6008b4ed99eb4312253cfb8603b2618366) |

## ReadEscrow refunding a sponsor

2026-12-07 19:21 UTC.

```json
{
 "outcome": "final",
 "transfers": [
  {
   "amount": 250000,
   "from": "0xd9ee1e081740c824f52552ce9c14e1be828d8f29",
   "log_index": 2,
   "to": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8"
  }
 ]
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x3b3ced077638f4cb42b6c71a4461b072a7443431dc81547da15c19dac, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:20:56", "block": 68678083, "block_hash": "0x5c605e1020cd1ceaeb5eee1902c063ff57ce0371b3505682274379d3bb2f3206", "outcome": "final", "payer": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce… | [0x4930da2d…](https://explorer-studio.genlayer.com/tx/0x4930da2d5911a2705e15611aee487e77099be8924d746d6b238b465e516fbea5) |

## an approval moves no USDC

2026-12-07 19:21 UTC.

```json
{
 "outcome": "final",
 "why": "final, but it moved none of this token"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0xfef6f4aa902be1c92984a486c04d7616ea695643b9df4f0f57645efde, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:21:05", "block": 68659332, "block_hash": "0x58c0dfe9f6360823a43478271cb96cc591617f069b09fca117e5d92ff354ef71", "outcome": "final", "payer": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce… | [0xf1295eab…](https://explorer-studio.genlayer.com/tx/0xf1295eabc8c85e40016816c27403650a31841990c99a6a213858e6dd5073c7e2) |

## the same settlement in another token

2026-12-07 19:21 UTC.

```json
{
 "outcome": "final",
 "why": "final, but it moved none of this token"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bb, "0x420000000000000000000000000000000000000…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:21:13", "block": 68658988, "block_hash": "0x8dacdad730f580b16c95f157bf40ca0c342ed2c2a9a5f796cd0c642bb8440413", "outcome": "final", "payer": "0xd879c461273bf091f15e315e5c8a9126ce9… | [0x362ff219…](https://explorer-studio.genlayer.com/tx/0x362ff2190cbb1f95418120d4dceacdc955ed6d117bd80ccaa6ec8ab6ca9ca6db) |

## a transaction that does not exist

2026-12-07 19:21 UTC.

```json
{
 "outcome": "not_found",
 "why": "no operator knows this transaction"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x1933b135c0ac39a4becf020f48aab1f514afdc6d0ae9a42bdbb33e559, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:21:22", "outcome": "not_found", "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e", "tx": "0x1933b135c0ac39a4becf020f48aab1f514afdc6d0ae9a42bdbb33e559503542c", "why": "no oper… | [0x92da1fa5…](https://explorer-studio.genlayer.com/tx/0x92da1fa585b3bf902e2045ad28a752307c89677678cbdea4d2ae8a019f576c6a) |

## a final result cannot be proven again

2026-12-07 19:21 UTC.

```json
{
 "refused": "already proven: final"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bb, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / ERROR | already proven: final | [0xdd0699d5…](https://explorer-studio.genlayer.com/tx/0xdd0699d5ebc5505f5efa162aac6dca0e74f9dbf09540f9b8b22e9f3013dddfc5) |

## pay the merchant on Base: the price, and an underpayment

2026-12-07 19:21 UTC.

On Base Sepolia: paid [0x6edebd6c…](https://sepolia.basescan.org/tx/0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4fe453af), under [0x9ba18d9e…](https://sepolia.basescan.org/tx/0x9ba18d9e8787f4e6671f96570571b9889b93f97f0629e3f92ff1013b8a2df575).

```json
{
 "paid": "0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4fe453af",
 "under": "0x9ba18d9e8787f4e6671f96570571b9889b93f97f0629e3f92ff1013b8a2df575",
 "from": "0xAa722eF5d96bD56feA8320E82f1Ae46D3cE52aa8",
 "to": "0xAeae4beA777d1F34e8e410b8DC32B031E013335d"
}
```

## right after paying: not final yet

2026-12-07 19:21 UTC.

```json
{
 "outcome": "pending",
 "why": "the block is not safe yet"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:21:41", "outcome": "pending", "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e", "tx": "0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4fe453af", "why": "the block… | [0x595a6017…](https://explorer-studio.genlayer.com/tx/0x595a6017e97dd537cccc3d40a71a8becbe4495e61c8ea7142308140c468ea475) |

## redeeming before the proof is final is refused

2026-12-07 19:21 UTC.

```json
{
 "refused": "PaymentProof has no final payment with this id: prove the transaction first"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| buyer | `redeem("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4)` | ACCEPTED / ERROR | PaymentProof has no final payment with this id: prove the transaction first | [0xf83735bf…](https://explorer-studio.genlayer.com/tx/0xf83735bfcf1d6f59002984f2144e9f6d05b5b1d484ea0b93588f5592f979ba35) |

## prove both payments once Base finalizes them

2026-12-07 19:26 UTC.

```json
{
 "paid": {
  "outcome": "final",
  "attempts": 3,
  "transfers": [
   {
    "amount": 50000,
    "from": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
    "log_index": 16,
    "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
   }
  ]
 },
 "under": {
  "outcome": "final",
  "attempts": 1,
  "transfers": [
   {
    "amount": 10000,
    "from": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
    "log_index": 0,
    "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
   }
  ]
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| prover | `prove("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:22:58", "outcome": "pending", "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e", "tx": "0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4fe453af", "why": "the block… | [0xaa070f7a…](https://explorer-studio.genlayer.com/tx/0xaa070f7a9e0da403abb6ea06947c33d0375fe0060e83e26d87df166eb579014a) |
| prover | `prove("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:24:37", "outcome": "pending", "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e", "tx": "0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4fe453af", "why": "the block… | [0x1bf02783…](https://explorer-studio.genlayer.com/tx/0x1bf02783161e6acb4cad5148ae210076a88e1228226860358f401184c10e0a73) |
| prover | `prove("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:26:16", "block": 68747151, "block_hash": "0x27aea789e4c56855d0a295644930ad5b4111aa570ee9e4e69c2d42e6dab8cd65", "outcome": "final", "payer": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce… | [0xd0e95d86…](https://explorer-studio.genlayer.com/tx/0xd0e95d86aac9f229c7dc6636357a1f4e5204cadd8f93cb749399ee37c46d0864) |
| prover | `prove("0x9ba18d9e8787f4e6671f96570571b9889b93f97f0629e3f92ff1013b8, "0x036CbD53842c5426634e7929541eC2318f3dCF7…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:26:24", "block": 68747158, "block_hash": "0x59ee6c366b2180e7ad9943f8a28302c3e70be06f7102e47232638dfa1f22ecd8", "outcome": "final", "payer": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce… | [0x2f0725e1…](https://explorer-studio.genlayer.com/tx/0x2f0725e128428f770b73d1102393afbef4c5b0aafda943fdac5c7353ff920d74) |

## someone else cannot redeem the buyer's payment

2026-12-07 19:26 UTC.

```json
{
 "refused": "only the account that paid can redeem the payment"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| stranger | `redeem("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4)` | ACCEPTED / ERROR | only the account that paid can redeem the payment | [0xee822380…](https://explorer-studio.genlayer.com/tx/0xee822380c64ab6ae45efc7a8609d5b13a72cf2a58815dbb2d9bfb4fa9d025d00) |

## an underpayment is refused

2026-12-07 19:26 UTC.

```json
{
 "refused": "the payment is below the price"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| buyer | `redeem("0x9ba18d9e8787f4e6671f96570571b9889b93f97f0629e3f92ff1013b8)` | ACCEPTED / ERROR | the payment is below the price | [0x7d8df889…](https://explorer-studio.genlayer.com/tx/0x7d8df889d3196d148178d02b1683c4641e77a87b0a7a2378c0cb1b62930ae1c0) |

## the buyer redeems the payment for a pass

2026-12-07 19:26 UTC.

```json
{
 "until": "2027-01-06T19:26:49",
 "has_pass": true
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| buyer | `redeem("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4)` | ACCEPTED / SUCCESS | 2027-01-06T19:26:49 | [0x8571118d…](https://explorer-studio.genlayer.com/tx/0x8571118d021b96236910f2130ff427ffef1794a6ebe6c6d6afda9e978bc281ba) |

## the same payment cannot be redeemed twice

2026-12-07 19:27 UTC.

```json
{
 "refused": "this payment was already redeemed"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| buyer | `redeem("0x6edebd6cf0570a6c2eb74716a33cea9515ec63c514c8da003fc5b56d4)` | ACCEPTED / ERROR | this payment was already redeemed | [0x4c6a92da…](https://explorer-studio.genlayer.com/tx/0x4c6a92da1d584d555e7682ff80467a41a7c46f4c3595a770427d75861643af33) |

## stats

2026-12-07 19:27 UTC.

```json
{
 "proof": {
  "head": "safe",
  "outcomes": {
   "failed": 0,
   "final": 6,
   "not_found": 1,
   "pending": 3,
   "unreadable": 0
  },
  "payments": 4,
  "proofs": 7
 },
 "access": {
  "proof": "0x8e7B6a2BbFDfad18A7355258cA3810ABbF25B4a4",
  "token": "0x036cbd53842c5426634e7929541ec2318f3dcf7e",
  "merchant": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d",
  "price": 50000,
  "pass_days": 30,
  "sold": 1
 }
}
```
