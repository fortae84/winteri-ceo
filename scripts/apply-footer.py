#!/usr/bin/env python3
"""콘텐츠 사이트 바닥글에서 소개 사이트로 가는 '소개' 링크를 뺀다 — 사장님 지시 2026-12-23.

  python3 -I scripts/apply-footer.py <사이트 폴더나 사본 경로>            # 바뀔 파일 수만 본다
  python3 -I scripts/apply-footer.py <사이트 폴더나 사본 경로> --write    # 쓴다 (그 사이트 담당이 한다)

빼는 것: 소개 사이트 첫 화면·/about/·/#friends(대표 캐릭터)·/#faq(자주 묻는 질문) — 6개 언어 주소 모두, <footer> 안의 <li> 만.
남기는 것: 문의·개인정보처리방침·이용약관(소개가 아니라 꼭 있어야 하는 안내)과 본문의 링크.
소개 사이트(winteri-intro)에는 쓰지 않는다. 여러 번 돌려도 결과가 같다.
"""
import os, re, sys

FOOT = re.compile(r'<footer\b.*?</footer>', re.S)
ITEM = re.compile(r'[ \t]*<li>\s*<a\b[^>]*href="https://www\.winteri\.co\.kr/(?:(?:en|ja|zh|ru|es)/)?(?:about/(?:(?:en|ja|zh|ru|es)/)?|#friends|#faq)?"[^>]*>(?:(?!</li>).)*</li>[ \t]*(?:\r?\n)?', re.S)
LEFT = re.compile(r'<a\b[^>]*href="https://www\.winteri\.co\.kr/(?:(?:en|ja|zh|ru|es)/)?(?:about/[^"]*|characters/[^"]*|#[^"]*)?"')
EMPTY = re.compile(r'<ul>\s*</ul>')

def main():
    root, write = sys.argv[1], '--write' in sys.argv
    if 'winteri-intro' in os.path.abspath(root):
        sys.exit('소개 사이트에는 쓰지 않는다')
    seen = changed = gone = 0; bad = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(d, f)
            s = open(p, encoding='utf-8', newline='').read()
            if '<footer' not in s:
                continue
            seen += 1; n = 0
            def cut(m):
                nonlocal n
                t, k = ITEM.subn('', m.group(0)); n += k
                return t
            t = FOOT.sub(cut, s)
            if any(LEFT.search(x) or EMPTY.search(x) for x in FOOT.findall(t)):
                bad.append(p)
            if t != s:
                changed += 1; gone += n
                if write:
                    open(p, 'w', encoding='utf-8', newline='').write(t)
    print(f'{root}: 바닥글 {seen}개, {"고침" if write else "바뀔 것"} {changed}개(링크 {gone}개), 손으로 볼 것 {len(bad)}개')
    for p in bad[:20]:
        print('  ✗', p)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
