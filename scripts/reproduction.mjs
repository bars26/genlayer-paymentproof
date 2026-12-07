// Writes docs/REPRODUCTION.md from docs/demo-run.json (written by scripts/demo.mjs).
//   node scripts/reproduction.mjs
import { readFileSync, writeFileSync } from "fs";

const run = JSON.parse(readFileSync(new URL("../docs/demo-run.json", import.meta.url), "utf8"));
const EXPLORER = "https://explorer-studio.genlayer.com";
const BASESCAN = "https://sepolia.basescan.org";
const cell = (s) => String(s ?? "").replace(/\|/g, "\\|").replace(/\s+/g, " ");
const cut = (s, n) => (s.length > n ? `${s.slice(0, n)}…` : s);
const tx = (h) => (h ? `[${h.slice(0, 10)}…](${EXPLORER}/tx/${h})` : "");
// Base transactions named in a step's note get Basescan links
const baseLinks = (note) => Object.entries(note || {}).filter(([k, v]) => /tx$|^paid$|^under$/i.test(k) && /^0x[0-9a-f]{64}$/i.test(String(v)))
  .map(([k, v]) => `${k} [${v.slice(0, 10)}…](${BASESCAN}/tx/${v})`);
const NAMES = Object.entries(run).filter(([k, v]) => typeof v === "string" && /^0x[0-9a-fA-F]{40}$/.test(v));

const out = ["# Live run", ""];
out.push(`Run by \`scripts/demo.mjs\` on GenLayer Studio, reading Base Sepolia (chain 84532) through two RPC operators.`, "");
for (const [k, v] of NAMES) out.push(`- ${k}: [\`${v}\`](${k === "escrow" ? BASESCAN : EXPLORER}/address/${v})`);
out.push("", "Compare deployed code with this repository: `node scripts/verify-code.mjs <address> <contract file>`. The run comes from [`demo-run.json`](demo-run.json).", "");
for (const s of run.steps) {
  out.push(`## ${s.name}`, "", `${s.at.slice(0, 16).replace("T", " ")} UTC.`, "");
  const links = baseLinks(s.note);
  if (links.length) out.push(`On Base Sepolia: ${links.join(", ")}.`, "");
  if (s.note) out.push("```json", cut(JSON.stringify(s.note, null, 1), 2500), "```", "");
  if (s.txs.length) {
    out.push("| Who | Call | Status | Result | Transaction |", "|---|---|---|---|---|");
    for (const t of s.txs) out.push(`| ${t.who} | \`${cell(cut(t.call, 110))}\` | ${t.status} / ${t.exec} | ${cell(cut(String(t.returned ?? t.refused ?? ""), 200))} | ${tx(t.hash)} |`);
    out.push("");
  }
}
writeFileSync(new URL("../docs/REPRODUCTION.md", import.meta.url), out.join("\n"));
console.log("wrote docs/REPRODUCTION.md");
