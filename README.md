# scrapbox-writing

Scrapbox（Cosense）風のノートを書くときの構造の規則を、エージェント（Claude Code / Codex など）向けの skill にしたもの。
ページの分け方、題の付け方、リンクの向きと埋め込み方、箇条書きの字下げ、インラインコードと鍵括弧の使い分け、ページに書かないもの。

**Cosense の読み書きと書き方の基本は、公式の [helpfeel/cosense-cli](https://github.com/helpfeel/cosense-cli) の skill にある。先にそちらを入れる。**
このリポジトリには、公式の skill に書いてあることは書かない。接続（API、認証、クライアント）も入れない。

| | 何 |
|---|---|
| [skills/scrapbox-writing/SKILL.md](skills/scrapbox-writing/SKILL.md) | 規則の本体。公式との分担の表が先頭にある |

## 使い方

`skills/scrapbox-writing/` を、エージェントの skill の置き場（`.claude/skills/` や `.agents/skills/`）に置くかリンクする。
