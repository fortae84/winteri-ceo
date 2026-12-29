import json,os
D=os.path.dirname(os.path.abspath(__file__))
def b36(n):
    s=''
    while True:
        s='0123456789abcdefghijklmnopqrstuvwxyz'[n%36]+s; n//=36
        if not n: return s
L=[]
for k in range(3):
    try: j=json.load(open(f'{D}/lib-{k}.json'))
    except Exception: j=json.load(open(f'{D}/lib-1.json'))
    L.append(' '.join(','.join(b36(x) for x in a) for a in j))
head=open(D+'/head.js').read(); core=open(D+'/core.js').read(); gl=open(D+'/gl.js').read()
seeds='''  // 던지기의 씨앗 — 세기마다 한 줄, 빈칸으로 나눈 열여섯 묶음은 bits 를 이진수로 읽은 차례(첫 가락이 1의 자리). 36진수.
  // 묶음마다 굴려 보고 고른 것: 틈 0.06 이상, 기울기 6도 안, 3초 안에 멈춤, 가락끼리 파고듦 0.036 이하(가락 길이 2, 폭 0.43 기준)
  const SEEDS = [
'''+',\n'.join(f'    "{x}"' for x in L)+'''
  ].map((s) => s.split(" ").map((g) => (g ? g.split(",").map((x) => parseInt(x, 36)) : [])));

'''
open('/home/fortae/winteri/winteri-fortune/yutjeom/yut-3d.js','w').write(head+core+seeds+gl)
print([len(x) for x in L])
