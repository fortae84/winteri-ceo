#!/usr/bin/env python3
"""실제 주소 점검 — sitemap 에 든 모든 주소가 리다이렉트 없이 한 번에 200 으로 열리는지 본다. 읽기만 한다.

  python3 -I scripts/redirect-check.py            # 여섯 사이트 전부
  python3 -I scripts/redirect-check.py game life  # 고른 사이트만

브라우저가 아니라 단순 요청이라 방문·광고 요청으로 잡히지 않는다. 계약서 contracts/리다이렉트-금지.md.
끝에 서버에 남겨 둔 예외(apex→www, http→https, 끝 슬래시)가 지금도 그대로인지 한 줄씩 보여 준다.
"""
import re, sys, http.client, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = "/home/fortae/winteri"
SITES = ["intro", "game", "quiz", "life", "tool", "fortune"]

def head(url):
    u = urllib.parse.urlsplit(url)
    C = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    for _ in range(2):
        try:
            c = C(u.netloc, timeout=20)
            c.request("GET", (u.path or "/") + ("?" + u.query if u.query else ""), headers={"User-Agent": "winteri-redirect-check"})
            r = c.getresponse(); r.read(2048); c.close()
            return r.status, r.getheader("Location") or ""
        except Exception as e:
            err = str(e)
    return 0, err

def main():
    sites = [s for s in sys.argv[1:] if s in SITES] or SITES
    bad = 0
    for s in sites:
        urls = re.findall(r"<loc>([^<]+)</loc>", open(f"{ROOT}/winteri-{s}/sitemap.xml", encoding="utf-8").read())
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(head, urls))
        no = [(u, st, loc) for u, (st, loc) in zip(urls, res) if st != 200]
        bad += len(no)
        print(f"{'✓' if not no else '✗'} {s:8} sitemap 주소 {len(urls)}개 — 한 번에 200: {len(urls) - len(no)}개" + (f", 아닌 것 {len(no)}개" if no else ""))
        for u, st, loc in no[:10]:
            print(f"    {st} {u} {'-> ' + loc if loc else ''}")
    print("\n서버에 남겨 둔 예외(계약서 표) — 지금 동작:")
    for u in ("https://winteri.co.kr/", "http://game.winteri.co.kr/maze/", "https://game.winteri.co.kr/maze", "https://game.winteri.co.kr/maze/?lang=en"):
        st, loc = head(u)
        print(f"    {st} {u} {'-> ' + loc if loc else ''}")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
