#!/usr/bin/env python3
"""PostToolUse hook: cosense previewEdit の結果に対し scrapbox-writing 機械リンターを強制実行する。

対象: Bash / PowerShell で `cosense previewEdit` を実行した直後の出力（page (after apply)）。
判定（skills/scrapbox-writing/scripts/linter/mechanical.py を使用）:
  - error（句点/1行2文・table:・リンク二重書き・メタ記述・条件の括弧書き・矢印連鎖等）: exit 2 で差し戻し
  - review（子を持つレイヤー0の塊が 3 つ以上）: exit 2 で refactor_eval.py によるページ集合整理を促す
  - warn（表示幅オーバー）: error/review と併記（単独 warn のみでも注意表示）
失敗時は黙って通す（fail open）。無効化: SCRAPBOX_SPLIT_GUARD=0。
単体実行: python -X utf8 check_page_split.py --file <path>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8-sig")
except Exception:
    pass

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills/scrapbox-writing/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from linter import mechanical as M  # noqa: E402
from linter.scrapbox import parse  # noqa: E402

PREVIEW_CMD_RE = re.compile(r"\bcosense\b[^\n]*\bpreviewEdit\b")
LINE_ID_SUFFIX_RE = re.compile(r" # [A-Za-z0-9_-]+$")


def extract_command(data: dict) -> str:
    ti = data.get("tool_input") or {}
    if not isinstance(ti, dict):
        return ""
    cmd = ti.get("command") or ti.get("CommandLine") or ""
    if isinstance(cmd, list):
        cmd = " ".join(str(c) for c in cmd)
    return str(cmd)


def extract_response_text(data: dict) -> str:
    resp = data.get("tool_response")
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        parts = []
        for k in ("stdout", "output", "content", "text"):
            v = resp.get(k)
            if isinstance(v, str) and v:
                parts.append(v)
        return "\n".join(parts)
    if isinstance(resp, list):
        return "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in resp
        )
    return ""


def parse_preview_page(preview_text: str) -> tuple[str | None, list[str] | None]:
    """formatPreview の出力から (title, body_lines) を取り出す。無ければ (None, None)。"""
    lines = preview_text.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if ln.strip() == "page (after apply):":
            start = i + 1
            break
    if start is None:
        return None, None

    page_lines: list[str] = []
    for ln in lines[start:]:
        if ln == "":
            break
        if ln.startswith(("> ", "* ")):
            raw = LINE_ID_SUFFIX_RE.sub("", ln[2:])
            page_lines.append(raw)
        elif ln.startswith("  "):
            page_lines.append(ln[2:])
        else:
            break

    if not page_lines:
        return None, None
    return page_lines[0], page_lines[1:]


def inspect_page(title: str, body_lines: list[str]) -> tuple[list, list, list]:
    text = "\n".join([title] + body_lines)
    parsed = parse(text)
    errors, reviews, warns = [], [], []
    for rule in M.RULES:
        for f in rule(parsed):
            if f.severity == "error":
                errors.append(f)
            elif f.severity == "review":
                reviews.append(f)
            else:
                warns.append(f)
    return errors, reviews, warns


def format_feedback(title: str, errors: list, reviews: list, warns: list) -> str | None:
    if not errors and not reviews and not warns:
        return None
    out = [f"[scrapbox-writing] 「{title}」の previewEdit を機械検査しました:"]
    for f in errors:
        out.append(f"- [ERROR] {f.rule} (L{f.line + 1}): {f.message}")
    for f in reviews:
        out.append(f"- [REVIEW] {f.rule} (L{f.line + 1}): {f.message}")
    for f in warns:
        out.append(f"- [WARN] {f.rule} (L{f.line + 1}): {f.message}")

    if errors:
        out.append(
            "- 次の一手: ERROR を直してから previewEdit をやり直してください（submitEdit しないでください）。"
        )
    if reviews:
        out.append(
            "- 次の一手: ページ集合の整理が必要です。`refactor_eval.py --input cases.json --explain` と"
            " `scrapbox-writing` §1 の問いで `split`/`merge`/`delete`/`keep` を確認してください。"
        )
    return "\n".join(out)


def run_hook() -> int:
    if os.environ.get("SCRAPBOX_SPLIT_GUARD") == "0":
        return 0
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0

    cmd = extract_command(data)
    if not PREVIEW_CMD_RE.search(cmd):
        return 0

    resp_text = extract_response_text(data)
    if not resp_text:
        return 0

    title, body_lines = parse_preview_page(resp_text)
    if title is None or body_lines is None:
        return 0

    errors, reviews, warns = inspect_page(title, body_lines)
    msg = format_feedback(title, errors, reviews, warns)
    if not msg:
        return 0

    print(msg, file=sys.stderr)
    # error または review があるときは exit 2 でブロック/差し戻し
    return 2 if (errors or reviews) else 0


def run_file(path: str) -> int:
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if not lines:
        return 0
    errors, reviews, warns = inspect_page(lines[0], lines[1:])
    msg = format_feedback(lines[0], errors, reviews, warns)
    if msg:
        print(msg, file=sys.stderr)
        return 2 if (errors or reviews) else 0
    print(f"OK: 「{lines[0]}」 (errors=0, reviews=0, warns=0)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--file", help="単体チェック用のプレーンテキスト（1行目がタイトル）")
    args, _ = parser.parse_known_args()
    if args.file:
        return run_file(args.file)
    return run_hook()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
