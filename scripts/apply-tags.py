#!/usr/bin/env python3
"""계약서 contracts/측정-광고-태그.md 를 한 사이트의 모든 HTML 에 맞춘다.

  python3 -I scripts/apply-tags.py <사이트 폴더 경로>            # 바뀔 파일 수만 본다
  python3 -I scripts/apply-tags.py <사이트 폴더 경로> --write    # 쓴다 (그 사이트 담당이 한다)

하는 일 셋 — (1) 실제 주소가 아닌 곳에서 광고·분석 스크립트를 막는 한 줄을 charset 바로 뒤에 넣는다.
(2) Google 에서 이미 없어진 공통 GA4 ID(G-VJLSV3KN3W, 404)의 태그를 뺀다.
(3) quiz·life·tool·fortune 은 그 사이트 전용 GA4 속성 ID 로 보내는 gtag('config', …) 를 gtag('js', …) 바로 뒤에 하나 둔다. 여러 번 돌려도 결과가 같다.
"""
import os, re, sys

GUARD = ('<script data-local-guard>/(^|\\.)winteri\\.co\\.kr$/.test(location.hostname)||document.write('
         "'<meta http-equiv=\"Content-Security-Policy\" content=\"script-src \\'self\\' \\'unsafe-inline\\' \\'unsafe-eval\\' blob: data:\">')</script>")
DEAD = 'G-VJLSV3KN3W'
# 사이트 전용 GA4 속성(2026-12-22). intro 와 game 은 GTM 컨테이너가 이미 자기 속성으로 보내므로 넣지 않는다 — 넣으면 두 번 잡힌다.
OWN = {'winteri-quiz': 'G-DPFNDFEJZJ', 'winteri-life': 'G-X0V3ZLW9L6', 'winteri-tool': 'G-1Q79LKJ0YS', 'winteri-fortune': 'G-PZ1CK3B0JZ'}
JS = re.compile(r"gtag\('js', ?new Date\(\)\);")
CONFIG = re.compile(r"[ \t]*gtag\('config', ?'(G-[A-Z0-9]+)'\);")
CHARSET = re.compile(r'<meta charset="utf-8">', re.I)
CUTS = [
    re.compile(r'[ \t]*<script async src="https://www\.googletagmanager\.com/gtag/js\?id=' + DEAD + r'"></script>\r?\n?'),
    re.compile(r'(?:\r?\n[ \t]*)?gtag\(\s*[\'"]config[\'"]\s*,\s*[\'"]' + DEAD + r'[\'"]\s*\);'),
    re.compile(r'[ \t]*<!-- (?:공통 GA4 속성 \(winteri 전체 합산\)|Google tag \(gtag\.js\) - 공통 GA4 속성|End Google tag \(gtag\.js\)) -->\r?\n?'),
]

def fix(s, own=None):
    if 'data-local-guard' not in s:
        s, n = CHARSET.subn(lambda m: m.group(0) + '\n' + GUARD, s, count=1)
        if not n:
            return None
    for c in CUTS:
        s = c.sub('', s)
    if CONFIG.findall(s) != ([own] if own else []):
        s = CONFIG.sub('', s)
        if own:
            s, n = JS.subn(lambda m: m.group(0) + f"gtag('config','{own}');", s)
            if n != 1:
                return None
    return s

def main():
    root, write = sys.argv[1], '--write' in sys.argv
    own = OWN.get(os.path.basename(os.path.abspath(root)))
    seen = changed = 0; bad = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(d, f); seen += 1
            s = open(p, encoding='utf-8', newline='').read()
            t = fix(s, own)
            if t is None or DEAD in t or t.find('data-local-guard') > t.find('googlesyndication.com/pagead') > -1:
                bad.append(p); continue
            if t != s:
                changed += 1
                if write:
                    open(p, 'w', encoding='utf-8', newline='').write(t)
    print(f'{root}: HTML {seen}개, {"고침" if write else "바뀔 것"} {changed}개, 손으로 볼 것 {len(bad)}개')
    for p in bad[:20]:
        print('  ✗', p)
    sys.exit(1 if bad else 0)

main()
