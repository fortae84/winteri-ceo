#!/usr/bin/env python3
"""사이트마다 따로 있는 search.json 사본을 각 콘텐츠의 원본에 맞춘다.

  python3 -I sync-search.py intro              # 차이만 본다(아무것도 쓰지 않음)
  python3 -I sync-search.py quiz life tool     # 여러 곳을 한 번에 본다
  python3 -I sync-search.py intro --write      # 실제로 쓴다(대상은 하나만)
  python3 -I sync-search.py quiz --brief       # 개수만
  --out FILE   사이트에 쓰지 않고 맞춘 결과를 FILE 에 저장한다(대상은 하나만)

원칙
- 콘텐츠의 원본은 그 콘텐츠를 가진 사이트의 **커밋된** search.json(git show HEAD:)이다. 작업 중인 파일은 읽지 않는다.
- 원본은 자기 항목을 상대 주소(/salary/)로 적고, 다른 사이트 사본은 절대 주소로 적는다. 나머지 필드는 그대로 옮긴다.
- 대상 사이트 자신의 항목은 바꾸지 않는다(대상이 그 항목의 원본이다). 예외는 아래 STALE_ICON 표뿐이다.
- 대상에서 읽는 것은 작업 트리의 파일이다(쓸 곳이므로). 커밋 안 된 변경이 있으면 --write 를 거부한다.
- 있던 항목의 순서는 그대로 둔다. 새 항목은 원본에서 바로 앞에 있는 항목 뒤에 넣는다.
- 여섯 언어 파일(index.html)이 원본 HEAD 에 없거나 data-served 가 그 언어가 아니면 오류로 보고 쓰지 않는다.
- 원본 사이트 주소인데 원본에 없는 항목은 지운다. 모르는 호스트의 항목은 두고 알린다.
- game 사본은 자기 게임만 담는 형식이라 대상이 되지 않는다(원본으로만 쓴다).
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

ROOT = Path('/home/fortae/winteri')
SOURCES = ['life', 'quiz', 'fortune', 'game', 'tool']
TARGETS = ['intro', 'quiz', 'life', 'tool', 'fortune']
LANGS = ['ko', 'en', 'ja', 'zh', 'ru', 'es']
FIELDS = ['k', 'c', 't', 'e', 'g', 's']
# 원본 search.json 이 자기 화면보다 늦은 것(2026-12-15 check-source.py 전수 대조로 확인, quiz e32c012 에서 화면만 바뀜).
# (사이트, 주소): (옛 그림, 새 그림). 원본이 아직 옛 그림이고 페이지의 t-emoji 가 새 그림일 때만 적용한다.
# 대상이 그 원본 사이트면 자기 항목도 이것만 고친다. quiz 사본을 고치고 나면 저절로 아무 일도 하지 않으니 지워도 된다.
STALE_ICON = {
    ('quiz', '/conflict-style/'): ('🧭', '⚖️'),
    ('quiz', '/leadership-style/'): ('🧭', '🚩'),
    ('quiz', '/leisure/'): ('🧭', '🏕️'),
    ('quiz', '/taste/'): ('🎨', '☕'),
    ('quiz', '/hobby-match/'): ('🎨', '🧶'),
    ('quiz', '/lucky-color/'): ('🎨', '🌈'),
}
NAME = {'k': '종류', 'c': '분류', 't': '이름', 'e': '그림', 'g': '묶음', 's': '검색어'}


def git(site, *args):
    r = subprocess.run(['git', '-C', str(ROOT / f'winteri-{site}'), *args], capture_output=True)
    if r.returncode:
        sys.exit(f'git 실패({site}): {r.stderr.decode()}')
    return r.stdout.decode()


def host(site):
    return f'https://{site}.winteri.co.kr'


class Source:
    """원본 사이트 하나: 자기 항목(상대 주소)과 HEAD 의 파일 목록."""
    def __init__(self, site):
        self.site = site
        self.rev = git(site, 'rev-parse', '--short', 'HEAD').strip()
        self.dirty = bool(git(site, 'status', '--porcelain', '--', 'search.json').strip())
        self.items = [x for x in json.loads(git(site, 'show', 'HEAD:search.json')) if x['u'].startswith('/')]
        self.fixed = []                        # STALE_ICON 으로 바로잡은 주소
        for x in self.items:
            old, new = STALE_ICON.get((site, x['u']), (None, None))
            if old and x['e'] == old:
                m = re.search(r'class="t-emoji"[^>]*>([^<]+)<', git(site, 'show', f'HEAD:{x["u"][1:]}index.html'))
                if m and m[1].strip() == new:
                    x['e'] = new; self.fixed.append(x['u'])
        self.files = set(git(site, 'ls-tree', '-r', '--name-only', '-z', 'HEAD').split('\0'))
        self.served = {}
        for line in git(site, 'grep', '-o', '-E', '-z', r'data-served="[a-z]+"', 'HEAD', '--', '*index.html').splitlines():
            m = re.match(r'HEAD:(.+?)\0.*?data-served="([a-z]+)"', line)
            if m:
                self.served.setdefault(m[1], m[2])

    def problems(self, x):
        out = []
        for f in ('u', 'k', 'c', 't', 'e', 's'):
            if not x.get(f):
                out.append(f'필드 {f} 비어 있음')
        if len(x.get('t', [])) != 6 or not all(str(t).strip() for t in x.get('t', [])):
            out.append('이름이 여섯 언어가 아님')
        if not re.fullmatch(r'/(?:[a-z0-9-]+/)+', x['u']):
            out.append('주소 모양이 다름(site.js 가 언어판으로 못 바꾼다)')
        for l in LANGS:
            p = x['u'].lstrip('/') + ('' if l == 'ko' else l + '/') + 'index.html'
            if p not in self.files:
                out.append(f'{l} 파일 없음')
            elif self.served.get(p, 'ko') != l:
                out.append(f'{l} 파일의 data-served 가 {self.served.get(p)}')
        return out


def plan(target, src):
    path = ROOT / f'winteri-{target}' / 'search.json'
    raw = path.read_text(encoding='utf-8')
    cur = json.loads(raw)
    errors, notes = [], []
    if len({x['u'] for x in cur}) != len(cur):
        errors.append('대상에 같은 주소가 두 번 있음')
    want = {}                                  # 절대 주소 -> 원본 항목(절대 주소로 바꾼 것)
    for s in SOURCES:
        if s == target:
            continue
        for x in src[s].items:
            y = dict(x); y['u'] = host(s) + x['u']
            if y['u'] in want:
                errors.append(f'원본 {s} 에 같은 주소가 두 번 있음: {y["u"]}')
            want[y['u']] = y
            errors += [f'{y["u"]}: {p}' for p in src[s].problems(x)]
    known = tuple(host(s) + '/' for s in SOURCES if s != target)
    changed, removed, out = [], [], []
    for x in cur:
        u = x['u']
        if u.startswith('/'):
            own = next((y for y in src[target].items if y['u'] == u), None) if u in src[target].fixed else None
            if own and x['e'] != own['e']:     # 자기 항목은 STALE_ICON 의 그림만
                y = dict(x); y['e'] = own['e']
                changed.append((x, y, ['e'])); x = y
            out.append(x)
        elif not u.startswith(known):
            notes.append(f'원본을 알 수 없는 주소(그대로 둠): {u}'); out.append(x)
        elif u not in want:
            removed.append(x)
        else:
            d = [f for f in FIELDS if x.get(f) != want[u].get(f)]
            if d:
                changed.append((x, want[u], d))
            out.append(want[u] if d else x)
    pos = {x['u'] for x in out}
    added = []
    for s in SOURCES:
        if s == target:
            continue
        seq = [host(s) + x['u'] for x in src[s].items]
        for i, u in enumerate(seq):
            if u in pos:
                continue
            at = None
            if i and seq[i - 1] in pos:        # 원본에서 바로 앞 항목 뒤(앞 항목은 이미 들어가 있다)
                at = next(n for n, x in enumerate(out) if x['u'] == seq[i - 1]) + 1
            else:                              # 첫 항목이면 뒤에 오는 것 가운데 처음 있는 것 앞
                nxt = next((v for v in seq[i + 1:] if v in pos), None)
                at = next((n for n, x in enumerate(out) if x['u'] == nxt), len(out))
            out.insert(at, want[u]); pos.add(u); added.append(want[u])
    text = json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ('\n' if raw.endswith('\n') else '')
    if json.dumps(cur, ensure_ascii=False, separators=(',', ':')) != raw.rstrip('\n'):
        notes.append('대상 파일의 띄어쓰기 형식이 표준(한 줄, 빈칸 없음)과 달라 쓰면 형식도 바뀜')
    return dict(path=path, cur=cur, out=out, text=text, added=added, changed=changed, removed=removed,
                errors=errors, notes=notes, same=text == raw)


def brief_s(a, b):
    """검색어 차이는 낱말 단위로 줄여 보여 준다."""
    A, B = a.split(), b.split()
    minus = [w for w in A if w not in B]; plus = [w for w in B if w not in A]
    return (' '.join('-' + w for w in minus[:12]) + ' | ' + ' '.join('+' + w for w in plus[:12])) if minus or plus else '(낱말 순서만 다름)'


def show(target, p, brief):
    print(f'== {target}: {len(p["cur"])}개 -> {len(p["out"])}개   추가 {len(p["added"])} · 변경 {len(p["changed"])} · 삭제 {len(p["removed"])}')
    if not brief:
        for x in p['added']:
            print(f'  + {x["u"]}  {x["e"]} {x["t"][0]} / {x["t"][1]}')
        for a, b, d in p['changed']:
            print(f'  ~ {b["u"]}')
            for f in d:
                if f == 't':
                    for l, o, n in zip(LANGS, a['t'], b['t']):
                        if o != n:
                            print(f'      이름({l}): {o} -> {n}')
                elif f == 's':
                    print(f'      검색어: {brief_s(a.get("s", ""), b.get("s", ""))}')
                else:
                    print(f'      {NAME[f]}: {a.get(f)} -> {b.get(f)}')
        for x in p['removed']:
            print(f'  - {x["u"]}  {x["t"][0]}')
    for n in p['notes']:
        print('  알림:', n)
    for e in p['errors']:
        print('  오류:', e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('targets', nargs='+', choices=TARGETS)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--out')
    ap.add_argument('--brief', action='store_true')
    a = ap.parse_args()
    if (a.write or a.out) and len(a.targets) != 1:
        sys.exit('--write·--out 은 대상 하나에만 쓴다')
    src = {s: Source(s) for s in SOURCES}
    print('원본:', ' · '.join(f'{s}@{v.rev} {len(v.items)}개' + ('(search.json 작업 중 - HEAD 로 읽음)' if v.dirty else '') + (f'(그림 {len(v.fixed)}개는 화면 값으로)' if v.fixed else '') for s, v in src.items()))
    bad = False
    for t in a.targets:
        p = plan(t, src)
        show(t, p, a.brief)
        bad |= bool(p['errors'])
        if a.out and not p['errors']:
            Path(a.out).write_text(p['text'], encoding='utf-8'); print('  저장:', a.out)
        if a.write:
            if p['errors']:
                sys.exit('오류가 있어 쓰지 않았다')
            if git(t, 'status', '--porcelain', '--', 'search.json').strip():
                sys.exit('대상 search.json 에 커밋 안 된 변경이 있어 쓰지 않았다')
            if p['same']:
                print('  이미 맞음 - 쓰지 않음')
            else:
                p['path'].write_text(p['text'], encoding='utf-8'); print('  씀:', p['path'])
        elif not a.out:
            print('  (차이만 봤다. 쓰려면 --write)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
