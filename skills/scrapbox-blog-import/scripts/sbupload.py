# usage: python3 sbupload.py <project> <file>...   -> prints "file\turl"
import sys, json, hashlib, os, re, urllib.request
# プロジェクト ID を引く /api/projects は PAT では通らないので、sid（connect.sid クッキー）を使う
SID = os.environ.get('SCRAPBOX_SID') or sys.exit('環境変数 SCRAPBOX_SID に connect.sid の値を入れる')
proj = sys.argv[1]
H = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36', 'Cookie': f'connect.sid={SID}', 'Origin': 'https://scrapbox.io', 'Referer': f'https://scrapbox.io/{proj}/'}
def req(url, data=None, method=None, headers=None):
    h = dict(H); h.update(headers or {})
    r = urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h), timeout=60)
    return r.read()
pid = json.loads(req(f'https://scrapbox.io/api/projects/{proj}'))['id']
for f in sys.argv[2:]:
    b = open(f, 'rb').read(); md5 = hashlib.md5(b).hexdigest()
    ct = 'image/png' if f.endswith('.png') else 'image/jpeg'
    j = json.loads(req(f'https://scrapbox.io/api/gcs/{pid}/upload-request', json.dumps(dict(md5=md5, size=len(b), contentType=ct, name=os.path.basename(f))).encode(), 'POST', {'Content-Type': 'application/json;charset=utf-8'}))
    if 'embedUrl' not in j:
        urllib.request.urlopen(urllib.request.Request(j['signedUrl'], data=b, method='PUT', headers={'Content-Type': ct}), timeout=120).read()
        j = json.loads(req(f'https://scrapbox.io/api/gcs/{pid}/verify', json.dumps(dict(md5=md5, fileId=j['fileId'])).encode(), 'POST', {'Content-Type': 'application/json;charset=utf-8'}))
    print(f + '\t' + j['embedUrl'], flush=True)
