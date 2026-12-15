// 標準入力の {"pages":[{"title","lines"}]} を1ページずつ書く。lines の先頭は題。
// 同じ題のページがあれば全行を置き換える（インポートと同じ振る舞い）。
// インポート（/api/page-data/import）は PAT では使えないので、こちらを使う。
import { patchPage } from "./scrapbox-client.mjs";

const chunks = [];
for await (const c of process.stdin) chunks.push(c);
const input = Buffer.concat(chunks).toString("utf8");  // 細切れのまま文字列にすると、日本語の1文字が区切りで割れる
for (const p of JSON.parse(input).pages) {
  const r = await patchPage(p.title, () => p.lines);
  console.log(p.title, JSON.stringify(r));
}
