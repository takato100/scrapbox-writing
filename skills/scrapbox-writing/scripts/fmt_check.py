"""既にある文を字下げし直したとき、文字が1字も変わっていないかを確かめる。

check(元の行, 新しい行) は、行頭の空白・空行・行の分け方の違いだけなら None、
それ以外が変わっていれば最初の不一致の位置を返す。
"""
import re


def core(lines):
    return re.sub(r'\s+', '', ''.join(lines))


def check(orig, new):
    a, b = core(orig), core(new)
    if a == b:
        return None
    k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return f'mismatch at {k}: orig …{a[max(0, k - 30):k + 30]}… new …{b[max(0, k - 30):k + 30]}…'
