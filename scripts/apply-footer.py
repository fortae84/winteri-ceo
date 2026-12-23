#!/usr/bin/env python3
"""계약서 contracts/바닥글.md 를 한 사이트의 모든 HTML 에 맞춘다 — 사장님 지시 2026-12-23
("footer 에는 해당 컨텐츠 내용만 나오게해 사이트 관련, 컨텐츠 링크 삭제해 그리고 정책에 정의해놔").

  python3 -I scripts/apply-footer.py <사이트 폴더나 사본 경로> [--site game]            # 바뀔 파일 수만 본다
  python3 -I scripts/apply-footer.py <사이트 폴더나 사본 경로> [--site game] --write    # 쓴다 (그 사이트 담당이 한다)

바닥글을 통째로 다시 만든다: 콘텐츠 이름과 안내 한 줄 · 언어 링크(있던 foot-lang 그대로) · © · 문의·개인정보처리방침·이용약관.
사이트 이름은 경로에서 알아낸다. 스크래치패드 사본이면 --site 로 준다. 여러 번 돌려도 결과가 같다.
"""
import html, os, re, sys

LANGS = ('ko', 'en', 'ja', 'zh', 'ru', 'es')
SITES = ('game', 'quiz', 'life', 'tool', 'fortune', 'intro')
NOTE = {
    'game': ('진행 상황과 최고 기록은 이 브라우저에만 저장됩니다.', 'Your progress and best scores are saved only in this browser.', '進行状況と最高記録はこのブラウザだけに保存されます。', '进度和最佳纪录只保存在本浏览器中。', 'Прогресс и рекорды хранятся только в этом браузере.', 'Tu progreso y tus récords se guardan solo en este navegador.'),
    'quiz': ('테스트 결과는 재미와 자기 이해를 위한 참고용입니다. 답변은 서버로 보내지 않고, 결과는 공유 링크를 만들 때만 그 주소에 담깁니다.', 'Results are for fun and self-reflection only. Your answers are not sent to a server; results go into a link only when you share one.', '診断結果は楽しみと自己理解のための参考です。回答はサーバーに送信せず、結果は共有リンクを作ったときだけその URL に入ります。', '测试结果仅供娱乐和自我了解参考。你的回答不会发送到服务器，只有生成分享链接时结果才会写入该链接。', 'Результаты — только для развлечения и самопознания. Ответы не отправляются на сервер, а результат попадает в ссылку, только если вы ею делитесь.', 'Los resultados son solo para divertirse y reflexionar. Tus respuestas no se envían a ningún servidor; el resultado solo va en el enlace si lo compartes.'),
    'life': ('계산 결과는 참고용이며 실제와 다를 수 있습니다.', 'Results are for reference only and may differ from the actual figures.', '計算結果は参考用で、実際とは異なる場合があります。', '计算结果仅供参考，可能与实际不同。', 'Результаты справочные и могут отличаться от реальных.', 'Los resultados son orientativos y pueden diferir de los reales.'),
    'guide': ('제도는 바뀔 수 있으니 신청·신고 전에 관계 기관에서 확인하세요.', 'Rules can change, so check with the relevant office before you apply or file.', '制度は変わることがあります。申請・申告の前に関係機関で確認してください。', '制度可能会变，申请或申报前请向相关机构确认。', 'Правила могут измениться: перед подачей уточните их в соответствующем ведомстве.', 'Las normas pueden cambiar: confírmalas con el organismo correspondiente antes de solicitar o declarar.'),
    'tool': ('결과와 조회 정보는 참고용입니다.', 'Results and lookups are for reference only.', '結果と照会情報は参考用です。', '结果和查询信息仅供参考。', 'Результаты носят справочный характер.', 'Los resultados son solo orientativos.'),
    'fortune': ('과학적 근거가 없는 전통 문화로, 재미를 위한 참고용입니다.', 'Traditional culture with no scientific basis, for fun only.', '科学的根拠のない伝統文化で、楽しみのための参考です。', '属于没有科学依据的传统文化，仅供娱乐参考。', 'Традиционная культура без научной основы, только для развлечения.', 'Cultura tradicional sin base científica, solo para entretenerse.'),
}
LEGAL = (('contact', ('문의', 'Contact', 'お問い合わせ', '联系我们', 'Контакты', 'Contacto')),
         ('privacy', ('개인정보처리방침', 'Privacy Policy', 'プライバシーポリシー', '隐私政策', 'Политика конфиденциальности', 'Política de privacidad')),
         ('terms', ('이용약관', 'Terms of Use', '利用規約', '使用条款', 'Условия использования', 'Términos de uso')))
DBIP = re.compile(r'^(?:myip)/')      # DB-IP Lite 를 실제로 쓰는 쪽만 표기한다(라이선스 의무)
FOOT = re.compile(r'[ \t]*<footer\b.*?</footer>', re.S)

def text(x):
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', x))).strip()

def name_of(s, site, rel):
    m = re.search(r'<(\w+)\b[^>]*aria-current="page"[^>]*>(.*?)</\1>', re.sub(r'<header class="site-(?:bar|header)".*?</header>', '', s, count=1, flags=re.S), re.S)
    if m and text(m.group(2)):
        return text(m.group(2))
    if site == 'intro':
        m = re.search(r'<h1\b[^>]*>(.*?)</h1>', s, re.S)
        if not m or rel == 'index.html' or rel[3:] == 'index.html':
            return 'Winteri'
        w = text(m.group(1)).split(' ')      # 'Winna WINNA' 처럼 같은 말이 잇따르면 하나만
        return ' '.join(x for i, x in enumerate(w) if not i or x.lower() != w[i - 1].lower())
    m = re.search(r'class="brand-sub">(.*?)</span>\s*</', s, re.S)
    if m and text(m.group(1)):
        return 'Winteri ' + text(m.group(1))
    return 'Winteri'

def legal(site, slug, lang):
    tail = '' if lang == 'ko' else lang + '/'
    return ('' if site == 'intro' else 'https://www.winteri.co.kr') + f'/{slug}/{tail}'

def build(s, rel, site):
    m = re.search(r'<html\b[^>]*\bdata-served="(\w+)"', s)
    nav = re.search(r'<nav class="foot-lang".*?</nav>', s, re.S)
    if not m or not nav or len(FOOT.findall(s)) != 1:
        return None
    lang = m.group(1); i = LANGS.index(lang)
    key = 'guide' if site == 'life' and rel.startswith('guides/') else site
    note = f'<span data-l="{lang}">{NOTE[key][i]}</span>' if key in NOTE else ''
    db = ' · IP Geolocation by <a href="https://db-ip.com" rel="noopener">DB-IP</a>' if site == 'tool' and DBIP.match(rel) else ''
    links = ''.join(f'<a href="{legal(site, k, lang)}"><span data-l="{lang}">{v[i]}</span></a>' for k, v in LEGAL)
    f = (f'  <footer class="site-footer">\n    <div class="wrap">\n      <p class="foot-note"><b>{html.escape(name_of(s, site, rel), quote=False)}</b>{note}</p>\n'
         f'      {nav.group(0)}\n      <div class="foot-bottom">\n        <span>© 2026 Winteri{db}</span>\n        <span class="foot-legal">{links}</span>\n      </div>\n    </div>\n  </footer>')
    return FOOT.sub(lambda _: f, s)

def main():
    a = sys.argv[1:]; root = os.path.abspath(a[0]); write = '--write' in a
    site = a[a.index('--site') + 1] if '--site' in a else next((x for x in SITES if f'winteri-{x}' in root.split(os.sep)), None)
    if site not in SITES:
        sys.exit('--site 로 사이트를 알려 주세요: ' + ' '.join(SITES))
    seen = changed = 0; bad = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if not x.startswith('.') and x != 'node_modules']
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(d, f); s = open(p, encoding='utf-8', newline='').read()
            if '<footer' not in s:
                continue
            seen += 1; t = build(s, os.path.relpath(p, root), site)
            if t is None:
                bad.append(p); continue
            if t != s:
                changed += 1
                if write:
                    open(p, 'w', encoding='utf-8', newline='').write(t)
    print(f'{root} ({site}): 바닥글 {seen}개, {"고침" if write else "바뀔 것"} {changed}개, 손으로 볼 것 {len(bad)}개')
    for p in bad[:20]:
        print('  ✗', p)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
