#!/usr/bin/env python3
"""여섯 사이트의 내부 링크를 <a href> 만 따라가 본다(스크립트가 만드는 링크는 세지 않는다). 읽기만 한다.
  python3 -I scripts/link-graph.py          계약서 contracts/언어-링크.md"""
import collections, os, re, statistics
from urllib.parse import urljoin, urlsplit

R = '/home/fortae/winteri/winteri-'
H = {'intro': 'www', 'game': 'game', 'quiz': 'quiz', 'life': 'life', 'tool': 'tool', 'fortune': 'fortune'}
L = ('en', 'ja', 'zh', 'ru', 'es')
P, B, S = {}, {}, {}   # 전체 링크, 바닥글을 뺀 링크, 사이트
for s, h in H.items():
    for d, ds, fs in os.walk(R + s):
        ds[:] = [x for x in ds if x[0] != '.']
        if 'index.html' not in fs:
            continue
        rel = os.path.relpath(d, R + s)
        u = f'https://{h}.winteri.co.kr/' + ('' if rel == '.' else rel + '/')
        t = re.sub(r'(?s)<script.*?</script>|<!--.*?-->', '', open(d + '/index.html', encoding='utf-8').read())
        g = lambda x: {urljoin(u, a).split('#')[0].split('?')[0] for a in re.findall(r'<a\b[^>]*?\shref="([^"]+)"', x)}
        P[u], B[u], S[u] = g(t), g(re.sub(r'(?s)<footer.*?</footer>', '', t)), s

def lang(u):
    x = urlsplit(u).path.strip('/').split('/')[-1]
    return x if x in L else 'ko'

seen, q = {'https://www.winteri.co.kr/': 0}, collections.deque(['https://www.winteri.co.kr/'])
while q:
    u = q.popleft()
    for v in P[u]:
        if v in P and v not in seen:
            seen[v] = seen[u] + 1; q.append(v)
print(f'www 홈에서 링크로 닿는 쪽 {len(seen)}/{len(P)}')
inn = collections.Counter(v for u in B for v in B[u] if v in B and v != u)
for s in H:
    a = [u for u in P if S[u] == s]
    ko, tr = [u for u in a if lang(u) == 'ko'], [u for u in a if lang(u) != 'ko']
    c = sorted((inn[u], urlsplit(u).path) for u in ko if urlsplit(u).path != '/')
    print(f"{s:8} 한국어 {sum(u in seen for u in ko)}/{len(ko)} · 번역 {sum(u in seen for u in tr)}/{len(tr)} · 바닥글을 뺀 들어오는 링크(한국어) 중앙 {statistics.median(x for x, _ in c)}, 3개 미만 {sum(x < 3 for x, _ in c)}쪽 {[p for x, p in c if x < 3][:5]}")
