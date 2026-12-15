# scrapbox-skills

Scrapbox（Cosense）をエージェント（Claude Code / Codex など）から読み書きするための skill と、小さなクライアント。

| | 何 |
|---|---|
| [skills/scrapbox-connect](skills/scrapbox-connect/SKILL.md) | 認証（PAT と sid の使い分け）、読み書きの API、大量に書くときのインポート、詰まりやすいところ。どのプロジェクトにも効くページの作り方（一覧を書かない、実体からまとめへリンクする、作業の経緯をページに書かない） |
| [skills/scrapbox-blog-import](skills/scrapbox-blog-import/SKILL.md) | ブログを読みやすい Scrapbox プロジェクトに組み直す規則（ページの単位、本文中のリンク、名前、画像、本文の字下げ）と、整形の検査・画像アップロードのスクリプト |
| [scrapbox/](scrapbox/) | Node のクライアント（`scrapbox-client.mjs`）と、標準入力の JSON でページを書く・消すスクリプト |

## 使い方

```bash
export SCRAPBOX_PROJECT=<プロジェクト名>
export SCRAPBOX_PAT=<Personal Access Token>
export SCRAPBOX_SID=<connect.sid>   # インポート・書き出し・画像アップロードのときだけ
cd scrapbox && npm install --silent
echo '{"pages":[{"title":"試し","lines":["試し","by [claude.icon]","1行目"]}]}' | node write-pages.mjs
```

skill として使うときは `skills/` の下をエージェントの skill の置き場（`.claude/skills/` や `.agents/skills/`）に置くかリンクする。
skill の中のパス `scrapbox/...` はこのリポジトリのルートから見た位置。

資格情報はコードに書かない。環境変数で渡す。

## テスト

```bash
python3 skills/scrapbox-blog-import/scripts/tests.py
```
