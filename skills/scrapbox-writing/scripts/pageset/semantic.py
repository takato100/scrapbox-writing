"""意味層: Jev に、着目ページと隣のページを渡して観点ごとの確からしさ（0〜1）を聞く。

入力と問いのハッシュでキャッシュする。使ったトークンは cache/usage.jsonl に残す（本文・鍵は残さない）。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
from pathlib import Path

JEV_DIR = os.environ.get("JEV_CLIENT_DIR", "D:/tool_management/jev_call")
CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
CACHE = CACHE_DIR / "semantic.jsonl"
USAGE = CACHE_DIR / "usage.jsonl"
REPEAT = 3                          # 同じ入力でも境目で揺れるので、平均を取る
_LOCK = threading.Lock()
USD_PER_TOKEN = 0.042 / 1_000_000   # jev-1.14.0 の入力（出力は無料）

PURPOSE = (
    "Scrapbox（Cosense）のページ集合を、書いたあとで整理する。着目ページ target を、そのまま残すか、"
    "分けるか、別のページへ戻すか、消すかを決める材料を集める。"
    "1 行目は題、`from [親]` は親ページへの導線、字下げは従属、[題] は別ページへのリンク。"
    "リンクを並べて別ページへ送っているだけの行は、中身を抱えていることにならない。"
)


def _noul(q: str, yes: str, no: str) -> dict:
    return {"type": "noul", "instructions": q, "criteria": {"true": yes, "false": no}}


QUESTIONS: dict[str, dict] = {
    "parallel_bodies": _noul(
        "target は、それぞれが独立した手順や詳しい説明を持つ、同格の塊を 2 つ以上 1 ページに抱えているか",
        "方式ごと・種類ごと・向きごと・系統ごとの塊が並び、どの塊にも読むだけの手順や詳細があり、片方だけを読みたい読者がいる",
        "塊が 1 つの主題の内訳・段階・属性であるか、中身が短い列挙かリンクだけである",
    ),
    "mixed_views": _noul(
        "target には、別々の切り口（流れ・時間・組織・道具・決まりなど）の話が同じ重さで混ざっているか",
        "題が示す切り口とは別の切り口の塊が、題の説明に必要でないのに並んでいる",
        "どの塊も題が示す 1 つの切り口に従っている",
    ),
    "catalog": _noul(
        "target は、いろいろな物やサービスの名前に短い説明を付けて寄せ集めただけで、これを開いて読む場面が思い当たらないページか",
        "各項目の役割を一言ずつ並べただけで、項目どうしに順序も選び方もなく、必要なら個々のページや他の場所で分かる",
        "手順・判断・構成・記録など、このページを開いて使う場面がある",
    ),
    "fragment": _noul(
        "target は、neighbors の中の 1 つのページの一部分にすぎず、そのページの中で続けて読むほうが自然か",
        "そのページを読む人しか target を必要とせず、分けたために行き来が増えているだけである",
        "target だけを読みたい場面があるか、複数のページから参照されるか、独立した主題を持つ",
    ),
    "usable_alone": _noul(
        "target は、いまの形のまま 1 つの用事で開いて、それだけで役に立つページか",
        "開く場面が 1 つに決まり、中身がその場面に過不足なく合っている",
        "用事に関係の無い部分が多いか、読む場面が無い",
    ),
    "role_list": _noul(
        "target の見出しは互いに別々の物・道具・サービス・システムの名前で、その下にそれぞれの役割や説明が少しずつ付いているだけか",
        "名前と役割の組を並べた紹介で、つなげて読む筋が無い。同じ用事で全部の項目を使う読者がいない",
        "見出しが手順・段階・作業・1 つの組織の内訳・選ぶための比較・ある目的のためにそろえる物である。または名前の並びではない",
    ),
    "step_detail": _noul(
        "target は、linked_from のページに書かれた 1 つの手順・1 つの項目を補う数行だけの中身か",
        "linked_from のページのその行の下に字下げで書けば足りる量と内容である",
        "自分の手順・一覧・説明として完結していて、その行の下に書くと元のページの筋が途切れる",
    ),
    "separate_use": _noul(
        "target の中の話のまとまりは、別々の日・別々の用事で 1 つずつ読まれるか。見出しが無くても、話の変わり目で分けて考える",
        "まとまりごとに使う時期や読む人が違い、それぞれに具体的な中身がある",
        "全部が 1 つの用事の中で続けて使われるか、まとまりが 1 つしかない",
    ),
    "leftover": _noul(
        "target は、済んだ用事・書きかけ・思いつきが整理されずに残ったものか",
        "済・仮・あとで、のような途中の印や、つながりの無い語が並ぶ",
        "まとまった内容として書かれている",
    ),
    "duplicate": _noul(
        "neighbors の中に、target と同じ困りごと・同じ作業・同じ対象を扱い、中身の多くが重なる別のページがあるか",
        "2 枚を読み比べると同じ話で、1 枚にまとめられる",
        "対象が違うか、片方が全体でもう片方が一部分か、案内とその先の関係である",
    ),
    "same_topic_host": _noul(
        "neighbors の中に、target と同じ対象を扱い、本文がほとんど無く、詳しい中身を target 1 枚に預けているページがあるか",
        "そのページは target への案内だけが主な中身で、2 枚を 1 枚にしても長くならず、題も 1 つで済む",
        "そのページは複数の子ページを束ねる入口であるか、自分の中身を十分に持つか、target とは対象が違う",
    ),
}

ACTION = {
    "type": "choice",
    "instructions": "target に取るべき整理の操作を 1 つ選ぶ",
    "criteria": {
        "keep": "1 つの主題に絞られ、開く場面がある。リンクを束ねた入口、1 つの手順、1 つの対象の内訳や段階、"
                "同じ用事で全部使う一覧、複数のページから参照される短いページ",
        "split": "別々の場面で読まれる話のまとまりが 2 つ以上、それぞれ具体的な中身を持って 1 ページにあり、"
                 "その中身はほかのページに無い",
        "merge": "特定の 1 ページの手順や項目の一部としてしか読まれない断片。"
                 "または、neighbors の 1 ページと同じ主題を重ねて書いている",
        "delete": "開いて用を足せる場面が無い。名前の寄せ集め、済んだ用事や走り書きの残り、中身がほかのページにある一覧",
    },
}


def build_state(target: str, pages: dict[str, str], feats: dict) -> dict:
    near = list(dict.fromkeys(feats["hosts"] + feats["inbound"] + feats["outbound"]))
    if len(pages) <= 8:   # 小さい集合は全部見せる
        near += [t for t in pages if t != target and t not in near]
    return {
        "purpose": PURPOSE,
        "target": pages[target][:8000],
        "linked_from": feats["inbound"],
        "neighbors": {t: pages[t][:1500] for t in near[:12] if t in pages},
    }


def _load() -> dict[str, dict]:
    out = {}
    if CACHE.is_file():
        for line in CACHE.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            out[r["key"]] = r["scores"]
    return out


def _append(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def judge(target: str, pages: dict[str, str], feats: dict) -> dict[str, float]:
    body = {"state": build_state(target, pages, feats), "questions": {**QUESTIONS, "action": ACTION}}
    raw = json.dumps([REPEAT, body], ensure_ascii=False, sort_keys=True)
    key = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    with _LOCK:
        hit = _load().get(key)
        if JEV_DIR not in sys.path:
            sys.path.insert(0, JEV_DIR)
    if hit:
        return hit
    from jev_client import ask  # type: ignore

    runs, tokens = [], 0
    for _ in range(REPEAT):
        res = ask(body)
        ans = res["answers"]
        one = {q: float(ans[q]["noul"]) for q in QUESTIONS}
        one.update({f"p_{k}": float(v) for k, v in ans["action"]["probabilities"].items()})
        runs.append(one)
        tokens += int((res.get("usage") or {}).get("input_tokens") or 0)
    scores = {k: round(sum(r[k] for r in runs) / len(runs), 4) for k in runs[0]}
    with _LOCK:
        _append(USAGE, {"key": key[:12], "input_tokens": tokens, "usd": tokens * USD_PER_TOKEN})
        _append(CACHE, {"key": key, "scores": scores})
    return scores
