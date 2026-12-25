"""機械層: ページの集合からリンクのグラフとブロック構造を取り出す。特定の題や業務の語は持たない。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CODE_RE = re.compile(r"`[^`]*`")
LINK_RE = re.compile(r"\[(?![*/\-_!])([^\[\]]+?)\]")
FROM_RE = re.compile(r"^from\s+\[([^\[\]]+)\]\s*$")
ICON_RE = re.compile(r"\.icon(\*\d+)?$")


def links_of(text: str) -> list[str]:
    found = (m.group(1).strip() for m in LINK_RE.finditer(CODE_RE.sub("", text)))
    return [x for x in found if not ICON_RE.search(x) and not re.match(r"https?://", x)]


@dataclass
class Block:
    head: str
    children: list[tuple[int, str]] = field(default_factory=list)  # (字下げ, 本文)

    @property
    def own_lines(self) -> int:
        """リンクだけの行を除いた、中身を持つ子の行の数。"""
        return sum(1 for _, b in self.children if LINK_RE.sub("", b).strip(" ・、（）()"))


@dataclass
class Page:
    title: str
    parents: list[str]
    lead: list[str]          # 子を持たないレイヤー0 の行
    blocks: list[Block]      # 子を持つレイヤー0 の行
    links: list[str]
    n_lines: int


def parse(title: str, text: str) -> Page:
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].strip() == title:
        lines = lines[1:]
    parents, blocks = [], []
    cur: Block | None = None
    n = 0
    for raw in lines:
        body = raw.strip()
        if not body:
            continue
        n += 1
        indent = len(raw) - len(raw.lstrip("\t 　"))
        if indent == 0:
            m = FROM_RE.match(body)
            if m:
                parents.append(m.group(1).strip())
                cur = None
                continue
            cur = Block(body)
            blocks.append(cur)
        elif cur is not None:
            cur.children.append((indent, body))
        else:
            cur = Block("", [(indent, body)])
            blocks.append(cur)
    return Page(title, parents, [b.head for b in blocks if not b.children],
                [b for b in blocks if b.children], links_of("\n".join(lines)), n)


def features(target: str, pages: dict[str, str]) -> dict:
    parsed = {t: parse(t, x) for t, x in pages.items()}
    me = parsed[target]
    inbound = [t for t, p in parsed.items() if t != target and target in p.links]
    outbound = [t for t in dict.fromkeys(me.links) if t != target]
    # 親 = target へリンクし、target からも指される（from か本文）ページ
    hosts = [t for t in inbound if t in me.parents or t in me.links]
    return {"page": me, "parsed": parsed, "inbound": inbound, "outbound": outbound, "hosts": hosts,
            "content_blocks": [b for b in me.blocks if b.own_lines >= 1]}
