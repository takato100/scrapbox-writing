---
name: scrapbox-blog-import
description: ブログやサイトの文章を、読みやすい Scrapbox（Cosense）プロジェクトに組み直す手順と規則。「このブログをScrapboxにして」「Scrapboxで読めるようにして」「インデックス化して」と言われたとき、組み直したプロジェクトを直すときに使う。ページの単位（記事・実体・まとめ・実体×年）、本文中のリンクの付け方、名前の付け方、画像、本文の字下げの整形と、その検査を持つ。
---

# ブログを Scrapbox に組み直す

接続（認証、書き込み、インポート）は `scrapbox-connect` skill にある。先にそれを読む。

ここにあるのは、2026-12 に約440記事の個人ブログを Scrapbox プロジェクトに組み直したときに、
読み手に直されながら決まった規則のうち、どのブログにも効くもの。

| 何 | どこ |
|---|---|
| ページの単位、リンクの張り方、名前の付け方、画像 | [references/page-design.md](references/page-design.md) |
| 本文中の固有名詞をリンクにする手順（辞書ではなく、読んで拾う） | [references/body-linking.md](references/body-linking.md) |
| 本文の整形（字下げ・箇条書き）の規則と、エージェントへの渡し方 | [references/body-format.md](references/body-format.md) |
| 画像アップロード、整形の検査 | `scripts/` |

新しいブログでやるときは、page-design.md と body-format.md を読んでから始める。
収集（クロール・パース）とページの生成は、ブログごとに書く。ここには置かない。

## 流れ

1. 元の記事を全部集める（月別アーカイブ・記事間リンク・REST API など、ブログに合わせて）。**件数を数え、取れなかった記事を数える**
2. page-design.md の単位でページを組んだ JSON（`{"pages":[{"title","lines"}]}`）を作る
3. 本文を整形する（body-format.md）。`scripts/fmt_check.py` が通ったものだけ差し替える
4. 本文の固有名詞をリンクにする（body-linking.md）
5. 60万バイトずつに分けて sid でインポートする（`scrapbox-connect`）
6. 書き出し直して、書いたものと一致するか、壊れたリンク・残った別名が無いかを数える
