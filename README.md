# scrapbox-writing

Scrapbox（Cosense）風のノートを書くときの構造の規則を、エージェント（Claude Code / Codex など）向けの skill にしたもの。
ページの分け方、まとめのページに何を書くか、リンクの向き、別名の扱い、題の付け方、箇条書きの字下げ、ページに書かないもの。

**Cosense の読み書きと書き方の基本は、公式の [helpfeel/cosense-cli](https://github.com/helpfeel/cosense-cli) の skill にある。先にそちらを入れる。**
このリポジトリには、公式の skill に書いてあることは書かない。接続（API、認証、クライアント）も入れない。

| | 何 |
|---|---|
| [skills/scrapbox-writing/SKILL.md](skills/scrapbox-writing/SKILL.md) | 規則の本体。公式との分担の表が先頭にある |
| [skills/scrapbox-writing/scripts/fmt_check.py](skills/scrapbox-writing/scripts/fmt_check.py) | 既にある文を字下げし直したとき、文字が変わっていないかを確かめる |

## 使い方

`skills/scrapbox-writing/` を、エージェントの skill の置き場（`.claude/skills/` や `.agents/skills/`）に置くかリンクする。

## テスト

```bash
python3 skills/scrapbox-writing/scripts/tests.py
```
