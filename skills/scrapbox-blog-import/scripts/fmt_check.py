# verify a formatted body keeps the original text exactly (only layout may change)
import re
def core(lines):
    out = []
    for l in lines:
        l = l.strip(' \t　') if l.strip() else ''
        if not l: continue
        m = re.fullmatch(r'\[\*{1,3} (.*)\]', l)
        if m: l = m.group(1)
        l = re.sub(r'^\[\* ([^\[\]]+)\]', r'\1', l)
        out.append(l)
    return re.sub(r'\s+', '', ''.join(out))
def check(orig, new):
    a, b = core(orig), core(new)
    if a == b: return None
    k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return f'mismatch at {k}: orig …{a[max(0,k-30):k+30]}… new …{b[max(0,k-30):k+30]}…'
