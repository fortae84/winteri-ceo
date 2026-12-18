# 구조화 데이터 필수 항목·제목/설명 길이 점검 — 읽기만 한다. python3 -I scripts/seo-ld.py
import os,re,json,html
from collections import Counter,defaultdict
from urllib.parse import urlsplit
R='/home/fortae/winteri/winteri-';HOST={'intro':'www','quiz':'quiz','game':'game','life':'life','tool':'tool','fortune':'fortune'}
BY={f'{v}.winteri.co.kr':k for k,v in HOST.items()}
iss=defaultdict(list);tl=[];dl=[]
def ex(u):
  q=urlsplit(u);s=BY.get(q.netloc)
  if not s:return None
  p=R+s+q.path
  return os.path.exists(p) or os.path.exists(p+'index.html')
for s in HOST:
  for d,ds,fs in os.walk(R+s):
    ds[:]=[x for x in ds if not x.startswith('.')]
    for f in fs:
      if not f.endswith('.html'):continue
      fp=os.path.join(d,f);raw=open(fp,encoding='utf-8').read();u=fp[len(R+s):]
      if 'noindex' in raw[:5000] and re.search(r'name="robots"[^>]*noindex',raw):continue
      t=re.search(r'<title>(.*?)</title>',raw,re.S);t=html.unescape(t.group(1).strip()) if t else ''
      m=re.search(r'<meta name="description" content="([^"]*)"',raw);dsc=html.unescape(m.group(1)) if m else ''
      tl.append((s,len(t),u));dl.append((s,len(dsc),u))
      for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S):
        j=json.loads(b)
        def w(o):
          if isinstance(o,list):[w(x) for x in o];return
          if not isinstance(o,dict):return
          ts=o.get('@type');ts=ts if isinstance(ts,list) else [ts]
          if 'BreadcrumbList' in ts:
            il=o['itemListElement']
            for i,x in enumerate(il):
              it=x.get('item');it=it.get('@id') if isinstance(it,dict) else it
              if i<len(il)-1 and not it:iss['bc 중간 item 없음'].append((s,u))
              if not (x.get('name') or '').strip():iss['bc name 빈값'].append((s,u))
              if it and ex(it) is False:iss['bc item 404'].append((s,u,it))
          if 'Article' in ts:
            a=o.get('author');aa=a if isinstance(a,list) else [a]
            for x in aa:
              if not isinstance(x,dict) or not x.get('name') or x.get('@type') not in('Person','Organization'):iss['Article author 형식'].append((s,u,str(x)[:80]))
            im=o.get('image');im=im if isinstance(im,list) else [im]
            for x in im:
              x=x.get('url') if isinstance(x,dict) else x
              if not x or ex(x) is False:iss['Article image 404'].append((s,u,x))
            if len(o.get('headline',''))>110:iss['headline 110자 초과'].append((s,u))
          if 'Organization' in ts and 'logo' in o:
            lg=o['logo'];lg=lg.get('url') if isinstance(lg,dict) else lg
            if ex(lg) is False:iss['Org logo 404'].append((s,u,lg))
          for k in('url','@id'):
            v=o.get(k)
            if isinstance(v,str) and v.startswith('http') and ex(v.split('#')[0]) is False:iss[f'LD {k} 404'].append((s,u,v))
          for v in o.values():w(v)
        w(j)
for k,v in iss.items():print(k,len(v),v[:3])
for nm,L,lo,hi in(('title',tl,10,70),('desc',dl,50,160)):
  c=Counter((s,'짧음' if n<lo else '김') for s,n,u in L if n<lo or n>hi)
  print(nm,dict(c), [x for x in L if x[1]<lo][:4])
