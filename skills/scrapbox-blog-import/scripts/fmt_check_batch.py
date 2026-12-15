# usage: python3 fmt_check_batch.py a000 a001 ...   -> prints OK / mismatch per id
import sys,os
D=os.environ.get('WORK', '.').rstrip('/') + '/'  # work dir holding fmt/ and vin/
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from fmt_check import check
for i in sys.argv[1:]:
    o=D+f'fmt/all/out/{i}.txt'
    if not os.path.exists(o): print(i,'MISSING'); continue
    r=check(open(D+f'fmt/all/in/{i}.txt').read().split('\n'), open(o).read().split('\n'))
    print(i,'OK' if r is None else r)
