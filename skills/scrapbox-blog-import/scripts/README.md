# scripts

| ファイル | 使い方 |
|---|---|
| `sbupload.py` | `SCRAPBOX_SID=... python3 sbupload.py <project> <画像>...` → `画像\tURL` を1行ずつ出す。同じ画像は再アップロードしない |
| `fmt_check.py` | `check(元の行, 新しい行)`。字下げ・空行・`[** …]`・行頭の `[* …]` 以外が変わっていなければ `None`、違えば最初の不一致の位置 |
| `fmt_check_batch.py` | `WORK=<作業dir> python3 fmt_check_batch.py id...`。`fmt/all/in/<id>.txt` と `fmt/all/out/<id>.txt` を比べて OK / 不一致を出す |
| `fmt_split.py` | 記事のページを 頭（題〜最初の空行）・本文・足（前後の記事の行）に分ける。足の判定語は `FOOT` |
| `tests.py` | `python3 tests.py` |
