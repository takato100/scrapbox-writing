"""1 ページの書き方を機械で点検する。  python -X utf8 lint_page.py <page.txt> [...]

page.txt は 1 行目がページ題。error があれば exit 1。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from linter import mechanical as M  # noqa: E402
from linter.scrapbox import parse  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main(paths: list[str]) -> int:
    bad = False
    for p in paths:
        lines = parse(Path(p).read_text(encoding="utf-8-sig"))
        for rule in M.RULES:
            for f in rule(lines):
                bad |= f.severity == "error"
                print(f"{Path(p).name}\t{f.severity}\t{f.rule}\tL{f.line + 1}\t{f.message}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
