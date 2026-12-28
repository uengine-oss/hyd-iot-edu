"""시험: AI 없이 로봇 개를 한 자리로 보낸다. python plantgo.py "창고 선반 앞" """
import json, sys, urllib.request
def go(path, body=None):
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8137' + path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'}), timeout=30).read())
for _ in range(16):
    s = go('/look'); f = next(x for x in s['보이는 것'] if x['이름'] == sys.argv[1]); a = f['내 앞에서 몇 도']; d = f['거리(m)']
    if d < .35: break
    deg = 0 if '정면' in a else float(a.split()[1][:-1]) * (1 if a.startswith('왼쪽') else -1)
    go('/walk', {'forward': 0, 'turn_left': 1.5 if deg > 0 else -1.5, 'seconds': min(4, abs(deg) / 85)} if abs(deg) > 12 else {'forward': .9, 'turn_left': deg / 57, 'seconds': max(.4, min(1.5, d / .9))})
print(json.dumps(go('/look'), ensure_ascii=False)[:900])
