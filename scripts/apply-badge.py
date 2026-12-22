#!/usr/bin/env python3
"""new·upd 배지를 5일만 보이게 맞춘다 (contracts/업데이트-영역.md 5절, 사장님 지시 2026-12-22).

  python3 -I scripts/apply-badge.py <사이트 폴더>            # 바뀔 것만 본다
  python3 -I scripts/apply-badge.py <사이트 폴더> --write    # 쓴다 (그 사이트 담당이 한다)

하는 일 (여러 번 돌려도 결과가 같다)
(1) 배지에 날짜를 적는다: <span class="badge upd" data-d="2026-12-22">.
    업데이트 영역의 배지는 그 줄의 <time datetime>, 카드의 배지는 한국어 홈 업데이트 영역에서
    같은 콘텐츠·같은 종류 줄 가운데 가장 늦은 날짜. 이미 적힌 data-d 는 그대로 둔다.
(2) 날짜를 찾지 못했거나 5일이 지난 배지는 마크업에서 뺀다 (업데이트 영역의 줄 자체는 남긴다).
(3) 배지가 있는 페이지의 </head> 바로 앞에 '5일 지난 배지를 숨기는' 한 줄을 넣고, 배지가 없는 페이지에서는 뺀다.
"""
import os, re, sys
from datetime import datetime, timedelta, timezone

DAYS = 5   # 올린 날을 1일째로 센다 — 12-22 에 올리면 12-26 까지 보이고 12-27 0시(한국 시간)에 사라진다
LINE = ('<script data-badge-days>(function(){for(var s=".badge[data-d]",i=0;i<%d;i++)'
        's+=\':not([data-d="\'+new Date(Date.now()+324e5-i*864e5).toISOString().slice(0,10)+\'"])\';'
        'var e=document.createElement("style");e.textContent=s+"{display:none!important}";'
        'document.head.appendChild(e)})()</script>\n') % DAYS
LINE_RE = re.compile(r'<script data-badge-days>.*?</script>\r?\n?', re.S)
BADGE = re.compile(r'(?P<pre>\n[ \t]*)?<span class="badge (?P<k>new|upd)"(?: data-d="(?P<d>[^"]*)")?>'
                   r'(?P<in>(?:\s*<span data-l="\w+">[^<]*</span>)+\s*)</span>')
SEC = re.compile(r'<section[^>]*id="updates".*?</section>', re.S)
ITEM = re.compile(r'<li class="upd-it">.*?</li>', re.S)
DATE = re.compile(r'\d{4}-\d\d-\d\d')

def slug(href):
    p = re.sub(r'^https?://[^/]+', '', href or '').split('#')[0].split('?')[0]
    p = re.sub(r'index\.html$', '', p)
    return re.sub(r'/(en|ja|zh|ru|es)/$', '/', p)

def rows(h):
    out, m = {}, SEC.search(h)
    for li in ITEM.findall(m.group(0)) if m else []:
        t, a, b = re.search(r'<time[^>]*datetime="([^"]+)"', li), re.search(r'<a [^>]*href="([^"]+)"', li), BADGE.search(li)
        if t and a and b:
            k = (slug(a.group(1)), b.group('k'))
            out[k] = max(out.get(k, ''), t.group(1)[:10])
    return out

def fix(h, dates, live, dropped):
    sec = SEC.search(h)
    def one(m):
        d = m.group('d')
        if not (d and DATE.fullmatch(d)):
            if sec and sec.start() <= m.start() < sec.end():
                t = re.findall(r'<time[^>]*datetime="([^"]+)"', h[h.rfind('<li', 0, m.start()):m.start()])
                d = t[-1][:10] if t else None
            else:
                a = h.rfind('<a ', 0, m.start())
                x = re.match(r'<a [^>]*href="([^"]+)"', h[a:]) if a >= 0 else None
                d = dates.get((slug(x.group(1)), m.group('k'))) if x else None
        if d not in live:
            where = '업데이트 줄' if sec and sec.start() <= m.start() < sec.end() else '카드'
            dropped.append((where, m.group('k'), d or '날짜 모름'))
            return ''
        return f'{m.group("pre") or ""}<span class="badge {m.group("k")}" data-d="{d}">{m.group("in")}</span>'
    t = LINE_RE.sub('', BADGE.sub(one, h))
    if BADGE.search(t):
        t = t.replace('</head>', LINE + '</head>', 1)
    return t

def main():
    root, write = sys.argv[1], '--write' in sys.argv
    now = datetime.now(timezone(timedelta(hours=9)))
    live = {(now - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(DAYS)}
    dates = rows(open(os.path.join(root, 'index.html'), encoding='utf-8', newline='').read())
    changed = kept = 0; dropped = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        for f in fs:
            if not f.endswith('.html'): continue
            p = os.path.join(d, f)
            s = open(p, encoding='utf-8', newline='').read()
            if '"badge new"' not in s and '"badge upd"' not in s and 'data-badge-days' not in s: continue
            n0 = len(dropped)
            t = fix(s, dates, live, dropped)
            kept += len(BADGE.findall(t))
            if t != s:
                changed += 1
                print(f"  {os.path.relpath(p, root)}: 남는 배지 {len(BADGE.findall(t))} · 빼는 배지 {len(dropped) - n0}")
                if write: open(p, 'w', encoding='utf-8', newline='').write(t)
    print(f"보이는 날짜 {min(live)} ~ {max(live)} · {'고친' if write else '고칠'} 파일 {changed} · 남는 배지 {kept} · 빼는 배지 {len(dropped)}")
    for k in sorted(set(dropped)): print("   뺌:", *k, "×", dropped.count(k))
    return 0

if __name__ == '__main__':
    sys.exit(main())
