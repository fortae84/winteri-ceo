# 플릿 Search Console 정적 점검 — 읽기만 한다. python3 -I scripts/seo-audit.py (2026-12-15·12-17·12-18 총괄 점검에 쓴 것)
import datetime
import os,re,json,sys,html
from collections import defaultdict,Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote,urljoin
R='/home/fortae/winteri/winteri-'
HOST={'intro':'www','quiz':'quiz','game':'game','life':'life','tool':'tool','fortune':'fortune','land':'land'}
BY={f'{v}.winteri.co.kr':k for k,v in HOST.items()}
LG=['en','ja','zh','ru','es'];HL={'ko':'ko','en':'en','ja':'ja','zh-CN':'zh','ru':'ru','es':'es'}
han=re.compile('[가-힣]')
class P(HTMLParser):
  def __init__(s):
    super().__init__();s.m=defaultdict(list);s.links=[];s.ids=set();s.ld=[];s.txt=[];s.mode=[];s.title='';s.h=[];s.img=[];s.src=[];s.inl=[];s.canon=[];s.alt=[];s.lang='';s.body=False;s.ins=0;s.ifr=[];s.css=[];s.cur=None;s.hcur=None;s.svg=0;s.empt=0;s.inp=[];s.lab=set()
  def handle_starttag(s,t,a):
    a={k:(v or '') for k,v in a}
    if 'id' in a:s.ids.add(a['id'])
    if t=='html':s.lang=a.get('lang','')
    if t=='body':s.body=True
    if t=='svg':s.svg+=1
    if t=='meta':s.m[a.get('name') or a.get('property') or a.get('http-equiv')].append(a.get('content',''))
    if t=='link':
      r=a.get('rel','')
      if r=='canonical':s.canon.append(a.get('href'))
      if r=='alternate' and 'hreflang' in a:s.alt.append((a['hreflang'],a.get('href')))
      if r in('stylesheet','icon','preload'):s.css.append(a.get('href'))
    if t=='a':s.links.append((a.get('href'),a.get('rel','')))
    if t=='img':s.img.append(a)
    if t=='iframe':s.ifr.append(a.get('src',''))
    if t=='ins':s.ins+=1
    if t=='script':
      s.cur='ld' if a.get('type')=='application/ld+json' else 'js'; s.buf=''
      if 'src' in a:s.src.append(a['src'])
    if t in('style','template'):s.cur='x';s.buf=''
    if t=='title' and not s.svg:s.cur='t';s.buf=''
    if re.fullmatch('h[1-6]',t):s.hcur=[int(t[1]),'']
  def handle_endtag(s,t):
    if t=='svg':s.svg-=1
    if t=='script':
      (s.ld if s.cur=='ld' else s.inl).append(s.buf);s.cur=None
    elif t in('style','template'):s.cur=None
    elif t=='title' and s.cur=='t':s.title=s.buf;s.cur=None
    if re.fullmatch('h[1-6]',t) and s.hcur:s.h.append(tuple(s.hcur));s.hcur=None
  def handle_data(s,d):
    if s.cur:s.buf+=d;return
    if s.hcur:s.hcur[1]+=d
    if s.body:s.txt.append(d)
pages={};iss=defaultdict(list)
def add(site,k,p,d=''):iss[(site,k)].append((p,d))
files=defaultdict(set)
for site in HOST:
  root=R+site
  for d,ds,fs in os.walk(root):
    ds[:]=[x for x in ds if not x.startswith('.') and x!='node_modules']
    for f in fs:
      rel='/'+os.path.relpath(os.path.join(d,f),root)
      files[site].add(rel)
      if f.endswith('.html'):
        p=P();raw=open(root+rel,encoding='utf-8').read();p.feed(raw);p.raw=raw
        u=rel[:-10] if rel.endswith('/index.html') else rel
        pages[(site,u)]=p
def lang(u):
  q=[x for x in u.split('/') if x in LG]; return q[-1] if q else 'ko'
print({s:sum(1 for k in pages if k[0]==s) for s in HOST})
tt=defaultdict(list);dd=defaultdict(list)
norm=lambda t:re.sub(r'\s+','',html.unescape(re.sub('<[^>]+>','',t)))
for (site,u),p in pages.items():
  L=lang(u);self_=f'https://{HOST[site]}.winteri.co.kr{u}'
  nonidx=any('noindex' in x for x in p.m['robots'])
  if nonidx:add(site,'noindex',u);
  if site=='land':continue
  exp={'zh':('zh','zh-CN','zh-Hans')}.get(L,(L,))
  if p.lang not in exp:add(site,'lang',u,p.lang)
  if not p.title.strip():add(site,'title 없음',u)
  if not nonidx:tt[(site,p.title.strip())].append(u);dd[(site,(p.m['description'] or [''])[0])].append(u)
  if len(p.m['description'])!=1:add(site,'description 개수',u,len(p.m['description']))
  if p.canon!=[self_] and not nonidx:add(site,'canonical',u,p.canon)
  if not nonidx:
    al=dict(p.alt)
    if len(al)!=7 or len(p.alt)!=7:add(site,'hreflang 개수',u,len(p.alt))
    for h,v in p.alt:
      pu=urlsplit(v);t=pages.get((BY.get(pu.netloc),pu.path))
      if not t:add(site,'hreflang 대상 없음',u,v)
      else:
        if h!='x-default' and lang(pu.path)!=HL.get(h):add(site,'hreflang 언어 틀림',u,(h,v))
        if self_ not in [x[1] for x in t.alt]:add(site,'hreflang 상호참조',u,v)
    if self_ not in al.values():add(site,'hreflang 자기없음',u)
  n=sum(1 for l,_ in p.h if l==1)
  if n!=1:add(site,'h1 개수',u,n)
  pr=0
  for l,_ in p.h:
    if pr and l>pr+1:add(site,'제목 단계 건너뜀',u,(pr,l));break
    pr=l
  if not p.m['viewport']:add(site,'viewport',u)
  for i in p.m['og:image']:
    q=urlsplit(i)
    if q.netloc not in BY or unquote(q.path) not in files[BY[q.netloc]]:add(site,'og:image 없음',u,i)
  if not p.m['og:image']:add(site,'og:image 미기재',u)
  if p.m['og:url']!=[self_]:add(site,'og:url',u,p.m['og:url'])
  body=norm(''.join(p.txt))
  p.n=len(body)
  for b in p.ld:
    try:j=json.loads(b)
    except Exception as e:add(site,'JSON-LD 파싱',u,str(e));continue
    if L!='ko' and han.search(b):add(site,'JSON-LD 한글',u)
    def walk(o):
      if isinstance(o,list):
        for x in o:walk(x)
      elif isinstance(o,dict):
        t=o.get('@type');ts=t if isinstance(t,list) else [t]
        for x in ts:iss[('LD',str(x))].append((site,u))
        for k in('aggregateRating','review','offers'):
          if k in o:add(site,'LD '+k,u,str(o[k])[:100])
        if 'Question' in ts and norm(o.get('name','')) not in body:add(site,'FAQ 질문 화면없음',u,o.get('name'))
        if 'Answer' in ts and norm(o.get('text',''))[:40] not in body:add(site,'FAQ 답 화면없음',u,o.get('text','')[:50])
        if 'BreadcrumbList' in ts:
          il=o.get('itemListElement',[])
          for i,x in enumerate(il):
            if x.get('position')!=i+1 or not x.get('name') and not isinstance(x.get('item'),dict):add(site,'breadcrumb 형식',u)
            it=x.get('item');it=it.get('@id') if isinstance(it,dict) else it
            if it:
              q=urlsplit(it)
              if q.netloc in BY and (BY[q.netloc],q.path) not in pages:add(site,'breadcrumb 주소',u,it)
        if 'Article' in ts:
          for k in('headline','datePublished','author','image'):
            if k not in o:add(site,'Article '+k+' 없음',u)
        for k in('datePublished','dateModified'):
          if k in o and (not re.match(r'\d{4}-\d\d-\d\d',o[k]) or o[k][:10]>datetime.date.today().isoformat()):add(site,'LD 날짜',u,o[k])
        for x in o.values():walk(x)
    walk(j)
  js='\n'.join(p.inl)
  g=sorted(re.findall(r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]([^'\"]+)",p.raw));gs=[x for x in p.src if 'googletagmanager' in x]
  gt=re.findall(r"GTM-[A-Z0-9]+",p.raw)
  iss[('TAG',f'{site} ko={L=="ko"} config={g} gtagsrc={len(gs)} gtm={Counter(gt)} gtm.js={js.count("gtm.js")} ads={sum("adsbygoogle.js" in x for x in p.src)} acct={len(p.m["google-adsense-account"])} consent={"consent" in js}')].append(u)
  for i in p.img:
    if 'alt' not in i:add(site,'img alt',u,i.get('src'))
    if not(i.get('width') and i.get('height')) and 'googletag' not in i.get('src',''):add(site,'img 크기없음',u,i.get('src'))
    s0=i.get('src','')
    if s0.startswith('/') and s0.split('?')[0] not in files[site]:add(site,'img 깨짐',u,s0)
  for c in p.css+p.src:
    if c and c.startswith('/') and not c.startswith('//') and c.split('?')[0] not in files[site]:add(site,'자원 깨짐',u,c)
  for h,rel in p.links:
    if h is None:continue
    if h in('','#') or h.startswith('javascript'):add(site,'빈 링크',u,h);continue
    q=urlsplit(urljoin(self_,h))
    if q.scheme=='http':add(site,'http 링크',u,h)
    if q.netloc in BY:
      s2=BY[q.netloc];t=pages.get((s2,q.path))
      if not t:
        if unquote(q.path) in files[s2]:
          if q.path.endswith('index.html'):add(site,'index.html 링크',u,h)
        elif (s2,q.path+'/') in pages:add(site,'슬래시 없는 링크',u,h)
        else:add(site,'깨진 링크',u,h)
      elif q.fragment and unquote(q.fragment) not in t.ids and not(site=='game' and q.fragment in('official','lab')):add(site,'깨진 앵커',u,h)  # #official·#lab 은 게임 홈의 칸 고르기 주소(정식-실험실.md)
      if t and L!=lang(q.path) and s2==site:pass
      if t:t.inn=getattr(t,'inn',0)+(1 if (s2,q.path)!=(site,u) else 0)
for (s,t),v in tt.items():
  if len(v)>1:add(s,'title 중복',v[0],(t,v[1:4]))
for (s,t),v in dd.items():
  if len(v)>1:add(s,'desc 중복',v[0],(t[:60],v[1:4]))
import xml.etree.ElementTree as E
N='{http://www.sitemaps.org/schemas/sitemap/0.9}'
for s in HOST:
  if s=='land':continue
  t=E.parse(R+s+'/sitemap.xml');locs=[]
  for x in t.iter(N+'url'):
    l=x.find(N+'loc').text.strip();locs.append(l);lm=x.find(N+'lastmod')
    if lm is None:add(s,'lastmod 없음',l)
    elif lm.text[:10]>datetime.date.today().isoformat():add(s,'lastmod 미래',l,lm.text)
    q=urlsplit(l)
    if (BY.get(q.netloc),q.path) not in pages:add(s,'sitemap 404',l)
  if len(set(locs))!=len(locs):add(s,'sitemap 중복','')
  for (a,u),p in pages.items():
    if a==s and f'https://{HOST[s]}.winteri.co.kr{u}' not in locs and not any('noindex' in x for x in p.m['robots']):add(s,'sitemap 빠짐',u)
for (s,u),p in pages.items():
  if s!='land' and not getattr(p,'inn',0):add(s,'들어오는 링크 0',u)
  if s!='land' and p.n<(900 if lang(u) in('ko','ja','zh') else 1800):add(s,'얇은 쪽',u,p.n)
  tl=len(p.title)
for k,v in sorted(iss.items(),key=lambda x:str(x[0])):
  print(k[0],'|',k[1],'|',len(v),'|',str(v[:3])[:330])
