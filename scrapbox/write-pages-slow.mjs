// write-pages.mjs と同じ入力。大量に書くとき用: 1ページごとに間を空け、429 なら待って再試行する。
// 第1引数に、既に書けた題を1行1つ並べたファイルを渡すと、それを飛ばす。
import { patchPage } from "./scrapbox-client.mjs";
import { readFileSync, existsSync } from "node:fs";
const done = new Set(process.argv[2] && existsSync(process.argv[2]) ? readFileSync(process.argv[2], "utf8").split("\n") : []);
const gap = Number(process.env.GAP_MS || 1500);
const chunks = [];
for await (const c of process.stdin) chunks.push(c);
const input = Buffer.concat(chunks).toString("utf8");  // 細切れのまま文字列にすると、日本語の1文字が区切りで割れる
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const p of JSON.parse(input).pages) {
  if (done.has(p.title)) continue;
  for (let i = 0; ; i++) {
    try { const r = await patchPage(p.title, () => p.lines); console.log(p.title, JSON.stringify(r)); break; }
    catch (e) {
      if (/429/.test(e.message) && i < 8) { await sleep(30000 * (i + 1)); continue; }
      console.log(p.title, "ERROR", e.message); break;
    }
  }
  await sleep(gap);
}
