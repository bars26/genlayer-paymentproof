// Live demo: PaymentProof on GenLayer Studio proving real USDC transactions on Base Sepolia, and the PaidAccess example
// consumer selling a pass for a payment made for it. Resumable: finished steps are kept in docs/demo-run.json.
//
//   node scripts/demo.mjs <proof> <access>
//
// Test keys live outside the repo, in ~/.config/genlayer-demos/: shortleash-keys.json `ops` (holds test ETH and USDC
// on Base Sepolia; the same key is the buyer on GenLayer Studio) and readproof-v2-keys.json `show` (the merchant's
// address; its key is not used).

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { homedir } from "os";
import crypto from "crypto";
import { createAccount, generatePrivateKey } from "genlayer-js";
import { createPublicClient, createWalletClient, erc20Abi, http } from "viem";
import { privateKeyToAccount } from "viem/accounts";
import { baseSepolia } from "viem/chains";
import { client, fund, log, read, setContract, sleep, write } from "./studio.mjs";

const [PROOF, ACCESS] = process.argv.slice(2);
if (!/^0x[0-9a-fA-F]{40}$/.test(PROOF || "") || !/^0x[0-9a-fA-F]{40}$/.test(ACCESS || "")) {
  throw new Error("usage: node scripts/demo.mjs <proof> <access>");
}

const USDC = "0x036CbD53842c5426634e7929541eC2318f3dCF7e";
const OTHER_TOKEN = "0x4200000000000000000000000000000000000006"; // WETH on Base Sepolia
const REAL = {
  settle: "0x355c6a7d8527d2fc99f7534d78aca78d7a51c6fde8936e496c59f85bbc912032", // ReadEscrow paid ReadProof's order_0
  refund: "0x3b3ced077638f4cb42b6c71a4461b072a7443431dc81547da15c19dace4525db", // ReadEscrow refunded a sponsor
  approve: "0xfef6f4aa902be1c92984a486c04d7616ea695643b9df4f0f57645efde5636813", // a USDC approval
};

const DIR = `${homedir()}/.config/genlayer-demos`;
const json = (f) => JSON.parse(readFileSync(`${DIR}/${f}`, "utf8"));
const OPS = json("shortleash-keys.json").ops.key;
const MERCHANT = json("readproof-v2-keys.json").show.address;
const KEYS = `${DIR}/paymentproof-demo.json`;
const k = existsSync(KEYS) ? JSON.parse(readFileSync(KEYS, "utf8")) : { prover: generatePrivateKey(), stranger: generatePrivateKey() };
writeFileSync(KEYS, JSON.stringify(k), { mode: 0o600 });

const prover = client(createAccount(k.prover));
const stranger = client(createAccount(k.stranger));
const buyer = client(createAccount(OPS)); // the same key that pays on Base
const transport = http("https://sepolia.base.org");
const base = createPublicClient({ chain: baseSepolia, transport });
const wallet = createWalletClient({ chain: baseSepolia, transport, account: privateKeyToAccount(OPS) });

const OUT = new URL("../docs/demo-run.json", import.meta.url);
mkdirSync(new URL("../docs/", import.meta.url), { recursive: true });
const run = existsSync(OUT) ? JSON.parse(readFileSync(OUT, "utf8")) : { proof: PROOF, access: ACCESS, steps: [] };
if (run.proof !== PROOF || run.access !== ACCESS) throw new Error(`docs/demo-run.json is for ${run.proof} / ${run.access}`);
const save = () => writeFileSync(OUT, JSON.stringify(run, null, 2));
const done = (name) => run.steps.find((s) => s.name === name);

async function step(name, fn) {
  if (done(name)) return console.log(`skip ${name} (done)`);
  console.log(`\n== ${name}`);
  const before = log.length;
  const note = await fn();
  run.steps.push({ name, at: new Date().toISOString(), note: note ?? null, txs: log.slice(before) });
  save();
}

const P = (c, who, fn, args, opts) => { setContract(PROOF); return write(c, who, fn, args, 0n, opts); };
const A = (c, who, fn, args, opts) => { setContract(ACCESS); return write(c, who, fn, args, 0n, opts); };
const R = async (contract, fn, args) => { setContract(contract); return read(prover, fn, args); };
const proven = async (tx, token = USDC) => {
  await P(prover, "prover", "prove", [tx, token]);
  return JSON.parse(await R(PROOF, "get_proof", [tx, token])).result;
};
/** Prove until the transaction is final (the safe head trails Base Sepolia by about 20 minutes), a minute apart at least. */
async function untilFinal(tx) {
  for (let i = 0; i < 40; i++) {
    const r = await proven(tx);
    if (r.outcome === "final" || r.outcome === "failed") return { r, attempts: i + 1 };
    console.log(`  ${r.outcome}: ${r.why}; again in 90 s`);
    await sleep(90_000);
  }
  throw new Error("not final after 40 attempts");
}

for (const c of [prover, stranger, buyer]) await fund(c.account.address, 20n);
await sleep(3000);

// --- real transactions on Base Sepolia ------------------------------------------------------------------------

await step("ReadEscrow paying ReadProof's order_0", async () => {
  const r = await proven(REAL.settle);
  const pid = `${REAL.settle}:${r.transfers[0].log_index}`;
  return { outcome: r.outcome, why: r.why, block: r.block, transfers: r.transfers,
    payment: JSON.parse(await R(PROOF, "get_payment", [pid])),
    is_paid_to_the_show: await R(PROOF, "is_paid", [pid, USDC, MERCHANT, 500000]) };
});

await step("ReadEscrow refunding a sponsor", async () => {
  const r = await proven(REAL.refund);
  return { outcome: r.outcome, transfers: r.transfers };
});

await step("an approval moves no USDC", async () => {
  const r = await proven(REAL.approve);
  return { outcome: r.outcome, why: r.why };
});

await step("the same settlement in another token", async () => {
  const r = await proven(REAL.settle, OTHER_TOKEN);
  return { outcome: r.outcome, why: r.why };
});

await step("a transaction that does not exist", async () => {
  const r = await proven("0x" + crypto.randomBytes(32).toString("hex"));
  return { outcome: r.outcome, why: r.why };
});

await step("a final result cannot be proven again", async () => {
  const row = await P(prover, "prover", "prove", [REAL.settle, USDC], { expectError: true });
  return { refused: row.refused };
});

// --- the example consumer: buying a pass -----------------------------------------------------------------------

await step("pay the merchant on Base: the price, and an underpayment", async () => {
  const send = async (amount) => {
    const hash = await wallet.writeContract({ address: USDC, abi: erc20Abi, functionName: "transfer", args: [MERCHANT, amount] });
    const rc = await base.waitForTransactionReceipt({ hash });
    if (rc.status !== "success") throw new Error(`reverted: ${hash}`);
    return hash;
  };
  const paid = await send(50000n); // 0.05 USDC, the price
  const under = await send(10000n); // 0.01 USDC
  console.log(`  paid ${paid}\n  under ${under}`);
  return { paid, under, from: wallet.account.address, to: MERCHANT };
});
const { paid, under } = done("pay the merchant on Base: the price, and an underpayment").note;

await step("right after paying: not final yet", async () => {
  const r = await proven(paid);
  return { outcome: r.outcome, why: r.why };
});

await step("redeeming before the proof is final is refused", async () => {
  const row = await A(buyer, "buyer", "redeem", [`${paid}:0`], { expectError: true });
  return { refused: row.refused };
});

await step("prove both payments once Base finalizes them", async () => {
  await sleep(60_000);
  const a = await untilFinal(paid);
  const b = await untilFinal(under);
  return { paid: { outcome: a.r.outcome, attempts: a.attempts, transfers: a.r.transfers },
    under: { outcome: b.r.outcome, attempts: b.attempts, transfers: b.r.transfers } };
});
const pid = (tx) => `${tx}:${done("prove both payments once Base finalizes them").note[tx === paid ? "paid" : "under"].transfers[0].log_index}`;

await step("someone else cannot redeem the buyer's payment", async () => {
  const row = await A(stranger, "stranger", "redeem", [pid(paid)], { expectError: true });
  return { refused: row.refused };
});

await step("an underpayment is refused", async () => {
  const row = await A(buyer, "buyer", "redeem", [pid(under)], { expectError: true });
  return { refused: row.refused };
});

await step("the buyer redeems the payment for a pass", async () => {
  const row = await A(buyer, "buyer", "redeem", [pid(paid)]);
  return { until: row.returned, has_pass: await R(ACCESS, "has_pass", [buyer.account.address]) };
});

await step("the same payment cannot be redeemed twice", async () => {
  const row = await A(buyer, "buyer", "redeem", [pid(paid)], { expectError: true });
  return { refused: row.refused };
});

await step("stats", async () => ({ proof: JSON.parse(await R(PROOF, "stats", [])), access: JSON.parse(await R(ACCESS, "config", [])) }));
console.log("\ndone: docs/demo-run.json");
