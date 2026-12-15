// 標準入力の {"pages":[{"title","mode","block"}]} を1ページずつ書く。block は題を含まない行の配列。
// mode:
//   create-only  無いときだけ「題 + block」で作る。あれば触らない（wine-record と同じ「1回だけ作る」）
//   append       あれば末尾に空行と block を足す。無ければ作る
//   replace      「題 + block」で全行を置き換える（write-pages.mjs と同じ）
// mode を省くと create-only。--dry-run を付けると何も書かず、何をするかだけ表示する。
import { patchPage } from "./scrapbox-client.mjs";

const dry = process.argv.includes("--dry-run");
const chunks = [];
for await (const c of process.stdin) chunks.push(c);
const input = Buffer.concat(chunks).toString("utf8");  // 細切れのまま文字列にすると、日本語の1文字が区切りで割れる
for (const p of JSON.parse(input).pages) {
  const mode = p.mode || "create-only";
  let action = "";
  const r = await patchPage(p.title, (texts) => {
    const exists = texts.length > 0;
    let next;
    if (mode === "replace") { next = [p.title, ...p.block]; action = exists ? "置き換え" : "新規"; }
    else if (mode === "append") { next = exists ? [...texts, "", ...p.block] : [p.title, ...p.block]; action = exists ? "追記" : "新規"; }
    else if (exists) { action = "既にあるので触らない"; return undefined; }
    else { next = [p.title, ...p.block]; action = "新規"; }
    return dry ? undefined : next;
  });
  console.log(`${dry ? "[dry-run] " : ""}${p.title}: ${action}${dry ? "" : " " + JSON.stringify(r)}`);
}
