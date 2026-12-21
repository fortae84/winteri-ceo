#!/usr/bin/env python3
"""계약서 contracts/리다이렉트-금지.md 를 한 사이트의 모든 HTML 에 맞춘다.

  python3 -I scripts/apply-noredirect.py <사이트 폴더 경로>            # 바뀔 파일 수만 본다
  python3 -I scripts/apply-noredirect.py <사이트 폴더 경로> --write    # 쓴다 (그 사이트 담당이 한다)

<head> 의 언어 이동 스크립트 두 군데만 고친다. 여러 번 돌려도 결과가 같다.
(1) "쿠키·?lang 이 이 판과 다르면 그 언어판으로" 옮기는 스크립트 한 줄을 지운다.
(2) data-lang 을 정하는 스크립트에서 "저장된 언어가 다르면 ?lang= 을 붙여 다시 받는" 갈래만 뺀다.
i18n.js(언어 메뉴)·site.js(공유 링크)는 건드리지 않는다 — 사이트 담당이 직접 고친다.
"""
import os, re, sys

P1 = re.compile(r'[ \t]*<script>\(function\(\)\{try\{var L=/\^\(ko\|en\|ja\|zh\|ru\|es\)\$/,s="\w+",b="[^"]*",'
                r'q=new URLSearchParams\(location\.search\)\.get\("lang"\),[^<]*?'
                r'location\.replace\(b\+\(w==="ko"\?"":w\+"/"\)\+location\.search\+location\.hash\)\}catch\(e\)\{\}\}\)\(\)</script>\r?\n?')
P2 = 'else if(l!==v){k(l);var u=new URL(location.href);u.searchParams.set("lang",l);location.replace(u.href)}'

def fix(s):
    s, a = P1.subn('', s)
    b = s.count(P2)
    return s.replace(P2, ''), a, b

def main():
    root, write = sys.argv[1], '--write' in sys.argv
    seen = changed = n1 = n2 = 0; left = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(d, f); seen += 1
            s = open(p, encoding='utf-8', newline='').read()
            t, a, b = fix(s)
            n1 += a; n2 += b
            if t != s:
                changed += 1
                if write:
                    open(p, 'w', encoding='utf-8', newline='').write(t)
            if re.search(r'http-equiv="refresh"|location\.replace\(', t):
                left.append(os.path.relpath(p, root))
    print(f"HTML {seen}개 · {'고친' if write else '고칠'} 파일 {changed}개 (첫 스크립트 {n1}곳, 둘째 스크립트 갈래 {n2}곳)")
    if left:
        print(f"이 도구가 고치지 않는 이동 코드가 남은 파일 {len(left)}개 — 직접 본다:")
        for x in left[:20]:
            print("  ", x)
    return 0

if __name__ == '__main__':
    sys.exit(main())
