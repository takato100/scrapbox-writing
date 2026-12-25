"""機械的リンター。記法・形だけで決まる規則を持つ。

各規則は (lines) -> list[Finding]。severity は error（直す）・warn（見る）・review（ページ集合の点検へ回す）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .scrapbox import Line, display_width


@dataclass
class Finding:
    rule: str
    line: int
    severity: str   # "error" | "warn" | "review"
    message: str


# ---- M01 句点・1 行 2 文 -------------------------------------------
SENT_END = re.compile(r"。|(?<![0-9０-９])．")


def m01_period(lines: list[Line]) -> list[Finding]:
    out = []
    for ln in lines[1:]:
        if ln.blank or ln.in_code:
            continue
        n = len(SENT_END.findall(ln.prose))   # `code`・「引用」・[リンクの題] の中は数えない
        if n >= 2:
            out.append(Finding("M01", ln.no, "error", "1 行に 2 文以上ある"))
        elif n == 1:
            out.append(Finding("M01", ln.no, "error", "「。」を使っている"))
    return out


# ---- M02 table 記法 -------------------------------------------------
def m02_table(lines: list[Line]) -> list[Finding]:
    return [Finding("M02", ln.no, "error", "table: 記法を使っている")
            for ln in lines[1:] if not ln.in_code and ln.body.startswith("table:")]


# ---- M03 表示幅 -----------------------------------------------------
WRAP_WIDTH = 100     # 半角換算。Scrapbox 既定の本文幅で 2 行に折り返す目安
INDENT_WIDTH = 3     # インデント 1 段の見た目（半角換算）


def m03_width(lines: list[Line], limit: int = WRAP_WIDTH, severity: str = "warn") -> list[Finding]:
    out = []
    for ln in lines[1:]:
        if ln.blank or ln.in_code:
            continue
        w = display_width(ln.body) + INDENT_WIDTH * ln.indent
        if w > limit:
            out.append(Finding("M03", ln.no, severity, f"表示幅 {w} が {limit} を超え、折り返す"))
    return out


def _is_from_line(ln: Line) -> bool:
    return ln.indent == 0 and ln.body.startswith("from [")


# ---- M04 レイヤー0 の並置ブロック ----------------------------------
LAYER0_BLOCK_MAX = 2   # 子を持つレイヤー0 の行がこれを超えたら、並置を別ページへ切るべき


def layer0_heads(lines: list[Line]) -> list[Line]:
    heads = []
    for i, ln in enumerate(lines[1:], 1):
        if ln.blank or ln.indent > 0 or _is_from_line(ln) or ln.body.startswith("code:"):
            continue   # code: ブロックは並置のブロックではない
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        if nxt is not None and not nxt.blank and nxt.indent > 0:
            heads.append(ln)
    return heads


def m04_layer0_parallel(lines: list[Line]) -> list[Finding]:
    heads = layer0_heads(lines)
    if len(heads) > LAYER0_BLOCK_MAX:
        return [Finding("M04", heads[0].no, "review",
                        f"レイヤー0 に子を持つブロックが {len(heads)} 個並ぶ（ページ集合の点検で split かを確かめる）")]
    return []


# ---- M05 リンク先の題に含まれる語の二重書き -------------------------
ARROW_LINK = re.compile(r"^(?P<left>.+?)\s*=>\s*\[(?P<title>[^\[\]]+)\]")


def m05_link_dup(lines: list[Line]) -> list[Finding]:
    out = []
    for ln in lines[1:]:
        m = None if ln.in_code else ARROW_LINK.match(ln.body.strip())
        if not m:
            continue
        left = re.sub(r"`[^`]*`", "", m.group("left")).strip()
        if left and left in m.group("title"):
            out.append(Finding("M05", ln.no, "error", f"「{left}」がリンク先の題と二重になっている"))
    return out


# ---- M06 ページ構成についてのメタ記述 -------------------------------
# 地の文（prose）ではリンクは "[]" に置き換わっている
META = re.compile(r"(詳細|詳しく)は.*(\[\]|ページ)|ページ(を|に)分け|別(の)?ページ|このページでは|\[\]\s*(に|へ)(分け|まとめ)")


def m06_meta(lines: list[Line]) -> list[Finding]:
    return [Finding("M06", ln.no, "error", "ページの分け方・構成についてのメタな記述")
            for ln in lines[1:] if not ln.in_code and META.search(ln.prose)]


# ---- M08 リンクの後ろの（ ）で条件分岐を書く -------------------------
LINK_PAREN = re.compile(r"^\[[^\[\]]+\]（(?P<p>[^（）]*)）$")
COND_WORD = re.compile(r"(途中|後|前|場合|とき|時|なら)$")   # （ ）の中身が条件の句で終わる


def m08_condition_paren(lines: list[Line]) -> list[Finding]:
    out = []
    for ln in lines[1:]:
        m = None if ln.in_code else LINK_PAREN.match(ln.body.strip())
        if m and COND_WORD.search(m.group("p")):
            out.append(Finding("M08", ln.no, "error", "条件を（ ）で書いている（`条件 => [リンク]` にする）"))
    return out


# ---- M09 矢印でつないだ連鎖を 1 行に書く ----------
ARROWS = re.compile(r"→|->|⇒|⟶|➡")   # `=>`（条件 => 結果）は推奨の書き方なので含めない


def m09_arrow_chain(lines: list[Line]) -> list[Finding]:
    out = []
    for ln in lines[1:]:
        if not ln.in_code and ARROWS.search(ln.prose):
            out.append(Finding("M09", ln.no, "error", "「→」で手順・方向をつないでいる（箇条書きに展開する）"))
    return out


RULES = [m01_period, m02_table, m03_width, m04_layer0_parallel, m05_link_dup, m06_meta,
         m08_condition_paren, m09_arrow_chain]
