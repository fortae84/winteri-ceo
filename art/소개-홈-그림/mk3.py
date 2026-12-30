# 다섯 장면을 한 HTML 로 만든다. 480x560, 같은 빛(왼쪽 위)·같은 그림자·같은 둥근 모서리.
import calendar,math
D='/tmp/claude-1000/s/006972465993/scratchpad/intro30/z/'
qr=open(D+'qr.txt').read()
G='file:///home/fortae/winteri/winteri-game/img/play-'
css='''
@font-face{font-family:P;src:url(file:///home/fortae/winteri/winteri-intro/fonts/pretendard/PLACE) format("woff2");}
*{box-sizing:border-box;margin:0}body{background:#999;width:2600px;display:flex;gap:20px}
.s{position:relative;width:480px;height:528px;overflow:hidden;font-family:"Pretendard Variable",Pretendard,sans-serif;--sh:12,18,30;flex:none;
 background:radial-gradient(75% 60% at 22% 4%,var(--hi),transparent 100%),radial-gradient(90% 70% at 100% 100%,var(--c3),transparent 100%),linear-gradient(155deg,var(--c1),var(--c2) 60%,var(--c2))}
.s>i.fl{position:absolute;left:-10%;right:-10%;bottom:-22%;height:46%;border-radius:50%;background:radial-gradient(closest-side,rgba(var(--sh),.42),transparent)}
.k{position:absolute;border-radius:22px;background:#fff;color:#16181d;box-shadow:inset 0 1.5px 0 rgba(255,255,255,.95),inset 0 -3px 0 rgba(20,24,40,.10),0 3px 6px rgba(var(--sh),.22),0 26px 44px -10px rgba(var(--sh),.60);overflow:hidden}
.bk{box-shadow:inset 0 1.5px 0 rgba(255,255,255,.8),inset 0 -3px 0 rgba(20,24,40,.12),0 3px 6px rgba(var(--sh),.20),0 18px 30px -8px rgba(var(--sh),.52)}
.life{--c1:#12a779;--c2:#047857;--c3:#0b5f66;--hi:rgba(190,255,226,.55);--sh:2,40,34}
.quiz{--c1:#f0569f;--c2:#cf2670;--c3:#8a2fdc;--hi:rgba(255,214,235,.60);--sh:74,6,60}
.fortune{--c1:#6a6cf5;--c2:#372ba8;--c3:#a8560f;--hi:rgba(206,206,255,.45);--sh:16,10,62}
.game{--c1:#ff8a4c;--c2:#e5461f;--c3:#d11a48;--hi:rgba(255,232,196,.60);--sh:84,14,10}
.tool{--c1:#21a5e6;--c2:#0369a1;--c3:#3d5166;--hi:rgba(200,240,255,.55);--sh:4,34,58}
svg{display:block;position:absolute}
'''
def life():
    # 뒤: 2027년 1월 달력(25일에 동그라미), 앞: 결과 카드 바탕(글은 페이지의 HTML), 동전
    h='<div class="k bk" style="left:204px;top:22px;width:256px;height:236px;transform:rotate(7deg)"><div style="height:52px;background:linear-gradient(#ff7468,#e4483f);color:#fff;font:800 27px/52px inherit;font-family:inherit;padding:0 20px;letter-spacing:.02em;display:flex;justify-content:space-between"><b>2027</b><b>1</b></div>'
    h+='<div style="display:grid;grid-template-columns:repeat(7,1fr);padding:9px 10px;font-weight:700;font-size:18px;line-height:27px;text-align:center;color:#3b4149">'
    for w in calendar.Calendar(6).monthdayscalendar(2027,1):
        for i,d in enumerate(w):
            c='#e4483f' if i==0 or d==1 else '#3b4149'
            h+=f'<span style="color:{c}">{d or ""}</span>' if d!=25 else '<span style="background:#047857;color:#fff;border-radius:14px;width:28px;margin:auto">25</span>'
    h+='</div></div>'
    # 계산기
    keys=''.join(f'<rect x="{22+(i%4)*41}" y="{92+(i//4)*38}" width="33" height="29" rx="8" fill="{"#ffb545" if i%4==3 else "#eef3f2"}"/><rect x="{22+(i%4)*41}" y="{116+(i//4)*38}" width="33" height="5" rx="2.5" fill="#000" opacity=".12"/>' for i in range(16))
    h+='<div class="k bk" style="left:26px;top:36px;width:200px;height:260px;background:linear-gradient(160deg,#2c4a48,#142a2a);transform:rotate(-9deg)"><svg width="200" height="260"><rect x="20" y="20" width="160" height="54" rx="10" fill="#c9efd8"/><rect x="20" y="20" width="160" height="8" rx="4" fill="#000" opacity=".10"/><text x="168" y="60" text-anchor="end" font-size="35" font-weight="800" fill="#0d3b2c" font-family="Pretendard Variable">40,000,000</text>'.replace('font-size="35"','font-size="24"')+keys+'</svg></div>'
    h+='<div class="k" style="left:32px;top:210px;width:416px;height:258px"></div>'
    def coin(x,y,r,t=1):
        s=f'<g transform="translate({x} {y})">'
        for k in range(t): s+=f'<ellipse cx="0" cy="{-k*15+13}" rx="{r}" ry="{r*.42}" fill="#b26c08"/><ellipse cx="0" cy="{-k*15}" rx="{r}" ry="{r*.42}" fill="url(#cg)" stroke="#fff0b8" stroke-width="1.6"/><ellipse cx="0" cy="{-k*15}" rx="{r*.76}" ry="{r*.30}" fill="none" stroke="#c98411" stroke-width="2"/>'
        return s+'</g>'
    h+='<svg width="480" height="528"><defs><linearGradient id="cg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe483"/><stop offset="1" stop-color="#f3a51d"/></linearGradient><filter id="cs"><feDropShadow dx="0" dy="10" stdDeviation="8" flood-color="#022822" flood-opacity=".5"/></filter></defs>'
    h+='<g filter="url(#cs)">'+coin(376,496,42,2)+coin(438,503,34,1)+'</g>'
    h+='<g filter="url(#cs)" transform="translate(306 484) rotate(-12) scale(.86)"><circle r="39" cx="5" cy="3" fill="#b26c08"/><circle r="39" fill="url(#cg)" stroke="#fff0b8" stroke-width="2"/><circle r="30" fill="none" stroke="#c98411" stroke-width="2.5"/><path d="M-15 -14l7 28 8-24 8 24 7-28M-19 -4h38M-19 4h38" fill="none" stroke="#9a5b04" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/></g></svg>'
    return h
def quiz():
    h='<div class="k bk" style="left:150px;top:28px;width:300px;height:226px;transform:rotate(8deg);padding:22px 24px"><i style="display:block;height:10px;border-radius:5px;background:linear-gradient(90deg,#d02670 64%,#f3dbe7 64%)"></i><i style="display:block;width:218px;height:15px;border-radius:8px;background:#444a57;margin-top:18px"></i><i style="display:block;width:150px;height:15px;border-radius:8px;background:#c5c9d2;margin-top:10px"></i>'
    h+='<svg width="252" height="60" style="left:24px;top:102px">'
    for x,r,c in((24,23,'#868e96'),(80,19,'#a0a8b0'),(127,15,'#b8bec4'),(173,19,'#dc7aa8')): h+=f'<circle cx="{x}" cy="30" r="{r-2.5}" fill="#fff" stroke="{c}" stroke-width="5"/>'
    h+='<circle cx="228" cy="30" r="23" fill="#d02670"/><path d="M218 30l7.500 8 14-16" fill="none" stroke="#fff" stroke-width="5.500" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
    h+='<div class="k bk" style="left:26px;top:58px;width:190px;height:230px;transform:rotate(-10deg);background:linear-gradient(160deg,#9b5bf2,#5b2bb8)"><svg width="190" height="230"><path d="M95 118C60 92 52 76 52 62a21 21 0 0 1 43-7 21 21 0 0 1 43 7c0 14-8 30-43 56z" fill="#fff" opacity=".95"/><path d="M95 118C60 92 52 76 52 62a21 21 0 0 1 20-21c-10 24 0 52 23 77z" fill="#e9d9ff"/></svg></div>'
    h+='<div class="k" style="left:32px;top:204px;width:416px;height:288px"><div style="height:112px;background:linear-gradient(120deg,#e0408f,#9333ea);color:#fff;font-weight:800;font-size:78px;line-height:110px;letter-spacing:.05em;padding-left:28px;box-shadow:inset 0 2px 0 rgba(255,255,255,.35)">INFP</div>'
    y=126
    for a,b,p in(('E','I',61),('S','N',75),('T','F',57),('J','P',64)):
        h+=f'<div style="position:absolute;left:28px;right:28px;top:{y}px;height:32px;display:flex;align-items:center;gap:16px;font-weight:800;font-size:27px;line-height:32px"><span style="width:22px;text-align:center;color:#a4a9b5">{a}</span><i style="flex:1;height:14px;border-radius:7px;background:#f6dce9;position:relative;box-shadow:inset 0 2px 3px rgba(120,10,70,.16)"><i style="position:absolute;right:0;top:0;bottom:0;width:{p}%;border-radius:7px;background:linear-gradient(90deg,#9333ea,#e0408f)"></i><i style="position:absolute;right:calc({p}% - 13px);top:-6px;width:26px;height:26px;border-radius:50%;background:#fff;border:6px solid #a531cf;box-shadow:0 3px 6px rgba(74,6,60,.35)"></i></i><span style="width:24px;text-align:center;color:#c01f69">{b}</span></div>'
        y+=38
    return h+'</div>'
def fortune():
    st=''
    import random; random.seed(7)
    for i in range(46):
        x,y=random.random()*480,random.random()*330; r=random.choice([1.2,1.6,2.2]); st+=f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity="{random.choice([.5,.75,.95])}"/>'
    for x,y,s in((56,84,17),(436,196,14),(250,40,11)): st+=f'<path transform="translate({x} {y}) scale({s/10})" d="M0-10C1-2 2-1 10 0 2 1 1 2 0 10-1 2-2 1-10 0-2-1-1-2 0-10z" fill="#ffe9a8"/>'
    h=f'<svg width="480" height="528">{st}<defs><radialGradient id="mh"><stop offset="0" stop-color="#ffe7a0" stop-opacity=".5"/><stop offset="1" stop-color="#ffe7a0" stop-opacity="0"/></radialGradient><radialGradient id="mg" cx=".35" cy=".3"><stop offset="0" stop-color="#fffdf0"/><stop offset="1" stop-color="#ffd877"/></radialGradient></defs><circle cx="392" cy="92" r="120" fill="url(#mh)"/><path d="M414 40a56 56 0 1 0 28 86 46 46 0 0 1-28-86z" fill="url(#mg)"/></svg>'
    for n,x,y,a in((None,46,70,-13),(17,222,64,9),(19,136,46,-2)):
        h+=f'<div class="k bk" data-card="{"back" if n is None else n}" style="left:{x}px;top:{y}px;width:172px;height:289px;border-radius:13px;transform:rotate({a}deg)"></div>'
    P=[('甲','#2f9e44'),('辛','#7d858d'),('庚','#7d858d'),('丙','#e03131')],[('午','#e03131'),('未','#b98500'),('子','#1971c2'),('午','#e03131')]
    h+='<div class="k" style="left:26px;top:268px;width:428px;height:224px;padding:14px;display:grid;grid-template-columns:repeat(4,1fr);gap:9px;background:linear-gradient(#fff,#f1effb)">'
    for row in P:
        for c,k in row: h+=f'<div style="display:grid;place-items:center;border-radius:15px;background:linear-gradient(160deg,color-mix(in srgb,{k} 82%,#fff),{k} 60%);color:#fff;font:700 62px/1 \'Noto Serif CJK KR\',\'Noto Serif KR\',serif;box-shadow:inset 0 2px 0 rgba(255,255,255,.4),inset 0 -4px 0 rgba(0,0,0,.16);text-shadow:0 2px 3px rgba(0,0,0,.25)">{c}</div>'
    h+='</div>'
    return h
def game():
    def sc(n,x,y,w,h,a,pos,cls='k bk',z=1.0): return f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({a}deg);border:7px solid #fff;background:url({G}{n}.webp) {pos}/{z*100}% auto #fff"></div>'
    return sc('ice-breaker',26,40,238,230,-9,'50% 25%',z=1.35)+sc('penguin-parade',220,34,236,232,8,'50% 40%',z=1.3)+sc('whack-a-mole',30,212,420,284,0,'50% 55%','k')
def tool():
    mono="font-family:'DejaVu Sans Mono',monospace"
    h=f'<div class="k bk" style="left:240px;top:34px;width:204px;height:204px;transform:rotate(9deg)"><svg width="168" height="168" viewBox="0 0 25 25" style="left:18px;top:18px" shape-rendering="crispEdges"><path d="{qr}" fill="#0b2a3d"/></svg></div>'
    h+='<div class="k bk" style="left:28px;top:36px;width:226px;height:218px;transform:rotate(-8deg);padding:14px"><div style="height:112px;border-radius:12px;background:linear-gradient(transparent,#000),linear-gradient(90deg,#fff,#0369a1)"></div><i style="position:absolute;left:142px;top:36px;width:28px;height:28px;border-radius:50%;border:5px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.5);background:#2d7ba9"></i><i style="display:block;height:16px;border-radius:8px;margin-top:14px;background:linear-gradient(90deg,#f00,#ff0,#0f0,#0ff,#00f,#f0f,#f00)"></i><i style="position:absolute;left:122px;top:135px;width:26px;height:26px;border-radius:50%;background:#0369a1;border:5px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.45)"></i></div>'
    h+=f'<div class="k" style="left:32px;top:214px;width:416px;height:282px;background:linear-gradient(170deg,#13283a,#0b1a28);color:#d7e6f2;{mono};font-weight:700;font-size:28px;line-height:42px;box-shadow:inset 0 1.5px 0 rgba(255,255,255,.28),0 3px 6px rgba(4,34,58,.3),0 26px 44px -10px rgba(4,34,58,.75)"><div style="height:42px;background:rgba(255,255,255,.08);display:flex;align-items:center;gap:10px;padding:0 20px"><i style="width:14px;height:14px;border-radius:50%;background:#ff6b5f"></i><i style="width:14px;height:14px;border-radius:50%;background:#ffc53d"></i><i style="width:14px;height:14px;border-radius:50%;background:#3ccf6e"></i></div><div style="padding:12px 22px;white-space:pre">'
    A='<b style="color:#4cc3ff">';T='<b style="color:#6f8aa0">'
    v=lambda c,x:f'<b style="color:{c}">{x}</b>'
    ar=v('#6f8aa0','▾')
    L=[f'{ar} {v("#6f8aa0","{3}")}',f'  {v("#5fcaff","id")}: {v("#ffc46b","7")}',f'  {v("#5fcaff","ok")}: {v("#ff9ad0","true")}',f'{ar} {v("#5fcaff","tags")} {v("#6f8aa0","[2]")}',f'    {v("#7fe3a0","&quot;a&quot;")}, {v("#7fe3a0","&quot;b&quot;")}']
    h+='\n'.join(L)+'</div></div>'
    return h
o='<!doctype html><meta charset=utf-8><link rel=stylesheet href="file:///home/fortae/winteri/winteri-intro/fonts/pretendard/pretendardvariable-dynamic-subset.css"><style>'+css[css.index('*{box'):]+'</style>'
for n,f in(('life',life),('quiz',quiz),('fortune',fortune),('game',game),('tool',tool)): o+=f'<div class="s {n}" id="{n}"><i class="fl"></i>{f()}</div>'
o+='<script src="file:///home/fortae/winteri/winteri-fortune/tarot/tarot-art.js"></script><script>for(const e of document.querySelectorAll("[data-card]")){const s=e.dataset.card==="back"?TAROT_ART.back():TAROT_ART.face(+e.dataset.card);e.innerHTML=typeof s==="string"?s:s.outerHTML;const v=e.querySelector("svg");v.setAttribute("width",172);v.setAttribute("height",289)}</script>'
open(D+'scene.html','w').write(o)
