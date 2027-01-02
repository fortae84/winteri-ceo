#!/usr/bin/env python3
"""회차 검증 — 하위 에이전트가 한 일을 같은 기준으로 잰다.

하위 보고를 믿지 않고 직접 재기 위한 도구다. 오늘(2026-12-12) 실제로 틀렸던 것들을
그대로 검사 항목으로 만들었다.

사용:
  python3 -I scripts/verify-round.py game quiz          # 최근 12시간 커밋
  python3 -I scripts/verify-round.py game --since "3 hours ago"
  python3 -I scripts/verify-round.py game --rev 66d835a~1..66d835a
  python3 -I scripts/verify-round.py all --full         # 커밋과 무관하게 사이트 전체를 훑는다

종료 코드: 오류(✗)가 하나라도 있으면 1, 없으면 0. 경고(△)는 사람이 판단한다.
"""
import argparse, glob, hashlib, json, os, re, subprocess, sys, tempfile
import xml.dom.minidom as minidom

ROOT = "/home/fortae/winteri"
HERE = os.path.dirname(os.path.abspath(__file__))
SITES = ["intro", "quiz", "game", "life", "tool", "fortune"]
LANGS = ["en", "ja", "zh", "ru", "es"]
ALL_LANGS = ["ko"] + LANGS
UPD_LIMIT = 12
TS_CANDIDATES = [
    "/usr/share/code/resources/app/extensions/node_modules/typescript",
    "/usr/lib/node_modules/typescript", "/usr/local/lib/node_modules/typescript",
]
HANGUL = re.compile(r"[가-힣]")


# ── 출력 ────────────────────────────────────────────────────────────
class Report:
    def __init__(self):
        self.err = 0; self.warn = 0
    def e(self, msg): self.err += 1; print(f"  ✗ {msg}")
    def w(self, msg): self.warn += 1; print(f"  △ {msg}")
    def ok(self, msg): print(f"  ✓ {msg}")
    def i(self, msg): print(f"    {msg}")


# ── git ─────────────────────────────────────────────────────────────
def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        return None
    return r.stdout

def show(repo, rev, path):
    out = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True)
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None

def read(path):
    try:
        return open(path, encoding="utf-8").read()
    except (FileNotFoundError, IsADirectoryError):
        return None


# ── HTML 조각 ────────────────────────────────────────────────────────
def served(h):
    m = re.search(r'data-served="([a-z]{2})"', h or "")
    return m.group(1) if m else None

def main_part(h):
    m = re.search(r"<main\b.*?</main>", h, re.S)
    return m.group(0) if m else h

def visible_text(fragment):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S)
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()

def foreign_l(h, lang):
    return sum(1 for x in re.findall(r'data-l="([a-z]{2})"', main_part(h)) if x != lang)

def empty_spans(h):
    return len(re.findall(r'<span data-l="[a-z]{2}">\s*</span>', h))

def hangul_runs(h):
    return re.findall(r"[가-힣][가-힣\s·]{0,20}", visible_text(main_part(h)))

def inline_scripts(h):
    """(type, body) — src 없는 실행 스크립트만. ld+json 등은 뺀다."""
    out = []
    for attrs, body in re.findall(r"<script\b([^>]*)>(.*?)</script>", h, re.S):
        if "src=" in attrs:
            continue
        t = re.search(r'type="([^"]+)"', attrs)
        t = t.group(1) if t else "classic"
        if t in ("classic", "text/javascript", "module"):
            out.append((t, body))
    return out

def main_script_md5(h):
    bodies = [b for _, b in inline_scripts(h)]
    if not bodies:
        return None
    return hashlib.md5(max(bodies, key=len).encode()).hexdigest()

def hosts_loaded(h):
    """페이지가 실제로 불러오는 바깥 호스트 (링크 이동이 아니라 요청이 나가는 것)."""
    pats = [r'<script[^>]+src="https?://([^/"]+)', r'<link[^>]+href="https?://([^/"]+)[^>]*rel="(?:stylesheet|preload|modulepreload)"',
            r'<link[^>]+rel="(?:stylesheet|preload|modulepreload)"[^>]*href="https?://([^/"]+)',
            r'<(?:img|iframe|audio|video|source)[^>]+src="https?://([^/"]+)',
            r'(?:fetch|import|sendBeacon|EventSource|WebSocket)\s*\(\s*["\'`](?:https?|wss?)://([^/"\'`]+)',
            r'url\(\s*["\']?https?://([^/"\')]+)']
    out = set()
    for p in pats:
        for m in re.findall(p, h):
            out.add(m if isinstance(m, str) else next(x for x in m if x))
    return out

EXT_FONT = re.compile(r'(?:href|src)="https?://[^"]*(?:pretendard|fonts\.googleapis|fonts\.gstatic|use\.typekit|fonts\.bunny)[^"]*"'
                      r'|<link[^>]+rel="preconnect"[^>]+href="https://cdn\.jsdelivr\.net"'
                      r'|@import\s+url\(\s*["\']?https?://', re.I)

def ext_fonts(h):
    """외부에서 글꼴을 받아 오는 참조 — 플릿 규칙상 금지(2026-12-12 사장님 지시)."""
    return EXT_FONT.findall(h or "")

FONT_LINE = re.compile(r'^[+-]\s*<link rel="(?:preconnect|stylesheet)" href="(?:https://cdn\.jsdelivr\.net[^"]*|/fonts/[^"]*)"[^>]*>\s*$')

def content_day(repo, base, head, rel):
    """이번 범위(base..head)에서 그 파일의 내용이 마지막으로 바뀐 날. 글꼴 줄만 바꾼 커밋(내부 구성 변경)은 건너뛴다."""
    out = git(repo, "log", "-p", "-U0", "--format=@@C %cs", f"{base}..{head}", "--", rel) or ""
    for chunk in out.split("@@C ")[1:]:
        day, _, body = chunk.partition("\n")
        real = [l for l in body.splitlines()
                if l[:1] in "+-" and not l.startswith(("+++", "---")) and l.strip("+- \t") and not FONT_LINE.match(l)]
        if real:
            return day.strip()
    return ""

def hosts_linked(h):
    return set(re.findall(r'<a\b[^>]+href="https?://([^/"]+)', h))

def cross_lang_links(h, lang):
    """번역본에서 같은 사이트의 다른 언어판(주로 한국어)으로 가는 <a href>. 언어 고르기 링크는 뺀다."""
    out = []
    t = re.sub(r"<script\b.*?</script>|<!--.*?-->", "", h, flags=re.S)
    m = re.search(r'<link rel="canonical" href="(https://[^/"]+)', h)
    for tag in re.findall(r"<a\b[^>]*>", t):
        if "hreflang" in tag or "data-set-lang" in tag:
            continue
        x = re.search(r'\shref="([^"#?]*)', tag)
        u = x.group(1) if x else ""
        if m and u.startswith(m.group(1) + "/"):
            u = u[len(m.group(1)):]
        if not u.startswith("/") or u.startswith("//") or not u.endswith("/"):
            continue
        last = u.strip("/").split("/")[-1]
        if (last if last in ("en", "ja", "zh", "ru", "es") else "ko") != lang:
            out.append(u)
    return out

def updates_items(h):
    m = re.search(r'id="updates".*?</section>', h, re.S)
    if not m:
        return None
    return re.findall(r"<li\b.*?</li>", m.group(0), re.S)


# ── 전역 이름 ────────────────────────────────────────────────────────
WINDOW = {l.strip() for l in open(os.path.join(HERE, "window-names.txt"), encoding="utf-8")
          if l.strip() and not l.startswith("#")}
TS = next((p for p in TS_CANDIDATES if os.path.isdir(p)), None)

_GN = {}
def global_names(js):
    key = hashlib.md5(js.encode()).hexdigest()
    if key not in _GN:
        _GN[key] = _global_names(js)
    return _GN[key]

def _global_names(js):
    if TS:
        r = subprocess.run(["node", os.path.join(HERE, "globals.js"), TS], input=js,
                           capture_output=True, text=True)
        if r.returncode == 0:
            return set(r.stdout.split())
    # 파서가 없으면 들여쓰기 없는 선언만 본다 (덜 정확하다)
    names = set(re.findall(r"^(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)", js, re.M))
    names |= set(re.findall(r"^var\s+([A-Za-z_$][\w$]*)", js, re.M))
    return names

def collisions(h):
    hit = set()
    for t, body in inline_scripts(h):
        if t == "module":
            continue
        for n in global_names(body):
            if n in WINDOW or re.fullmatch(r"on[a-z]+", n):
                hit.add(n)
    return hit

_NC = {}
def node_check(h):
    bad = []
    for t, body in inline_scripts(h):
        if not body.strip():
            continue
        key = hashlib.md5((t + body).encode()).hexdigest()
        if key in _NC:
            if _NC[key]:
                bad.append(_NC[key])
            continue
        suf = ".mjs" if t == "module" else ".js"
        with tempfile.NamedTemporaryFile("w", suffix=suf, delete=False, encoding="utf-8") as f:
            f.write(body); p = f.name
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        os.unlink(p)
        _NC[key] = None
        if r.returncode != 0:
            _NC[key] = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "syntax"
            bad.append(_NC[key])
    return bad


# ── 경로 ────────────────────────────────────────────────────────────
def group_of(rel):
    """'nonogram/ja/index.html' → 'nonogram', 'index.html' / 'ja/index.html' → '' (홈)."""
    parts = rel.split("/")[:-1]
    if parts and parts[-1] in LANGS:
        parts = parts[:-1]
    return "/".join(parts)

def group_files(repo, g):
    base = os.path.join(repo, g) if g else repo
    return {L: os.path.join(base, "index.html") if L == "ko" else os.path.join(base, L, "index.html")
            for L in ALL_LANGS}


# ── 계약서 검사 (2026-12-27) ─────────────────────────────────────────
# 로고 · 즐겨찾기 · 홈 목록 · 홈 첫 화면 · 운세 결과. 기계로 옳고 그름이 갈리는 것만 본다.
# 모양·말투·화면 높이처럼 눈으로 봐야 하는 것은 각 계약서의 '다 됐는지 재는 법' 그대로 사람이 본다.
FAV_CASES = [("/color-match/", "/color-match/"), ("/color-match", "/color-match/"), ("/color-match/ja/", "/color-match/"),
             ("/calc/salary/ru/index.html", "/calc/salary/"), ("/maze/index.html", "/maze/"), ("//maze//", "/maze/"), ("/", "/"), ("/en/", "/")]
SCI = {"ko": "과학적", "en": "scientific", "ja": "科学的", "zh": "科学", "ru": "научн", "es": "científic"}
POPULAR = re.compile("인기|많이 찾|자주 찾|popular|most (?:used|played)|人気|热门|熱門|популярн", re.I)

def nocom(h):
    return re.sub(r"<!--.*?-->", "", h or "", flags=re.S)

def tag_block(h, name, at):
    """at 자리에서 시작하는 <name …> 의 닫는 태그까지."""
    d = 0
    for m in re.finditer(rf"<(/?){name}\b[^>]*>", h[at:]):
        d += -1 if m.group(1) else 1
        if d == 0:
            return h[at:at + m.end()]
    return h[at:]

def fav_norm(js):
    """site.js 의 즐겨찾기 norm() 을 떼어 실제로 돌려 본다. 틀린 것들을 돌려준다."""
    m = re.search(r"const norm = \(p\) =>.*?;[ \t]*(?://[^\n]*)?\n", js, re.S)
    if not m:
        return ["norm() 을 찾지 못함"]
    code = m.group(0) + f"\nconsole.log(JSON.stringify({[a for a, _ in FAV_CASES]!r}.map(norm)))"
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True)
    if r.returncode != 0:
        return ["norm() 을 돌리지 못함"]
    return [f"{a} → {got} (기대 {want})" for (a, want), got in zip(FAV_CASES, json.loads(r.stdout)) if got != want]

UNFINISHED = re.compile(r"베타|개발 중|준비 중|미완성|공사 중|테스트 중|\bbeta\b|under construction|unfinished|coming soon|ベータ|開発中|準備中|未完成|开发中|测试版|建设中|\bбета\b|в разработке|en desarrollo|en construcción", re.I)

def check_contracts(site, repo, R):
    def verdict(bad, name, good):
        if bad:
            R.e(f"{name} — 어긋난 것 {len(bad)}개")
            for x in bad[:5]:
                R.i(x)
            if len(bad) > 5:
                R.i(f"… 외 {len(bad) - 5}개")
        else:
            R.ok(good)
    pages = {os.path.relpath(p, repo): read(p) or "" for p in glob.glob(f"{repo}/**/index.html", recursive=True)}
    homes = {L: nocom(pages.get("index.html" if L == "ko" else f"{L}/index.html")) for L in ALL_LANGS}
    logo_dir = os.path.join(HERE, "..", "contracts", "logo")

    # 홈-목록.md 1-0절 — 검색 영역에는 검색칸·결과 개수·없을 때 안내만. 단축 단추·링크 금지(사장님 지시 2026-12-30)
    bad = []
    for L, h in homes.items():
        for at in [x.start() for x in re.finditer(r'<(?:div|section|form)\b[^>]*class="(?:[^"]* )?(?:finder|h-search)[ "]', h)]:
            box = tag_block(h, re.match(r"<(\w+)", h[at:]).group(1), at)
            for t in re.findall(r"<(?:a|button)\b[^>]*>", box):
                if re.search(r'id="find-all"|class="ws-x"', t) and re.search(r"\shidden\b", t):
                    continue
                bad.append(f"{L} 홈 검색 영역에 단축 단추: {t[:80]}")
    verdict(bad, "검색 영역(contracts/홈-목록.md 1-0절)", "홈 검색 영역에 단축 단추 없음")

    # 홈-목록.md 5절 — 콘텐츠 목록(홈·/topics/)은 늘 펼쳐 둔다. '최근 업데이트' 3줄과 자주 묻는 질문은 콘텐츠 목록이 아니다(사장님 지시 2026-12-31)
    bad, seen = [], 0
    for rel, h in sorted(pages.items()):
        parts = rel.split("/")
        if not (rel == "index.html" or rel in [f"{L}/index.html" for L in ("en", "ja", "zh", "ru", "es")] or parts[0] == "topics"):
            continue
        seen += 1
        raw, m = h, re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", "", h, flags=re.S)
        why = [t for t in re.findall(r"<(?:button|a|summary)\b[^>]*>", m)
               if re.search(r'class="[^"]*\b(?:more-btn|b-tog|b-btn|all-btn|kd-all|g-all)\b', t) and "upd-more" not in t]
        why += [t for t in re.findall(r"<h3\b[^>]*>\s*<button\b[^>]*aria-expanded[^>]*>", m)]
        why += [d[:60] for d in re.findall(r"<details\b.*?</details>", m, re.S) if re.search(r'<a\b[^>]*class="(?:[^"]* )?tool[ "]', d)]
        why += re.findall(r'classList\.add\(\s*"(?:hub-fold|fold)"', raw) + re.findall(r'"모두 (?:접기|펼치기)"|＋ \$\{\w+\}개 더 보기', raw)
        if why:
            bad.append(f"{rel} 에 목록 접기 {len(why)}곳: {why[0][:80]}")
    verdict(bad, "목록 접기(contracts/홈-목록.md 5절)", f"콘텐츠 목록 {seen}쪽에 접기 없음")

    # 홈-목록.md 1-0-1절 — 소개 홈에 '무엇을 찾고 있나요?' 같은 콘텐츠 안내 목록을 두지 않는다(사장님 지시 2026-12-30)
    if site == "intro":
        bad = []
        ask = re.compile(r"무엇을 찾|찾고 있나요|찾으시나요|what are you looking for|何をお探し|你在找什么|что вы ищете|qué estás buscando|qué buscas", re.I)
        for L, h in homes.items():
            for sec in re.findall(r"<section\b.*?</section>", main_part(h), re.S):
                name = (re.search(r'<section\b[^>]*\sid="([^"]*)"', sec) or [0, "첫 화면"])[1]
                n = len(re.findall(r'href="https://(?:life|quiz|game|tool|fortune)\.winteri\.co\.kr/', re.sub(r'<ul class="zones".*?</ul>', "", sec, flags=re.S)))
                if name == "find" or "dir-row" in sec or n >= 5:
                    bad.append(f"{L} 홈 '{name}' 영역이 콘텐츠 안내 목록이다(다른 사이트 링크 {n}개)")
                elif any(ask.search(visible_text(t)) for t in re.findall(r"<h[1-6]\b.*?</h[1-6]>", sec, re.S)):
                    bad.append(f"{L} 홈 '{name}' 영역 제목이 '무엇을 찾고 있나요' 계열이다")
        verdict(bad, "소개 홈 안내 목록(contracts/홈-목록.md 1-0-1절)", "소개 홈에 콘텐츠 안내 목록 영역 없음")

    # 로고.md — 원본 그림 그대로, 머리글 로고는 그 언어 홈으로, 머리글에 다른 링크 없음
    bad = []
    src = {s: read(os.path.join(logo_dir, f"{s}.svg")) for s in SITES if s != "intro"}
    if site == "intro":
        bad += [f"img/site-{s}.svg 가 contracts/logo/{s}.svg 와 다르다" for s, x in src.items() if read(f"{repo}/img/site-{s}.svg") != x]
    elif read(f"{repo}/favicon.svg") != src[site]:
        bad.append(f"favicon.svg 가 contracts/logo/{site}.svg 와 다르다")
    for rel, h in pages.items():
        m = re.search(r"<header\b.*?</header>", h, re.S)
        if not m:
            bad.append(f"{rel}: 머리글 없음"); continue
        L = served(h) or "ko"
        a = re.findall(r"<a\b[^>]*>", nocom(m.group(0)))
        brand = [x for x in a if re.search(r'class="(?:[^"]* )?(?:brand|logo)[ "]', x)]
        home = "/" if L == "ko" else f"/{L}/"
        if len(brand) != 1 or f'href="{home}"' not in brand[0]:
            bad.append(f"{rel}: 머리글 로고가 {home} 로 가지 않는다")
        elif site != "intro" and "brand-sub" not in m.group(0):
            bad.append(f"{rel}: 로고 옆 사이트 이름(.brand-sub)이 없다")
        nav = re.search(r"<nav\b.*?</nav>", m.group(0), re.S)
        if site != "intro" and nav and "<a " in nav.group(0):   # 소개 사이트 머리글에는 소개·문의 메뉴가 있다
            bad.append(f"{rel}: 머리글 nav 에 링크가 있다")
    verdict(bad, "로고(contracts/로고.md)", "로고 그림이 원본 그대로이고 머리글 로고는 그 언어 홈으로")

    # 소개 홈 검색의 일상말 표(js/search-words.js, 2027-01-02) — 지운 콘텐츠를 가리키거나 다른 회사 게임 이름을 적지 않는다
    if site == "intro":
        words = read(f"{repo}/js/search-words.js")
        if words:
            where = {"c": "winteri-life/calc", "g": "winteri-life/guides", "q": "winteri-quiz", "f": "winteri-fortune", "m": "winteri-game", "t": "winteri-tool"}
            rows = [ln for ln in words.split("`")[1].splitlines() if ln.strip()] if words.count("`") >= 2 else []
            bad = [] if rows else ["js/search-words.js: 표를 읽지 못했다"]
            for key in sorted({k for ln in rows for k in ln.split("|")[0].lstrip("~").split()}):
                kind, _, name = key.partition(":")
                if kind not in where or not os.path.isfile(os.path.join(os.path.dirname(repo.rstrip("/")), where[kind], name, "index.html")):
                    bad.append(f"js/search-words.js: '{key}' 콘텐츠가 없다")
            bad += [f"js/search-words.js: 칸이 7개가 아니다 — {ln[:50]}" for ln in rows if len(ln.split("|")) != 7]
            bad += [f"js/search-words.js: 다른 게임 이름 '{m}'" for m in sorted(set(re.findall(r"애니팡|[가-힣]팡(?=[,|\s])|캔디\s?크러[쉬시]|candy crush", words, re.I)))]
            verdict(bad, "홈 검색의 일상말 표", f"검색 일상말 표 {len(rows)}줄이 모두 있는 콘텐츠를 가리킴")

    # 즐겨찾기.md — 경로 정규화·저장 형식, 모든 콘텐츠가 6개 언어 홈의 카드로 있어야 담은 것이 보인다
    if site == "intro":
        return
    js = read(f"{repo}/site.js") or ""
    bad = [f"site.js: {x}" for x in fav_norm(js)]
    for need, why in (('"winteri-fav"', "저장 이름 winteri-fav 가 없다"), ("slice(0, 60)", "최대 60개 제한이 없다"),
                      ("Array.isArray(raw)", "저장값이 배열이 아닐 때의 방어가 없다")):
        if need not in js:
            bad.append(f"site.js: {why}")
    is_content = (lambda g: re.fullmatch(r"(?:calc|guides)/[\w-]+", g)) if site == "life" else (lambda g: re.fullmatch(r"[\w-]+", g))
    # game 의 /village/ 는 게임이 아니라 별이 모이는 곳이다(contracts/오래-하는-재미.md 다-1) — 카드 대신 홈의 들어가는 줄을 본다
    contents = {f"/{g}/" for g in map(group_of, pages) if g and is_content(g) and not (site == "game" and g == "village")}
    if site == "game" and any(group_of(p) == "village" for p in pages):
        for L, h in homes.items():
            if f'href="/village/{"" if L == "ko" else L + "/"}"' not in main_part(h or ""):
                bad.append(f"{L} 홈에 눈마을로 가는 줄이 없다")
    cards = {}
    for L, h in homes.items():
        if not h:
            bad.append(f"{L} 홈이 없다"); continue
        if 'id="fav"' not in h or "fav-hub" not in h:
            bad.append(f"{L} 홈에 즐겨찾기 칸(#fav.fav-hub)이 없다")
        cards[L] = [re.sub(r"/(en|ja|zh|ru|es)/$", "/", m.group(1)) for t in re.findall(r"<a\b[^>]*>", main_part(h))
                    if re.search(r'class="[^"]*\btool\b', t) and "data-clone" not in t for m in [re.search(r'href="(/[^"#?]*)"', t)] if m]
        lost = sorted(contents - set(cards[L]))
        if lost:
            bad.append(f"{L} 홈에 카드가 없는 콘텐츠 {len(lost)}개(담아도 보이지 않는다): {', '.join(lost[:4])}")
    verdict(bad, "즐겨찾기(contracts/즐겨찾기.md)", f"즐겨찾기 경로·저장 형식이 맞고, 콘텐츠 {len(contents)}개가 6개 언어 홈에 카드로 있음")

    # 홈-목록.md — 카드는 마크업에 한 번씩, 언어마다 같은 카드·같은 차례, 칩은 있는 묶음으로
    if site in ("game", "quiz", "life"):
        bad = []
        # 큰 그림을 넘겨 보는 대표 칸(#highlights)의 명단 — game 은 정식 게임, quiz 는 대표 심리테스트, life 는 대표 가이드(guides/<이름>)
        roster = {"game": ".tools/official.txt", "quiz": ".tools/featured.txt", "life": ".tools/featured.txt"}[site]
        for L, h in homes.items():
            m = main_part(h)
            dup = sorted({x for x in cards.get(L, []) if cards[L].count(x) > 1})
            if dup:
                bad.append(f"{L} 홈에 같은 카드가 두 번: {', '.join(dup[:3])}")
            if cards.get(L) != cards.get("ko"):
                bad.append(f"{L} 홈의 카드나 차례가 한국어 홈과 다르다")
            nav = re.search(r'<nav class="hub-tabs".*?</nav>', m, re.S)
            chips = re.findall(r'<a\b[^>]*href="#([^"]+)"[^>]*>', nav.group(0)) if nav else []
            ids = set(re.findall(r'\bid="([^"]+)"', m))
            if not chips:
                bad.append(f"{L} 홈에 골라 보기 칩이 없다")
            elif [c for c in chips if c not in ids]:
                bad.append(f"{L} 홈의 칩이 없는 묶음을 가리킨다: {[c for c in chips if c not in ids][:3]}")
            elif 'aria-current="true"' not in re.search(r"<a\b[^>]*>", nav.group(0)).group(0):
                bad.append(f"{L} 홈의 첫 칩(전체)이 골라진 상태가 아니다")
            at = m.find('id="highlights"')
            sec = tag_block(m, "section", m.rfind("<section", 0, at)) if at >= 0 else ""
            n = len(re.findall(r"<a\b[^>]*href=", sec))
            if site == "game" and L == "ko" and not re.search(r"\.icon img\b[^{}]*\{[^}]*object-fit", read(f"{repo}/home.css") or ""):
                bad.append("home.css 에 카드 그림을 칸에 맞추는 '.icon img' 규칙이 없다(그림이 귀퉁이만 보인다)")
            # 명단의 콘텐츠만, 모두, 한 번씩, 그 언어 주소로
            want = [x for x in (y.split("#")[0].strip() for y in (read(f"{repo}/{roster}") or "").splitlines()) if x]
            if L == "ko" and len(want) < 5:
                bad.append(f"{roster}(대표 명단)이 없거나 다섯 개가 안 된다: {len(want)}개")
            got = re.findall(r'<a\b[^>]*class="hl"[^>]*href="([^"]*)"', sec)
            exp = [f"/{g}/" + ("" if L == "ko" else f"{L}/") for g in want]
            if sorted(got) != sorted(exp):
                bad.append(f"{L} 홈 대표 칸이 명단과 다르다: 빠짐 {sorted(set(exp) - set(got))[:3]} · 더 있음 {sorted(set(got) - set(exp))[:3]}")
            if n != len(got):
                bad.append(f"{L} 홈 대표 칸에 콘텐츠가 아닌 링크가 있다")
            if site == "life" and [x for x in got if not x.startswith("/guides/")]:   # 사장님 지시 2026-12-31 "가이드만"
                bad.append(f"{L} 홈 대표 칸에 가이드가 아닌 것이 있다")
            if site == "life":   # 분야마다 가이드가 계산기보다 먼저
                late = [i for i, g in re.findall(r'<div class="group(?: [^"]*)?" id="(g-[\w-]+)">(.*?)(?=<div class="group[ "]|<section\b|$)', m, re.S)
                        if "tool guide" in g and "tool calc" in g and g.find("tool guide") > g.find("tool calc")]
                if late:
                    bad.append(f"{L} 홈에서 가이드가 계산기 아래에 있는 묶음 {len(late)}개: {', '.join(late[:3])}")
            w = POPULAR.search(visible_text(sec))
            if w:
                bad.append(f"{L} 홈 대표 칸에 근거 없는 말 '{w.group(0)}'")
        verdict(bad, "홈 목록(contracts/홈-목록.md)", "홈 카드는 언어마다 같은 차례로 한 번씩, 칩은 모두 있는 묶음으로, " + ({"game": "대표 칸은 정식 게임만", "quiz": "대표 칸은 명단대로", "life": "대표 칸은 가이드만, 분야마다 가이드 먼저"}[site]))

    # 홈-첫화면.md — 미리보기 칸이 마크업에 있고, 그림은 사이트 안의 것으로 가볍게
    bad = []
    for L, h in homes.items():
        m = main_part(h)
        at = min([x for x in (m.find('aria-labelledby="start-h"'), m.find('id="pv"'), m.find('id="highlights"'), m.find('class="wrap picks"')) if x >= 0], default=-1)
        if at < 0:
            bad.append(f"{L} 홈에 대표 미리보기 칸이 없다"); continue
        t0 = m.rfind("<", 0, at)
        sec = tag_block(m, re.match(r"<(\w+)", m[t0:]).group(1), t0)
        arts = [a for a in re.findall(r"<a\b.*?</a>", sec, re.S) if re.search(r'<img|<svg|aria-hidden="true"', a)]
        if len(arts) < 3:
            bad.append(f"{L} 홈의 미리보기 그림 카드가 {len(arts)}장이다(3장 이상)")
        size = 0
        for tag in re.findall(r"<img\b[^>]*>", sec):
            u = (re.search(r'\ssrc="([^"]*)"', tag) or [0, ""])[1]
            f = os.path.join(repo, u.split("?")[0].lstrip("/"))
            if not u.startswith("/") or u.startswith("//") or not os.path.isfile(f):
                bad.append(f"{L} 홈 미리보기 그림이 사이트 안에 없다: {u[:60]}"); continue
            if not (site in ("game", "fortune", "quiz", "tool", "life") and 'loading="lazy"' in tag):   # 넘겨 보는 대표 칸은 처음 받는 그림만 센다
                size += os.path.getsize(f)
            if not (re.search(r'\swidth="\d', tag) and re.search(r'\sheight="\d', tag)):
                bad.append(f"{L} 홈 미리보기 그림에 width·height 가 없다: {u}")
        if size > 150 * 1024:
            bad.append(f"{L} 홈 미리보기 그림이 {size // 1024}KB 다(150KB 이하)")
        for tag in re.findall(r"<img\b[^>]*>", m):
            if re.search(r'\ssrc="(?:https?:)?//', tag):
                bad.append(f"{L} 홈에 바깥 그림: {tag[:80]}")
    verdict(bad, "홈 첫 화면(contracts/홈-첫화면.md)", "홈 미리보기 그림 3장 이상, 사이트 안 그림만, 150KB 이하")

    # 정식-실험실.md — 명단(.tools/official.txt)과 홈 카드·두 칸 개수·게임 쪽 표시가 같고, 덜 만든 것처럼 읽히는 말이 없다
    if site == "game":
        bad = []
        raw = read(f"{repo}/.tools/official.txt")
        if raw is None:
            bad.append(".tools/official.txt(정식 게임 명단)가 없다")
        full = {x.split("#")[0].strip() for x in (raw or "").splitlines()} - {""}
        games = {g.strip("/") for g in contents}
        bad += [f"명단에 없는 게임 폴더: {x}" for x in sorted(full - games)]
        for L, h in homes.items():
            m = main_part(h)
            got = {g: st for st, g in re.findall(r'<a class="tool game" data-stage="(\w+)"[^>]*? href="/([\w-]+)/', m)}
            off = sorted(g for g in games if got.get(g) != ("full" if g in full else "lab"))
            if off:
                bad.append(f"{L} 홈 카드의 칸이 명단과 다르다 {len(off)}개: {', '.join(off[:4])}")
            n = dict(re.findall(r'data-n="(full|lab)">(\d+)<', m))
            if n != {"full": str(len(full)), "lab": str(len(games) - len(full))}:
                bad.append(f"{L} 홈의 두 칸 개수가 {n} 이다(정식 {len(full)} · 실험실 {len(games) - len(full)})")
        for rel, h in pages.items():
            g = group_of(rel)
            if g not in games:
                continue
            L, at = served(h) or "ko", "official" if g in full else "lab"
            tag = re.findall(r'<a class="g-stage-tag" href="([^"]*)"', nocom(h))
            if tag != [("/" if L == "ko" else f"/{L}/") + "#" + at]:
                bad.append(f"{rel}: 칸 표시가 명단과 다르다 {tag}")
            for x in re.findall(r'<(?:p|a) class="g-stage-[^"]*".*?</(?:p|a)>', h, re.S):
                w = UNFINISHED.search(visible_text(x))
                if w:
                    bad.append(f"{rel}: 덜 만든 것처럼 읽히는 말 '{w.group(0)}'")
        verdict(bad, "정식 게임·실험실(contracts/정식-실험실.md)", f"정식 게임 {len(full)} · 실험실 {len(games) - len(full)} — 명단과 홈·게임 쪽 표시가 같음")

    # 운세-결과.md — 공통 부품을 쓰고, 계산은 접고, 고지가 있다
    if site == "fortune":
        bad = []
        for rel, h in pages.items():
            if not group_of(rel):
                continue
            L, m = served(h) or "ko", main_part(nocom(h))
            own = "".join(read(repo + u.split("?")[0]) or "" for u in re.findall(r'<script[^>]+src="(/[\w-]+/[^"]+\.js[^"]*)"', h))
            if not re.search(r'<script[^>]+src="/rz\.js', h) or "WinteriRz" not in h + own:
                bad.append(f"{rel}: 결과 공통 부품(/rz.js · WinteriRz)을 쓰지 않는다")
            if "data-rz-pop" not in h:
                bad.append(f"{rel}: 결과를 팝업으로 읽는 표시(data-rz-pop)가 없다")
            if "<details" not in h:
                bad.append(f"{rel}: 접는 칸(<details>)이 하나도 없다")
            if SCI.get(L, "") not in visible_text(m).lower():
                bad.append(f"{rel}: 과학적 근거가 없다는 고지가 본문에 없다")
        note = (read(f"{repo}/rz.js") or "").lower()
        bad += [f"rz.js 의 결과 고지에 {L} 문장이 없다" for L, w in SCI.items() if w not in note]
        verdict(bad, "운세 결과(contracts/운세-결과.md)", "운세 콘텐츠 모두 공통 결과 부품·팝업·접는 칸·근거 없음 고지가 있음")

        # 운세-3d.md — 모든 콘텐츠가 나눔표에 한 줄씩, 3D 로 정한 것은 3D 파일과 평면 대체 화면이 있고 평면으로 정한 것에는 입체가 없다(사장님 지시 2026-12-31)
        bad, plan = [], {}
        for row in re.findall(r"^\|(.+)\|$", read(os.path.join(HERE, "..", "contracts", "운세-3d.md")) or "", re.M):
            c = [x.strip() for x in row.split("|")]
            if len(c) == 3 and c[1].strip("*") in ("3D", "평면"):
                plan.update({k: c[1].strip("*") for k in re.findall(r"`([a-z0-9-]+)`", c[0])})
        have = {p.split("/")[0] for p in pages if p.count("/") == 1 and f'href="/{p.split("/")[0]}/"' in homes["ko"] and p.split("/")[0] not in ALL_LANGS}
        bad += [f"{k} 이 나눔표에 없다 — 3D 로 할지 평면으로 할지 정할 것" for k in sorted(have - set(plan))]
        bad += [f"나눔표의 {k} 이 사이트에 없다" for k in sorted(set(plan) - have)]
        for k in sorted(have & set(plan)):
            js = {os.path.basename(f): read(f) or "" for f in glob.glob(f"{repo}/{k}/*.js")}
            code = "".join(js.values()) + pages[f"{k}/index.html"]
            solid = [n for n in js if n.endswith("-3d.js")]
            if plan[k] == "3D":
                if not solid:
                    bad.append(f"{k} 은 3D 로 정했는데 {k}/*-3d.js 가 없다")
                elif not any(n in code for n in solid):
                    bad.append(f"{k} 이 3D 파일을 부르지 않는다")
                elif "is-flat" not in code:
                    bad.append(f"{k} 에 평면 대체 화면(is-flat)이 없다")
            elif solid or re.search(r"""getContext\(\s*['"]webgl|preserve-3d""", code):
                bad.append(f"{k} 은 평면으로 정했는데 입체 코드가 있다")
        verdict(bad, "운세 3D 나눔(contracts/운세-3d.md)", f"운세 콘텐츠 {len(have)}개가 나눔표와 맞음(3D {sum(v == '3D' for v in plan.values())}개)")


# ── 사이트 하나 ─────────────────────────────────────────────────────
def check_site(site, args, R):
    repo = f"{ROOT}/winteri-{site}"
    print(f"\n━━ {site} ({repo})")

    # 작업 트리 · 산출물
    st = git(repo, "status", "--porcelain")
    if st is None:
        R.e("git 저장소가 아니다"); return
    if st.strip():
        R.e(f"작업 트리가 깨끗하지 않다 — {len(st.splitlines())}줄: " + ", ".join(l[3:] for l in st.splitlines()[:5]))
    else:
        R.ok("작업 트리 깨끗")
    for junk in ("graphify-out", "__pycache__", ".pytest_cache"):
        if os.path.exists(os.path.join(repo, junk)):
            R.e(f"사이트 폴더에 `{junk}/` 가 있다 — 그대로 웹에 공개된다")
    if git(repo, "remote") and git(repo, "remote").strip():
        R.w("리모트가 있다 — 원격 추가는 사람 승인 항목이다")

    # 바닥글 언어 링크(contracts/언어-링크.md, 2026-12-22) — 번역 페이지가 링크로 닿게
    if site != "land":
        nolang = [os.path.relpath(p, repo) for p in glob.glob(f"{repo}/**/index.html", recursive=True)
                  if len(re.findall(r'<a [^>]*hreflang=', (re.search(r'<nav class="foot-lang".*?</nav>', read(p) or "", re.S) or [""])[0])) != 5]
        if nolang:
            R.e(f"바닥글 언어 링크(foot-lang 5개)가 없는 파일 {len(nolang)}개 — scripts/apply-lang-links.py 로 맞춘다")
            for x in nolang[:4]:
                R.i(x)
        else:
            R.ok("모든 페이지 바닥글에 언어 링크 5개")

    # 바닥글은 그 콘텐츠 이름·안내, 언어, 문의·개인정보처리방침·이용약관뿐(contracts/바닥글.md, 사장님 지시 2026-12-23)
    if site != "land":
        ok_href = re.compile(r'^(?:(?:https://www\.winteri\.co\.kr)?/(?:contact|privacy|terms)/(?:(?:en|ja|zh|ru|es)/)?|https://db-ip\.com)$')
        wrong = []
        for p in glob.glob(f"{repo}/**/*.html", recursive=True):
            for x in re.findall(r"<footer\b.*?</footer>", read(p) or "", re.S):
                y = re.sub(r'<nav class="foot-lang".*?</nav>', "", x, flags=re.S)
                hs = re.findall(r'<a\b[^>]*href="([^"]*)"', y)
                if 'class="foot-note"' not in x or any(not ok_href.match(h) for h in hs) or sum("/privacy/" in h for h in hs) != 1:
                    wrong.append(os.path.relpath(p, repo))
        if wrong:
            R.e(f"바닥글에 콘텐츠 목록·사이트 링크가 있거나 정책 링크가 없는 파일 {len(wrong)}개 — scripts/apply-footer.py 로 맞춘다")
            for x in wrong[:4]:
                R.i(x)
        else:
            R.ok("바닥글은 콘텐츠 이름·안내, 언어, 정책 링크뿐")

    # 리다이렉트 금지(contracts/리다이렉트-금지.md, 사장님 지시 2026-12-21) — 범위와 상관없이 폴더 전체를 본다
    redir = []
    for d, ds, fs in os.walk(repo):
        ds[:] = [x for x in ds if not x.startswith(".") and x not in ("node_modules", "vendor", "fonts")]
        for f in fs:
            if not f.endswith((".html", ".js")):
                continue
            t = read(os.path.join(d, f)) or ""
            why = [n for n, pat in (("meta refresh", r'http-equiv="refresh"'), ("location.replace", r"location\.replace\("),
                                    ("주소에 lang 쿼리", r'searchParams\.set\("lang"')) if re.search(pat, t)]
            if why:
                redir.append(f"{os.path.relpath(os.path.join(d, f), repo)}: {', '.join(why)}")
    if redir:
        R.e(f"페이지를 다른 주소로 옮기는 코드가 있는 파일 {len(redir)}개 — contracts/리다이렉트-금지.md")
        for x in redir[:5]:
            R.i(x)
    else:
        R.ok("페이지를 옮기는 코드 없음(meta refresh · location.replace · ?lang= 주소)")

    if site != "land":
        check_contracts(site, repo, R)

    # 범위
    if args.full:
        files = sorted(os.path.relpath(p, repo) for p in glob.glob(f"{repo}/**/index.html", recursive=True))
        base = None
        print(f"  (전체 훑기 — index.html {len(files)}개)")
    else:
        if args.rev:
            a, _, b = args.rev.partition("..")
            base, head = a, (b or "HEAD")
            commits = git(repo, "log", "--format=%h %s", f"{a}..{head}") or ""
        else:
            commits = git(repo, "log", f"--since={args.since}", "--format=%h %s") or ""
            if not commits.strip():
                print(f"  ({args.since} 이후 커밋 없음)"); return
            first = commits.strip().splitlines()[-1].split()[0]
            parent = git(repo, "rev-parse", "--verify", "--quiet", f"{first}~1")
            if parent and parent.strip():
                base = parent.strip()
            else:   # 범위에 첫 커밋(사이트 전체 기록)이 들어 있다 — 그것을 기준으로 삼는다
                base = first
                print(f"  (첫 커밋 {first} 은 기준으로만 쓴다)")
            head = "HEAD"
        for c in commits.strip().splitlines():
            R.i(f"커밋 {c[:90]}")
        files = sorted((git(repo, "diff", "--name-only", base, head) or "").split()) if base else []
        if not files:
            print("  (바뀐 파일 없음)"); return

    if args.full:
        head = None
    def cur(rel):
        return read(os.path.join(repo, rel)) if head is None else show(repo, head, rel)

    # 사이트가 이미 쓰고 있는 바깥 호스트(광고·태그·글꼴)는 새 외부 호출로 치지 않는다.
    # 기준은 한국어 홈 — 사람이 승인해 이미 서비스 중인 구성이다.
    known_hosts = hosts_loaded(cur("index.html") or "")

    pages = [f for f in files if f.endswith("index.html")]
    groups = sorted({group_of(f) for f in pages})
    print(f"  바뀐 파일 {len(files)}개 · 페이지 {len(pages)}개 · 묶음 {len(groups)}개")

    # 페이지별
    lang_bad, empty_bad, ads_bad, ads_ko_missing, kor_left, coll, synt, newhost = [], [], [], [], [], [], [], []
    font_bad, link_bad, tag_bad, old_bad = [], [], [], []
    badge_bad = []
    # 사이트가 내부 글꼴로 넘어갔는지 — 한국어 홈에 외부 글꼴이 없으면 넘어간 것이다
    site_converted = not ext_fonts(cur("index.html") or "")
    for rel in pages:
        h = cur(rel)
        if h is None:
            continue
        old = show(repo, base, rel) if base else None
        lang = served(h) or "?"
        if lang != "ko":
            n_new, n_old = foreign_l(h, lang), (foreign_l(old, lang) if old else 0)
            if n_new > n_old:
                lang_bad.append(f"{rel} (+{n_new - n_old})")
            k_new, k_old = len(hangul_runs(h)), (len(hangul_runs(old)) if old else 0)
            if k_new > k_old:
                kor_left.append(f"{rel}: " + " / ".join(sorted(set(r.strip() for r in hangul_runs(h)))[:4]))
            if "adsbygoogle" in h:
                ads_bad.append(rel)
            xl = cross_lang_links(h, lang) if lang != "?" else []
            if xl:
                link_bad.append(f"{rel}: {len(xl)}개 — {', '.join(sorted(set(xl))[:3])}")
        elif site == "intro":
            # 소개 사이트에는 광고를 싣지 않는다(사장님 지시 2026-12-20). 소유권 확인용 메타는 광고가 아니다.
            if "adsbygoogle" in h:
                ads_bad.append(rel)
        elif rel.count("/") >= 1 and "adsbygoogle" not in h:
            ads_ko_missing.append(rel)
        g_at, ext_at = h.find("data-local-guard"), min([x for x in (h.find("googlesyndication.com/pagead"), h.find("googletagmanager.com")) if x >= 0], default=-1)
        own_ga = {"quiz": ["G-DPFNDFEJZJ"], "life": ["G-X0V3ZLW9L6"], "tool": ["G-1Q79LKJ0YS"], "fortune": ["G-PZ1CK3B0JZ"]}.get(site, [])
        if "G-VJLSV3KN3W" in h or re.findall(r"gtag\('config', ?'(G-[A-Z0-9]+)'", h) != own_ga or g_at < 0 or 0 <= ext_at < g_at:
            tag_bad.append(rel)
        # www 아래 옛 주소(2026-12-17 사장님 결정으로 연결 없이 404) 로 가는 링크
        ol = re.findall(r'href="(https?://(?:www\.)?winteri\.co\.kr/(?:updates|tests|games|tools|calc|calculators|guides|topics)(?:[/?#][^"]*)?)"', h)
        if ol:
            old_bad.append(f"{rel}: {', '.join(sorted(set(ol))[:2])}")
        # new·upd 배지는 날짜(data-d)를 달고 5일 뒤 스스로 숨는다(사장님 지시 2026-12-22)
        bd = re.findall(r'<span class="badge (?:new|upd)"([^>]*)>', h)
        if bd and (any(not re.search(r'data-d="\d{4}-\d\d-\d\d"', x) for x in bd) or "data-badge-days" not in h[:h.find("</head>")]):
            badge_bad.append(rel)
        f_new = ext_fonts(h)
        if f_new and (args.full or site_converted or len(f_new) > len(ext_fonts(old) if old else [])):
            font_bad.append(rel)
        if empty_spans(h) > (empty_spans(old) if old else 0):
            empty_bad.append(rel)
        c_new = collisions(h)
        c_old = collisions(old) if (old and not args.full) else set()
        if c_new - c_old or (args.full and c_new):
            coll.append(f"{rel}: {', '.join(sorted(c_new - c_old if not args.full else c_new))}")
        if not args.full:
            s = node_check(h)
            if s:
                synt.append(f"{rel}: {s[0][:80]}")
            hn = hosts_loaded(h) - (hosts_loaded(old) if old else set()) - known_hosts
            hn = {x for x in hn if not x.endswith("winteri.co.kr")}
            if hn:
                newhost.append(f"{rel}: {', '.join(sorted(hn))}")

    def report(lst, bad, good, level="e"):
        if lst:
            (R.e if level == "e" else R.w)(f"{bad} {len(lst)}개")
            for x in lst[:6]:
                R.i(x)
            if len(lst) > 6:
                R.i(f"… 외 {len(lst) - 6}개")
        else:
            R.ok(good)

    report(lang_bad, "번역본에 다른 언어 data-l 이 새로 섞인 파일", "번역본에 다른 언어가 새로 섞이지 않음")
    report(link_bad, "번역본인데 같은 사이트의 다른 언어판으로 가는 링크가 있는 파일", "번역본의 같은 사이트 링크는 모두 그 언어판")
    report(empty_bad, "빈 data-l span 이 새로 생긴 파일", "빈 문구 없음")
    report(kor_left, "번역본 본문에 한글이 새로 늘어난 파일 — 의도한 원어 병기인지 확인", "번역본에 한글이 새로 늘지 않음", "w")
    report(badge_bad, "new·upd 배지에 날짜(data-d)나 5일 뒤 숨기는 한 줄이 없는 파일 — scripts/apply-badge.py 로 맞춘다", "new·upd 배지는 모두 날짜가 있고 5일 뒤 숨는다")
    report(ads_bad, "광고 스크립트가 있으면 안 되는 파일(번역본, 소개 사이트 전체)", "광고는 번역본과 소개 사이트에 없음")
    if ads_ko_missing:
        R.w(f"광고 스크립트가 없는 한국어 콘텐츠 {len(ads_ko_missing)}개 — 아직 얇아서 일부러 뺀 쪽인지 확인")
        for x in ads_ko_missing[:4]:
            R.i(x)
    report(tag_bad, "태그 계약서(contracts/측정-광고-태그.md)와 다른 파일 — scripts/apply-tags.py 로 맞춘다", "로컬 차단 한 줄이 광고·분석보다 앞에 있고, GA4 는 그 사이트 속성 ID 만")
    report(old_bad, "없앤 옛 주소(www 의 /updates/·/tests/ 등)로 가는 링크가 있는 파일", "없앤 옛 주소로 가는 링크 없음")
    report(coll, "스크립트 최상위 이름이 window 속성을 덮는 파일", "window 이름 충돌 없음")
    report(font_bad, "외부에서 글꼴을 받아 오는 파일 — 플릿 규칙: 글꼴은 사이트 안 /fonts/ 에서만", "외부 글꼴 참조 없음")
    for cssf in sorted(glob.glob(f"{repo}/*.css") + glob.glob(f"{repo}/fonts/**/*.css", recursive=True)):
        t = read(cssf) if head is None else show(repo, head, os.path.relpath(cssf, repo))
        if t and re.search(r"@import\s+url\(\s*[\"']?https?://|src:[^;]*url\(\s*[\"']?https?://", t):
            R.e(f"CSS 가 바깥에서 글꼴·스타일을 받아 온다: {os.path.relpath(cssf, repo)}")
    if not args.full:
        report(synt, "인라인 스크립트 문법 오류", "인라인 스크립트 문법 OK")
        report(newhost, "바깥 호스트로 요청이 새로 나가는 파일 — 외부 호출은 사람 승인 항목", "새 바깥 요청 없음")
        linked = set()
        for rel in pages:
            h, old = cur(rel), show(repo, base, rel)
            if h:
                linked |= {x for x in hosts_linked(h) - (hosts_linked(old) if old else set()) if not x.endswith("winteri.co.kr")}
        if linked:
            R.i(f"(참고) 새로 생긴 바깥 링크 호스트: {', '.join(sorted(linked)[:8])}")

    # 묶음별 — 6개 언어 · 스크립트 동일 · game 변경 이력
    missing, parity, gver, parity_w = [], [], [], []
    for g in groups:
        fs = group_files(repo, g)
        rels = {L: os.path.relpath(p, repo) for L, p in fs.items()}
        hs = {L: cur(r) for L, r in rels.items()}
        hs = {L: x for L, x in hs.items() if x}
        absent = [L for L in ALL_LANGS if L not in hs]
        if absent and len(absent) < 6:
            missing.append(f"{g or '(홈)'}: {', '.join(absent)} 없음")
        if len(hs) == 6 and g:
            now = {main_script_md5(x) for x in hs.values()}
            before = None
            if base:
                olds = [show(repo, base, os.path.relpath(fs[L], repo)) for L in ALL_LANGS]
                if all(olds):
                    before = {main_script_md5(x) for x in olds}
            if len(now) > 1 and before is not None and len(before) == 1:
                parity.append(f"{g}: 6개 언어 스크립트가 {len(now)}종")
            elif len(now) > 1 and before is None:
                parity_w.append(f"{g}: 6개 언어 스크립트가 {len(now)}종")
            # 바뀐 언어만 있고 나머지가 그대로면 — 한국어만 고친 경우
            if not args.full:
                changed = {L for L in ALL_LANGS if os.path.relpath(fs[L], repo) in files}
                if changed and changed != set(ALL_LANGS):
                    missing.append(f"{g}: {', '.join(sorted(set(ALL_LANGS) - changed))} 은 이번에 안 바뀜")
        if site == "game" and g and base and "g-ver" in (hs.get("ko") or ""):
            for L, h in hs.items():
                o = show(repo, base, os.path.relpath(fs[L], repo))
                if o and re.search(r">\s*v1\s*<", o) and not re.search(r">\s*v1\s*<", h):
                    gver.append(f"{g}/{L}: v1 공개 기록이 사라짐")
    report(missing, "6개 언어가 다 반영되지 않은 묶음", "6개 언어 모두 반영", "w")
    report(parity, "6개 언어 스크립트가 서로 다른 묶음 (전에는 같았음)", "언어판 스크립트 동일")
    if parity_w:
        report(parity_w, "6개 언어 스크립트가 서로 다른 묶음 (비교 기준 없음 — 원래부터일 수 있다)", "", "w")
    if site == "game":
        report(gver, "g-ver 의 v1 공개 기록이 사라진 파일", "g-ver v1 공개 기록 보존")

    # 홈 — 업데이트 영역
    homes = {L: cur(os.path.relpath(p, repo)) for L, p in group_files(repo, "").items()}
    if site == "intro":
        if any(h and updates_items(h) is not None for h in homes.values()):
            R.e("intro 홈에 업데이트 영역이 있다 — 사장님 결정으로 만들지 않는다")
    else:
        counts = {L: (len(updates_items(h)) if h and updates_items(h) is not None else None) for L, h in homes.items()}
        if any(v is None for v in counts.values()):
            R.e(f"업데이트 영역이 없는 홈: {[L for L, v in counts.items() if v is None]}")
        else:
            over = {L: v for L, v in counts.items() if v > UPD_LIMIT}
            (R.e(f"업데이트 영역 {UPD_LIMIT}개 초과: {over}") if over else
             R.ok(f"업데이트 영역 {sorted(set(counts.values()))}개 (한도 {UPD_LIMIT})"))
            if len(set(counts.values())) > 1:
                R.w(f"언어마다 업데이트 항목 수가 다르다: {counts}")
            nodate = [L for L, h in homes.items() if any("<time" not in li for li in updates_items(h))]
            if nodate:
                R.e(f"날짜(<time>) 없는 업데이트 항목이 있는 홈: {nodate}")
        if not args.full and base:
            content_changed = [g for g in groups if g]
            home_changed = any(group_of(f) == "" for f in pages)
            if content_changed and not home_changed:
                R.w("콘텐츠는 바뀌었는데 홈 업데이트 영역은 그대로다 — 결함 수정이면 정상, 고도화면 기재 누락")

    # sitemap
    sm = cur("sitemap.xml")
    if sm:
        try:
            minidom.parseString(sm)
            n = sm.count("<loc>")
            n_old = show(repo, base, "sitemap.xml").count("<loc>") if base and show(repo, base, "sitemap.xml") else n
            # 새 콘텐츠 배치: 범위 안에서 새로 생기거나 지워진 index.html 수만큼 <loc> 이 늘고 줄어야 한다
            added = [f for f in (git(repo, "diff", "--name-only", "--diff-filter=A", base, head or "HEAD") or "").split()
                     if f.endswith("index.html")] if base and not args.full else []
            removed = [f for f in (git(repo, "diff", "--name-only", "--diff-filter=D", base, head or "HEAD") or "").split()
                       if f.endswith("index.html")] if base and not args.full else []
            expect = len(added) - len(removed)
            if n - n_old == expect:
                R.ok(f"sitemap XML OK · <loc> {n}" + (f" (새 페이지 {len(added)}개 · 지운 페이지 {len(removed)}개 → {n_old} → {n})" if expect or added else ""))
            else:
                R.e(f"sitemap <loc> 개수가 {n_old} → {n} 인데 새로 생긴 페이지는 {len(added)}개, 지운 페이지는 {len(removed)}개다 (기대 {n_old + expect})")
            m_host = re.search(r"<loc>(https?://[^/<]+)/", sm)
            if added and m_host:
                missing_loc = [f for f in added if f"<loc>{m_host.group(1)}/{f[:-len('index.html')]}</loc>" not in sm]
                (R.e(f"새 페이지인데 sitemap 에 없다: {missing_loc[:6]}" + (f" 외 {len(missing_loc)-6}개" if len(missing_loc) > 6 else ""))
                 if missing_loc else R.ok(f"새 페이지 {len(added)}개 모두 sitemap 에 있음"))
        except Exception as ex:
            R.e(f"sitemap XML 파싱 실패: {ex}")
        if not args.full and base:
            stale = []
            entries = dict(re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sm))
            for g in groups:
                if not g:
                    continue
                for L, p in group_files(repo, g).items():
                    rel = os.path.relpath(p, repo)
                    if rel not in files:
                        continue
                    h = cur(rel) or ""
                    can = re.search(r'rel="canonical" href="([^"]+)"', h)
                    if not can:
                        continue
                    day = content_day(repo, base, head, rel)
                    lm = entries.get(can.group(1))
                    if lm is None:
                        stale.append(f"{can.group(1)} — sitemap 에 없음")
                    elif day and lm[:10] < day:
                        stale.append(f"{can.group(1)} lastmod {lm} < 작업일 {day}")
            report(stale, "sitemap lastmod 가 작업일보다 오래된 URL", "고친 콘텐츠의 sitemap lastmod 최신", "w")


def main():
    ap = argparse.ArgumentParser(description="winteri 회차 검증")
    ap.add_argument("sites", nargs="+", help=f"{' '.join(SITES)} 또는 all")
    ap.add_argument("--since", default="12 hours ago", help='git log --since 값 (기본 "12 hours ago")')
    ap.add_argument("--rev", help="A..B 커밋 범위")
    ap.add_argument("--full", action="store_true", help="커밋과 무관하게 전체를 훑는다")
    args = ap.parse_args()
    sites = SITES if "all" in args.sites else args.sites
    for s in sites:
        if s not in SITES:
            ap.error(f"모르는 사이트: {s}")
    print(f"window 이름 {len(WINDOW)}개 · 파서: {'TypeScript (' + TS + ')' if TS else '정규식(덜 정확)'}")
    R = Report()
    for s in sites:
        check_site(s, args, R)
    print(f"\n━━ 합계: 오류 {R.err} · 경고 {R.warn}")
    sys.exit(1 if R.err else 0)


if __name__ == "__main__":
    main()
