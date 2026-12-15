// Scrapbox（Cosense）への接続。読み取りは REST。
// 書き込みは、PAT があれば HTTP の編集 API（page-edit-for-ai）、無ければ sid で WebSocket。
// 使い方と背景は skills/scrapbox-connect/SKILL.md。
//
// 資格情報とプロジェクト名は環境変数から読む。このファイルに書かない。
//   SCRAPBOX_PROJECT  プロジェクト名（URL の scrapbox.io/<ここ>/）
//   SCRAPBOX_PAT      Personal Access Token（ユーザー設定 → Personal Access Token）
//   SCRAPBOX_SID      connect.sid クッキーの値（PAT が通らない API 用）
// どちらの資格情報も、自分のアカウントで見られる範囲すべてに届く。

export const SID = process.env.SCRAPBOX_SID || "";
export const PAT = process.env.SCRAPBOX_PAT || "";

/** fetch に付ける認証ヘッダ。PAT があれば PAT、無ければ sid のクッキー。 */
export function authHeaders() {
  if (PAT) return { "x-personal-access-token": PAT };
  return { Cookie: `connect.sid=${SID}` };
}
export const PROJECT = process.env.SCRAPBOX_PROJECT || "";

export function requireSid() {
  if (!PROJECT) throw new Error("環境変数 SCRAPBOX_PROJECT にプロジェクト名を入れる。");
  if (!SID && !PAT) throw new Error("sid も PAT も無い。環境変数 SCRAPBOX_PAT か SCRAPBOX_SID を設定する。");
  return SID;
}

/** ページ一覧を全件返す。pattern を渡すとタイトルで絞る。 */
export async function listPages(pattern) {
  requireSid();
  const pages = [];
  let skip = 0;
  const limit = 1000;
  for (;;) {
    const res = await fetch(
      `https://scrapbox.io/api/pages/${PROJECT}?limit=${limit}&skip=${skip}`,
      { headers: authHeaders() },
    );
    if (res.status === 401 || res.status === 403) {
      throw new Error(`認証に失敗（${res.status}）。${PAT ? "PAT が消されたか誤っている" : "sid が切れている。取り直す"}。`);
    }
    if (!res.ok) throw new Error(`ページ一覧の取得に失敗: ${res.status}`);
    const data = await res.json();
    for (const p of data.pages) {
      if (!pattern || pattern.test(p.title)) pages.push(p);
    }
    skip += limit;
    if (skip >= data.count) break;
  }
  return pages;
}

/** ページ本文を行の配列で返す。 */
export async function getPageLines(title) {
  requireSid();
  const res = await fetch(
    `https://scrapbox.io/api/pages/${PROJECT}/${encodeURIComponent(title)}`,
    { headers: authHeaders() },
  );
  if (!res.ok) throw new Error(`ページの取得に失敗 ${res.status}: ${title}`);
  const data = await res.json();
  return data.lines.map((l) => l.text);
}

/**
 * ページを書き換える。update は現在の行（文字列の配列）を受け取り、
 * 新しい行の配列を返す。undefined を返すと何も書かずに中断する。
 * まだ無いページなら新しく作る（1行目が題）。
 */
export async function patchPage(title, update) {
  requireSid();
  if (PAT) return editViaApi(title, update);
  const { patch } = await import("@jsr/cosense__std/websocket");
  return patch(PROJECT, title, (lines) => update(lines.map((l) => l.text)), {
    sid: SID,
  });
}

/** ページを消す。PAT が要る（WebSocket の deletePage は応答しなかった）。 */
export async function deletePage(title) {
  if (!PAT) throw new Error("ページの削除には PAT が要る。");
  return editViaApi(title, () => []);
}

// ---- 編集 API（PAT のとき）----
// 読む → preview（変更を送る）→ submit（previewId を送る）。公開文書は無い。
// 呼び方は worldnine/scrapbox-cosense-mcp の src/page-writer.ts を読んで合わせた。

const V2 = () => `https://scrapbox.io/api/pages/v2/${PROJECT}`;

function newLineId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) =>
    b.toString(16).padStart(2, "0"),
  ).join("");
}

async function postEdit(path, body) {
  const res = await fetch(`${V2()}/page-edit-for-ai/${path}`, {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let data = {};
  try { data = JSON.parse(text); } catch {}
  if (res.ok) return { ok: true, data };
  if (res.status === 409 && data.error === "NotFastForward") return { conflict: true };
  throw new Error(`編集 API ${path} が ${res.status}: ${data.error || text.slice(0, 200)}`);
}

/** 前後の一致を除いた中ほどを、上から順に書き換え・削除・挿入にする。 */
function diffChanges(before, after) {
  const old = before.map((l) => l.text);
  let s = 0;
  while (s < old.length && s < after.length && old[s] === after[s]) s++;
  let oe = old.length, ne = after.length;
  while (oe > s && ne > s && old[oe - 1] === after[ne - 1]) { oe--; ne--; }
  const changes = [];
  const del = before.slice(s, oe), add = after.slice(s, ne);
  const n = Math.min(del.length, add.length);
  for (let k = 0; k < n; k++) changes.push({ _update: del[k].id, lines: { text: add[k] } });
  for (let k = n; k < del.length; k++) changes.push({ _delete: del[k].id });
  const anchor = before[oe]?.id ?? "_end";
  for (let k = n; k < add.length; k++) {
    changes.push({ _insert: anchor, lines: { id: newLineId(), text: add[k] } });
  }
  return changes;
}

async function editViaApi(title, update) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const res = await fetch(`${V2()}/${encodeURIComponent(title)}`, { headers: authHeaders() });
    if (!res.ok) throw new Error(`ページの取得に失敗 ${res.status}: ${title}`);
    const page = await res.json();
    const exists = page.persistent === true;
    const next = update(exists ? page.lines.map((l) => l.text) : []);
    if (next === undefined) return { ok: true, skipped: true };
    const texts = next.flatMap((t) => String(t).split("\n"));
    let body;
    if (!exists) {
      if (texts.length === 0) return { ok: true, skipped: true };
      body = { changes: texts.map((text) => ({ _insert: "_end", lines: { id: newLineId(), text } })) };
    } else if (texts.length === 0) {
      body = { pageId: page.id, changes: [{ deleted: true }] };
    } else {
      const changes = diffChanges(page.lines, texts);
      if (changes.length === 0) return { ok: true, skipped: true };
      body = { pageId: page.id, changes };
    }
    const pre = await postEdit("preview", body);
    if (pre.conflict) continue;
    const pc = pre.data.pagePreview?.commitId;
    if (typeof page.commitId === "string" && typeof pc === "string" && pc !== page.commitId) continue;
    if (typeof pre.data.previewId !== "string") throw new Error("preview の応答に previewId が無い");
    const sub = await postEdit("submit", { previewId: pre.data.previewId });
    if (sub.conflict) continue;
    return { ok: true };
  }
  throw new Error(`書いている間にページが変わり続けた（3回）: ${title}`);
}
