"""ページ集合の操作（keep / split / merge / delete）を決める。

  python -X utf8 refactor_eval.py --input cases.json             -> {"<id>": "<操作>", ...}
  python -X utf8 refactor_eval.py --input cases.json --explain   -> 決め手と確からしさも出す
  --no-jev で機械だけの判定にする
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pageset.decide import decide  # noqa: E402

for st in (sys.stdout, sys.stderr):
    if hasattr(st, "reconfigure"):
        st.reconfigure(encoding="utf-8")


def judge_case(c: dict, use_jev: bool) -> dict:
    try:
        return decide(c["target_title"], c["pages"], use_jev)
    except Exception as exc:   # Jev に届かないときだけ機械へ落とす。入力の誤りはそのまま落とす
        if type(exc).__name__ not in ("JevError", "ModuleNotFoundError"):
            raise
        print(f"warning: {c['id']}: Jev を呼べず機械だけで判定した（{type(exc).__name__}）", file=sys.stderr)
        return decide(c["target_title"], c["pages"], False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("--no-jev", action="store_true")
    a = ap.parse_args()
    cases = json.loads(Path(a.input).read_text(encoding="utf-8-sig"))["cases"]
    for c in cases:
        if c["target_title"] not in c["pages"]:
            sys.exit(f"{c['id']}: 着目ページ「{c['target_title']}」の本文が pages に無い")
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda c: judge_case(c, not a.no_jev), cases))
    out = {c["id"]: r if a.explain else r["action"] for c, r in zip(cases, results)}
    print(json.dumps(out, ensure_ascii=False, indent=2 if a.explain else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
