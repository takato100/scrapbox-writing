"""判断層: 構造（機械）と観点の確からしさ（Jev）を組み合わせて操作を 1 つ決める。

線は開発用のケースで決めた（測り方と弱い所は workspace のレポート）。順番は delete → merge → split → keep。
"""
from __future__ import annotations

from . import semantic, structure

LINE = {
    # delete
    "leftover": 0.50, "catalog": 0.40, "role_list": 0.10, "usable_max": 0.80, "delete_inbound_max": 2,
    # merge
    "fragment": 0.34, "step_detail": 0.50, "fragment_lines": 8,   # 参照元 1 枚の、1 項目の補足
    "duplicate": 0.60,                                            # 同じ主題の重複
    "same_topic_host": 0.42,                                      # 薄い親と 1 枚の子
    # split
    "parallel": 0.55, "separate": 0.50,                           # 同格の塊の並置
    "separate_plus_mixed": 1.40, "p_split": 0.50,                 # 切り口の混在
    "mixed_links": 0.70,                                          # 同上（リンクが主のページ）
    "p_choice": 0.50, "split_min_lines": 8,                       # Jev の直接の選択を使う線
    "flat_lines": 8, "flat_separate": 0.70, "flat_mixed": 0.55,   # 見出しの無い平らなページ
}


def _single_child_host(target: str, f: dict) -> str | None:
    """題の後ろに語を足すと target の題になり、そういう子が target 1 枚だけの親ページ。"""
    for h in f["inbound"]:
        if not target.startswith(h):
            continue
        siblings = [t for t in f["parsed"][h].links if t not in (h, target) and t.startswith(h)]
        if not siblings:
            return h
    return None


def decide(target: str, pages: dict[str, str], use_jev: bool = True) -> dict:
    f = structure.features(target, pages)
    host = _single_child_host(target, f)
    if not use_jev:
        return {"action": _mechanical(f, host), "why": "機械だけの判定（Jev なし）", "scores": {}}
    s = semantic.judge(target, pages, f)
    action, why = _delete(f, s) or _merge(f, s, host) or _split(f, s) or _choice(f, s) \
        or ("keep", "1 つの主題に絞られている")
    return {"action": action, "why": why, "scores": s}


def _delete(f: dict, s: dict) -> tuple[str, str] | None:
    if len(f["inbound"]) > LINE["delete_inbound_max"]:   # 何枚ものページから辿られるなら、読む場面がある
        return None
    if s["leftover"] >= LINE["leftover"] and s["p_keep"] < LINE["p_choice"]:
        return "delete", "済んだ用事・走り書きの残り"
    if s["catalog"] >= LINE["catalog"] and s["role_list"] >= LINE["role_list"] \
            and s["usable_alone"] < LINE["usable_max"]:
        return "delete", "寄せ集めの一覧で、読む場面が無い"
    return None


def _merge(f: dict, s: dict, host: str | None) -> tuple[str, str] | None:
    me, bodies = f["page"], f["content_blocks"]
    if host and len(bodies) >= 2 and s["same_topic_host"] >= LINE["same_topic_host"]:
        return "merge", f"[{host}] が中身をこの 1 枚に預けている"
    if len(f["inbound"]) == 1 and len(me.blocks) <= 1 and me.n_lines <= LINE["fragment_lines"] \
            and s["fragment"] >= LINE["fragment"] and s["step_detail"] >= LINE["step_detail"]:
        return "merge", f"[{f['inbound'][0]}] の一部としてしか読まれない"
    if len(bodies) <= 1 and s["duplicate"] >= LINE["duplicate"]:
        return "merge", "同じ主題のページがもう 1 枚ある"
    return None


def _split(f: dict, s: dict) -> tuple[str, str] | None:
    me, bodies = f["page"], f["content_blocks"]
    sep, mix = s["separate_use"], s["mixed_views"]
    if len(bodies) >= 2 and s["parallel_bodies"] >= LINE["parallel"] and sep >= LINE["separate"]:
        return "split", "中身を持つ同格の塊が並ぶ"
    if len(me.blocks) >= 3:
        if len(bodies) >= 2 and (sep + mix >= LINE["separate_plus_mixed"] or s["p_split"] >= LINE["p_split"]):
            return "split", "別の切り口の塊が混ざる"
        if len(bodies) < 2 and mix >= LINE["mixed_links"]:
            return "split", "別の切り口のリンクが混ざる"
    if not me.blocks and me.n_lines >= LINE["flat_lines"] and sep >= LINE["flat_separate"] \
            and mix >= LINE["flat_mixed"]:
        return "split", "見出しの無いまま、別々に読まれる話が続く"
    return None


def _choice(f: dict, s: dict) -> tuple[str, str] | None:
    """観点の規則が何も言わないとき、Jev が直接選んだ操作を使う。数えて分かる矛盾があれば採らない。"""
    me = f["page"]
    act = max(("keep", "split", "merge", "delete"), key=lambda a: s["p_" + a])
    if act == "keep" or s["p_" + act] < LINE["p_choice"]:
        return None
    if me.blocks and not f["content_blocks"]:            # リンクを束ねた入口は、中身を抱えていない
        return None
    if act in ("merge", "delete") and len(f["inbound"]) > LINE["delete_inbound_max"]:
        return None                                      # 何枚ものページから辿られる
    if act == "split" and me.blocks and sum(b.own_lines >= 2 for b in f["content_blocks"]) < 2 \
            and me.n_lines < LINE["split_min_lines"]:
        return None                                      # 切り出すほどの中身が無い
    return act, "Jev の直接の選択"


def _mechanical(f: dict, host: str | None) -> str:
    """Jev に届かないときの代わり。数えられる形だけで決めるので粗い。delete は出さない。"""
    if host and len(f["content_blocks"]) >= 2:
        return "merge"
    if sum(1 for b in f["content_blocks"] if b.own_lines >= 2) >= 3:
        return "split"
    return "keep"
