---
name: scrapbox-connect
description: Scrapbox（Cosense）のページを読む・書き換えるときに最初に使う。「scrapboxの〜」「あのページ見て」「scrapboxに書いて」「ページ一覧が欲しい」と言われたとき、Scrapboxを触る他のskillから呼ばれたときに使う。認証（PAT と sid の使い分け）、読み書きのAPI、大量に書くときのインポート、npmの用意の仕方と、どのプロジェクトにも効くリンクの張り方（一覧を書かず、実体からまとめへ張る）と、ページに書かないもの（作業の経緯、見つからなかったこと、転送だけの別名ページ）を持つ。個別の加工手順は持たない。
---

# Scrapbox に繋ぐ

**このskillは接続と、どのプロジェクトでも守るページの作り方だけを持つ。** 何をどう加工するかは呼ぶ側のskillに書く。

| | |
|---|---|
| プロジェクト | 環境変数 `SCRAPBOX_PROJECT`（URL の `scrapbox.io/<ここ>/`） |
| 読み取り | REST API（`https://scrapbox.io/api/...`） |
| 書き込み | **PAT で HTTP の編集 API**（`/api/pages/v2/<project>/page-edit-for-ai/preview` → `submit`）。公開文書は無い |
| 認証 | **Personal Access Token**（ヘッダ `x-personal-access-token`）。PAT が通らない API だけ `connect.sid` クッキー |
| 実装 | `scrapbox/scrapbox-client.mjs`（このリポジトリのルートから見た位置） |

## 使う

```bash
export SCRAPBOX_PROJECT=<プロジェクト名>
export SCRAPBOX_PAT=<PAT>          # 書き込みと読み取り
export SCRAPBOX_SID=<connect.sid>  # インポート・書き出し・画像アップロードのときだけ
cd scrapbox
npm install --silent      # node_modules が無い環境（クラウドのコンテナなど）では毎回先に走らせる
node <スクリプト>.mjs
```

```js
import { listPages, getPageLines, patchPage, deletePage } from "./scrapbox-client.mjs";

const pages = await listPages(/^image-\d{8}-\d{6}$/);  // 省略すると全件
const lines = await getPageLines("ページ名");           // 文字列の配列
await patchPage("ページ名", (texts) => [...texts, "追記"]);  // 無いページなら作る
await deletePage("ページ名");
```

`patchPage` の更新関数が **`undefined` を返すと何も書かずに中断する。**
dry-run はこれでやる。差分は内部で計算するので、行の全文を返せばいい。

### 付いているスクリプト（どれも標準入力に JSON を渡す）

| スクリプト | 入力 | 何をするか |
|---|---|---|
| `write-pages.mjs` | `{"pages":[{"title","lines"}]}`（`lines` の先頭は題） | 同じ題があれば全行を置き換える。無ければ作る |
| `append-pages.mjs` | `{"pages":[{"title","mode","block"}]}`（`block` は題を含まない） | `create-only`（既定。あれば触らない）/ `append`（末尾に足す）/ `replace`。`--dry-run` あり |
| `write-pages-slow.mjs` | `write-pages.mjs` と同じ | 1ページごとに間を空け（`GAP_MS`、既定 1500）、429 なら待って再試行する。第1引数に書けた題の一覧ファイルを渡すと続きから書く |
| `delete-pages-slow.mjs` | `{"delete":[題,...]}` | 間を空けて消す。429 なら待って再試行する |

### どの書き方を選ぶか

| ページ数 | 書き方 | 目安 |
|---|---|---|
| 数十まで | `write-pages.mjs` / `append-pages.mjs` | 1ページ 5〜10 秒 |
| 百前後 | `write-pages-slow.mjs` | 続けて 200 ページほど書いたところで 429 が返ったことがある |
| 数百以上 | **sid でのインポート**（下）を 60 万バイトずつ | 2170 ページが6回の送信で通った。1ページずつだと4時間かかる見込みだった |

## Claude が書いたページには印を付ける

**新しく作るページは、題の次の行（2行目）を `by [claude.icon]` にする。**
既存ページに書き足すときは、足した塊の先頭に同じ行を入れる。

- `[claude.icon]` は、ページ `claude` の画像をアイコンとして出す記法。プロジェクトにページ `claude` を作り、画像を1枚置いておく
- **ページ `claude` は消さない・画像を外さない。** 外すとアイコンが出なくなる
- 書き込みは持ち主の PAT（か sid）で行うので、Scrapbox の編集者表示では区別できない。印だけが目印

```json
{"pages":[{"title":"題","lines":["題","by [claude.icon]","1行目"]}]}
```

別のエージェントが書いたものは `by [<名前>.icon]`。
出典を併記するときは `from [出典] by [claude.icon]`（`scrapbox-blog-import` の page-design.md）。
機械的に写しただけのページ（別のデータベースの1件を題・写真・1行で写す、など）には付けなくてよい。そのときは、写し元へのリンクの行を目印にする。

## リンクの張り方（どのプロジェクトでも）

**ページの本文には、そのページについての事実だけを書く。ページを辿りやすくするためのリンクは書かない。**
どのページとどのページがつながっているかは、Scrapbox がページの下に出す関連ページ（リンク・バックリンク・2ホップ）が担う。
自分で書くと、その仕組みを壊す。

普通のウェブページは1ページで完結していないといけないので、関連ページへのリンクを並べる。
Scrapbox ではそれをしない。本文を薄くしておくほど、下の関連ページが役に立つ。

### リンクは、個々のもの（実体）から、まとめの側へ張る

| 張る | 張らない |
|---|---|
| 商品のページ → 作り手 | 作り手のページに商品の一覧 |
| 記事のページ → その記事が属する旅・テーマ | 旅・テーマのページに記事の一覧 |
| 記事の本文の中で、出てきた人・組織 → その人・組織 | 旅のページに「この旅の記事に出てくる人」の一覧 |

- **実体**は商品1つ、記事1本、作り手1者のように、それ自体が中身を持つページ。
  **まとめ**は、実体を束ねるためだけにあるページ（旅、テーマ、年、出典）
- まとめのページがあること自体はよい。**中身は、そのまとめについての1〜2行の説明だけにする**。
  何が属しているかは、実体の側からのリンクで、まとめのページの下に出る
- 一覧は**状態**を書いている。実体は増え、減る。ページに書いた一覧は、実体が増減するたびに古くなる。
  実体の側からリンクしておけば、関連ページは増減に自動で追従する
- **増えないと分かっている一覧（終わった旅の記事）でも書かない。** 古くならないとしても、次の理由が残る

### 一覧のリンクは、関連ページを埋める

まとめのページに一覧を書くと、まとめのページが一覧の全員とつながる。
たとえば旅のページに作り手29者を並べると、ある作り手のページの関連ページに、その作り手の記事に混じって旅のページが出る。
見たいのはその作り手に関係する記事で、旅のページではない。
一覧に並べた語どうしも2ホップでつながるので、関係の薄いページが関連ページに大量に出る。

### 書く前に確かめること

本文にリンクを書くときは、**その語がそのページの中身の一部として出てくるか**を見る。

- 本文の文章の中で出てきた → リンクにする（出てきた場所で毎回）
- 「関連」「この〜に出てくる〜」「〜の一覧」のように、つなぐためだけに並べている → 書かない
- 実体の側に1本リンクを張れば同じつながりが出るなら → そちらに張る

## ページは入口。人が読まないものは書かない

**ページは、人がものを見に来る場所。作業の記録ではない。** 次のものは書かない。

| 書かない | 例 | 代わりに |
|---|---|---|
| 作業の経緯・出どころの説明 | 「写真と商品ページは、2026年12月にオンラインショップから取ったもの」「〜の写真から切り出した。選んだ理由: 〜」 | 画像だけ置く。写っているものの名前（`ラベル: [商品]`、`人: …`）のように、見る人に要るものだけ残す |
| 取れなかったこと・探した場所 | 「本人の写真は見つけられなかった。探したところ: 〜」 | 何も書かない。取れなかったものは作業側の記録（リポジトリ）に数で残す |
| 転送だけのページ（別名・旧題） | `カタカナの題` → `→ [英語の題]` だけのページ | 作らない。別の読みは本体のページに `カナ名: …` と書けば検索で見つかる。本文の略称は本体の題にしてリンクする。人の呼び名は組織名に置き換えず、リンクにしない |
| 抽出・変換の注記 | 「（色はキャプションに明記なし）」「（ページ上の名前: 〜）」 | 書かない |

**経緯はリポジトリに、ページには中身だけ。** 2026-12-14、あるプロジェクトで転送ページ 314 と経緯の行 約1000 を消した。

## 認証

**資格情報はコードに書かず、環境変数で渡す。** コミットすると、ファイルから消しても履歴に残る。

- **PAT**: ユーザー設定 → Personal Access Token タブで発行する。端末に縛る仕組みは見当たらなかった。期限の表示は無い。漏れたら同じ画面で消す
- **sid**: ブラウザの devtools でクッキー `connect.sid` の値を取る。セッションクッキーなので、いつか切れる。切れると 401 か 403
- どちらも自分のアカウントで見られる範囲すべてに届く。1プロジェクトや読み取りだけには絞れない
- 環境変数が残らない環境（毎回作り直されるクラウドのコンテナ）では、その環境の秘密情報の仕組み（環境設定の secret など）で渡す

**取れなかったとき、推測で埋めない。他の手段で取りに行かない。** 無いことをそのまま報告する。

### PAT で通るもの・通らないもの（2026-12-11 に確かめた）

| API | PAT |
|---|---|
| ページ一覧・本文（`/api/pages/...`）、`/files/...` の画像 | 通る |
| 編集 API（作成・書き換え・題の書き換え・削除） | 通る。`patchPage` / `deletePage` |
| 画像アップロード（`/api/gcs/<projectId>/upload-request` → PUT → `verify`） | 通る |
| インポート（`/api/page-data/import`） | **通らない**（`PersonalAccessTokenNotAllowedError`） |
| 書き出し（`/api/page-data/export`）、プロジェクト情報（`/api/projects/<project>`） | **通らない**（401 `NotLoggedInError`） |

通らないものは sid で叩く。`scrapbox-blog-import/scripts/sbupload.py` はプロジェクト ID を `/api/projects` から引くので sid を使う。

## 詰まりやすいところ

### 書き込みの経路は資格情報で決まる

PAT なら HTTP の編集 API（読む → preview に変更を送る → submit に previewId を送る）。
呼び方は worldnine/scrapbox-cosense-mcp の `src/page-writer.ts` に合わせた。
sid なら WebSocket（`@cosense/std` の `patch()`）。編集 API は cookie の書き込みを拒否し、WebSocket は cookie しか通らない。

### WebSocket はプロキシで止まることがある（PAT で回避できる）

2026-11-10、sid の `patchPage`（WebSocket）がクラウドの環境で応答待ちのまま止まった。
プロキシが WebSocket の upgrade を通さない。手元の Mac でも、リネームと削除は応答しなかった。
**PAT なら `patchPage` は HTTP の編集 API を通るので、この問題は無い。**

- 題を変えるのは、`patchPage` で1行目を書き換える。旧題のページは無くなり、新しい題になる。
  **リンク元の `[旧題]` が追従するかは確かめていない。** リンク元があるなら、変えたあと検索して見る
- 題に `[` `]` を入れない（インポートでは全体が落ちた。編集 API では試していない）
- **題は大文字小文字を区別しない。** `Foo bar` を書くと既存の `Foo Bar` を上書きする
- 書いたあとは `getPageLines` か `/api/pages/<project>/<題>` の `persistent` で確かめる

### sid でのインポート（大量に書くとき）

```bash
# import.json = {"pages":[{"title":"題","lines":["題","1行目",...]}]}（lines の先頭は題）
curl -sS -X POST -H "Cookie: connect.sid=$SCRAPBOX_SID" \
  -H "Origin: https://scrapbox.io" -H "Referer: https://scrapbox.io/$SCRAPBOX_PROJECT/" \
  -F "import-file=@import.json;type=application/json" \
  "https://scrapbox.io/api/page-data/import/$SCRAPBOX_PROJECT.json"
```

- `Origin` が無いと `CrossOriginWriteNotAllowedError`
- **既にあるページと同じ題でインポートすると、そのページが上書きされる**
- 1回のファイルは 1MB まで（`File too large`）。60万バイトずつに分けると通る
- 書き出しは `GET https://scrapbox.io/api/page-data/export/<project>.json?metadata=true`（同じクッキー）。書く前に書き出し直して、他の人が触ったページが無いか確かめる
- 画像は `scrapbox-blog-import/scripts/sbupload.py`

### 標準入力は Buffer のまま集めてから文字列にする

```js
const chunks = [];
for await (const c of process.stdin) chunks.push(c);
const input = Buffer.concat(chunks).toString("utf8");
```

細切れを文字列のまま足すと、日本語の1文字が区切りで割れて題が化ける（`U+FFFD` が入る）。
化けた題でページを作ると、元の題のページが消えずに残る。

### npm の設定が要る

`@cosense/std` は JSR にあるので、`scrapbox/.npmrc` の
`@jsr:registry=https://npm.jsr.io` が無いと入らない。
**`option-t` などの依存は npm 本体から取るので、`--registry` で全体を
JSR に向けると 404 になる。** `.npmrc` のスコープ指定でやる。

### ページ一覧は1000件ずつ

`limit` の上限が 1000。`listPages` の中でページングしている。
