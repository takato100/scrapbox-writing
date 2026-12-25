"""Scrapbox ページの解析（行・インデント・リンク・コード・表示幅）。

ページ固有の語は持たない。Scrapbox 記法だけを扱う。
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

ICON_RE = re.compile(r"\[[^\[\]]+\.icon(?:\*\d+)?\]")
CODE_RE = re.compile(r"`[^`]*`")
# [text] / [text url] / [url text]。装飾記法 [* x] [/ x] [- x] は除く
LINK_RE = re.compile(r"\[(?![*/\-_!])([^\[\]]+?)\]")
QUOTE_RE = re.compile(r"「[^」]*」")


@dataclass
class Line:
    no: int            # 0 始まり（0 はタイトル行）
    raw: str
    indent: int        # 先頭のタブ・半角スペースの数（全角スペースは注記なので別扱い）
    body: str          # インデントを除いた本文
    blank: bool
    code_free: str = field(default="")   # `code` を除いた本文
    links: list[str] = field(default_factory=list)
    in_code: bool = False                # code: ブロックの中身の行
    prose: str = field(default="")       # 地の文（`code`・「引用」・[リンクの題] を除いた本文）


def _indent_of(raw: str) -> tuple[int, str]:
    i = 0
    while i < len(raw) and raw[i] in "\t ":
        i += 1
    return i, raw[i:]


def parse(text: str) -> list[Line]:
    out: list[Line] = []
    code_indent: int | None = None   # code: の見出しの行のインデント（その中にいる間）
    for no, raw in enumerate(text.replace("\r\n", "\n").split("\n")):
        ind, body = _indent_of(raw)
        in_code = False
        if code_indent is not None:
            if body.strip() and ind > code_indent:
                in_code = True
            elif body.strip():
                code_indent = None
        if not in_code and body.startswith("code:"):
            code_indent = ind
        cf = CODE_RE.sub("", body)
        links = [m.group(1).strip() for m in LINK_RE.finditer(ICON_RE.sub("", cf))]
        prose = LINK_RE.sub("[]", QUOTE_RE.sub("「」", ICON_RE.sub("", cf)))
        out.append(Line(no=no, raw=raw, indent=ind, body=body, blank=(body.strip() == ""),
                        code_free=cf, links=links, in_code=in_code, prose=prose))
    # 末尾の空行は落とす
    while out and out[-1].blank and out[-1].no > 0:
        out.pop()
    return out


def char_width(ch: str) -> int:
    """半角 = 1、全角 = 2（表示幅の単位）。"""
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F", "A") else 1


def display_width(text: str) -> int:
    """Scrapbox の見た目の幅（半角 1・全角 2）。

    - `[xxxx.icon]` は全角 1 文字（= 2）として数える
    - リンクの [ ] とコードの ` は表示されないので数えない
    """
    s = ICON_RE.sub("あ", text)              # アイコン → 全角 1 文字
    s = s.replace("`", "")
    s = re.sub(r"\[(?![*/\-_!])([^\[\]]+?)\]", r"\1", s)  # リンクの括弧を外す
    return sum(char_width(c) for c in s)
