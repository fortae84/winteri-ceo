#!/usr/bin/env python3
# 한국어 쪽의 본문 분량과 서로 닮은 정도를 잰다 — 읽기만 한다. python3 -I scripts/thin-check.py (2026-12-29 AdSense·Search Console 점검에 쓴 것)
# 본문은 <main> 에서 script·style·svg·nav·dialog 를 뺀 글자, 닮음은 14자 조각이 겹치는 비율(작은 쪽 기준).
import re,os,html,collections,subprocess
R='/home/fortae/winteri/winteri-';S=['intro','game','quiz','life','tool','fortune'];LG={'en','ja','zh','ru','es'}
def body(s):
  m=re.search(r'(?s)<main.*?</main>',s);s=m.group(0) if m else s
  s=re.sub(r'(?s)<(script|style|header|footer|nav|svg|dialog|template)\b.*?</\1>','',s);s=re.sub(r'<[^>]+>',' ',s);return re.sub(r'\s+',' ',html.unescape(s)).strip()
T={}
for s in S:
  for d,ds,fs in os.walk(R+s):
    ds[:]=[x for x in ds if x[0]!='.']
    if 'index.html' in fs:
      p=os.path.relpath(d,R+s);p='' if p=='.' else p
      if p.split('/')[-1] in LG: continue
      T[s,p]=(body(open(d+'/index.html',encoding='utf-8').read()))
for s in S:
  L=sorted((len(t),p) for (x,p),t in T.items() if x==s)
  print(s,len(L),'중앙',L[len(L)//2][0],'<1000:',sum(a<1000 for a,b in L),'<1500:',sum(a<1500 for a,b in L),'<2000:',sum(a<2000 for a,b in L));print('  ',L[:22])
sh={k:{t[i:i+14] for i in range(0,len(t)-14)} for k,t in T.items() if k[1]}
df=collections.Counter(g for v in sh.values() for g in v)
inv=collections.defaultdict(list)
for k,v in sh.items():
  for g in v:
    if 2<=df[g]<=40: inv[g].append(k)
C=collections.Counter()
for ks in inv.values():
  for i in range(len(ks)):
    for j in range(i): C[(ks[j],ks[i])]+=1
r=[]
for (a,b),n in C.items():
  m=min(len(sh[a]),len(sh[b])); r.append((n/m,a,b,len(T[a]),len(T[b])))
r.sort(reverse=True);print('닮은 쌍');[print(round(x[0],2),*x[1:]) for x in r[:30]]
rep={k:sum(1 for g in v if df[g]>8)/max(1,len(v)) for k,v in sh.items()}
print('되풀이 문구 비율 높은 쪽');[print(round(v,2),k,len(T[k])) for k,v in sorted(rep.items(),key=lambda x:-x[1])[:25]]
