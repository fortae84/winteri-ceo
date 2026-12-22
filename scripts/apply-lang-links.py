#!/usr/bin/env python3
"""계약서 contracts/언어-링크.md 를 한 사이트의 모든 index.html 에 맞춘다.

  python3 -I scripts/apply-lang-links.py <사이트 폴더 경로>            # 바뀔 파일 수만 본다
  python3 -I scripts/apply-lang-links.py <사이트 폴더 경로> --write    # 쓴다 (그 사이트 담당이 한다)

바닥글의 <div class="foot-bottom"> 바로 앞에 6개 언어판으로 가는 <a> 링크 한 줄을 둔다.
주소는 그 페이지의 <link rel="alternate" hreflang> 에서 경로만 꺼낸다. 여러 번 돌려도 결과가 같다.
"""
import os, re, sys
from urllib.parse import urlsplit

LANGS = [('ko', 'ko', '한국어'), ('en', 'en', 'English'), ('ja', 'ja', '日本語'), ('zh', 'zh-CN', '简体中文'), ('ru', 'ru', 'Русский'), ('es', 'es', 'Español')]
LABEL = {'ko': '언어', 'en': 'Language', 'ja': '言語', 'zh': '语言', 'ru': 'Язык', 'es': 'Idioma'}
OLD = re.compile(r'[ \t]*<nav class="foot-lang".*?</nav>\r?\n?', re.S)
AT = re.compile(r'[ \t]*<div class="foot-bottom">')

def fix(s):
    m = re.search(r'<html\b[^>]*\bdata-served="(\w+)"', s)
    alt = dict(re.findall(r'<link rel="alternate" hreflang="([\w-]+)" href="([^"]+)"', s))
    if not m or any(h not in alt for _, h, _ in LANGS):
        return None
    cur, out = m.group(1), []
    for l, h, name in LANGS:
        if l == cur:
            out.append(f'<span lang="{h}" aria-current="true">{name}</span>')
        else:
            out.append(f'<a href="{urlsplit(alt[h]).path}" hreflang="{h}" lang="{h}">{name}</a>')
    nav = f'      <nav class="foot-lang" aria-label="{LABEL[cur]}">' + ''.join(out) + '</nav>\n'
    s = OLD.sub('', s)
    if len(AT.findall(s)) != 1:
        return None
    return AT.sub(lambda k: nav + k.group(0), s)

def main():
    root, write = sys.argv[1], '--write' in sys.argv
    seen = changed = 0; bad = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        if 'index.html' not in fs:
            continue
        p = os.path.join(d, 'index.html'); seen += 1
        s = open(p, encoding='utf-8', newline='').read(); t = fix(s)
        if t is None:
            bad.append(p); continue
        if t != s:
            changed += 1
            if write:
                open(p, 'w', encoding='utf-8', newline='').write(t)
    print(f'{root}: HTML {seen}개, {"고침" if write else "바뀔 것"} {changed}개, 손으로 볼 것 {len(bad)}개')
    for p in bad[:20]:
        print('  ✗', p)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
