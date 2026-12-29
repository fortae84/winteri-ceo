  const TF = Math.tan(14 * Math.PI / 180), PI = Math.PI, NEAR = 1, FAR = 40;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t;
  const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2), out3 = (t) => 1 - Math.pow(1 - t, 3);
  const unit = (v) => { const l = Math.hypot(v[0], v[1], v[2]); return [v[0] / l, v[1] / l, v[2] / l]; };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const SUN = unit([-.62, .34, 1.02]), SX = unit(cross([0, 1, 0], SUN)), SY = cross(SUN, SX), SR = 4.6;

  const LIB = `
float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
uniform highp sampler2D shm; uniform vec3 sx,sy,sun; uniform float srr;
float shade(vec3 P,float bias){
  vec3 c=vec3(dot(P,sx),dot(P,sy),dot(P,sun))/srr*.5+.5; if(c.x<0.||c.y<0.||c.x>1.||c.y>1.) return 1.;
  float a=h2(gl_FragCoord.xy)*6.2832, d=0., n=0.;
  for(int i=0;i<8;i++){ float r=sqrt((float(i)+.5)/8.)*.016, t=a+float(i)*2.39996; float z=texture(shm,c.xy+r*vec2(cos(t),sin(t))).r; float w=(1.-z)-c.z; if(w>bias){ d+=w; n+=1.; } }
  if(n<.5) return 1.; float w=clamp(d/n*.16,.0016,.022), s=0.;
  for(int i=0;i<14;i++){ float r=sqrt((float(i)+.5)/14.)*w, t=a+float(i)*2.39996; s+=step((1.-texture(shm,c.xy+r*vec2(cos(t),sin(t))).r)-c.z,bias); }
  return s/14.; }`;
  const VS_F = `#version 300 es
precision highp float; in vec2 p; out vec2 q; void main(){ q=p; gl_Position=vec4(p,0.,1.); }`;
  // 멍석과 마당 — 짚을 날줄에 엮은 코(한 줄에 비스듬한 가닥), 두른 테두리, 다진 흙
  const FS_F = `#version 300 es
precision highp float; in vec2 q; out vec4 o; uniform vec3 eye,fw,rt,up; uniform vec2 asp; uniform vec3 sa[4],sb[4]; uniform float plain; ${LIB}
const vec2 M=vec2(3.75,3.0);
float wv(vec2 p,out float id,out float fb){
  vec2 e=abs(p)-M+.17; bool rim=max(e.x,e.y)>0.; vec2 g=p; if(rim&&e.x>e.y) g=p.yx;
  float rh=rim?.17:.108, ln=rim?.20:.34; float ry=rim?((e.x>e.y?e.x:e.y)/rh):(g.y/rh), row=floor(ry), fy=fract(ry)-.5;
  float s=rim?1.:(mod(row,2.)*2.-1.), ux=g.x/ln+fy*(rim?.8:.62)*s+mod(row,2.)*.5+(h2(vec2(row,3.))-.5)*.5, cx=floor(ux), fx=fract(ux)-.5; id=h2(vec2(cx,row)+7.);
  float a=fx*(rim?.9:.55)*s+fy; fb=ns(vec2(fx*2.6+id*31.,a*13.+id*57.))*.6+ns(vec2(fx*5.+id*11.,a*29.+id*23.))*.4;
  float hh=sqrt(max(0.,1.-3.4*fy*fy))*(1.-pow(abs(fx)*2.,5.)*.6); return hh+(fb-.5)*.30; }
void main(){
  vec3 d=fw+rt*q.x*asp.x+up*q.y*asp.y; if(d.z>-.02){ o=vec4(.20,.165,.13,1.); return; }
  vec3 P=eye-d*(eye.z/d.z); vec2 p=P.xy; float px=length(fwidth(p));
  vec2 e=abs(p+(ns(p*2.3)-.5)*.05)-M; float ed=max(e.x,e.y); vec3 c,n=vec3(0,0,1); float cav=1.;
  if(ed<0.){
    float id,fb,i2,f2; float h=wv(p,id,fb), E=.011+px*.4; float hx=wv(p+vec2(E,0),i2,f2)-h, hy=wv(p+vec2(0,E),i2,f2)-h;
    float k=.026*smoothstep(.09,.012,px); n=normalize(vec3(-vec2(hx,hy)/E*k,1.));
    float big=ns(p*.9+4.)*.6+ns(p*2.7)*.4;
    c=mix(vec3(.545,.43,.265),vec3(.70,.585,.385),clamp(id*.62+fb*.45,0.,1.)); c*=.86+.26*big; c=mix(c,vec3(.52,.42,.22),.35*step(.9,id));
    cav=mix(.80,mix(.46,1.,smoothstep(.0,.6,h)),smoothstep(.10,.014,px));
  } else {
    float g=ns(p*1.3)*.5+ns(p*5.)*.3+ns(p*23.)*.2; c=mix(vec3(.27,.205,.15),vec3(.40,.315,.235),g); c*=.94+.12*h2(floor(p*60.)); cav=mix(.42,1.,smoothstep(.0,.30,ed));
  }
  float ao=1.; for(int i=0;i<4;i++){ vec3 ab=sb[i]-sa[i]; float t=clamp(dot(P-sa[i],ab)/dot(ab,ab),0.,1.); float r=length(P-sa[i]-ab*t); ao*=1.-.62*exp(-max(r-.13,0.)*8.5); }
  float sh=plain>.5?1.:shade(P,.0045); float df=max(dot(n,sun),0.)/sun.z;
  c*=cav*(vec3(.46,.47,.52)*ao+vec3(.80,.73,.60)*df*sh*mix(1.,ao,.35));
  vec2 v=q*vec2(.78,.8); c*=1.-.30*smoothstep(.45,1.35,dot(v,v)); c=pow(c,vec3(.92)); o=vec4(c,1.); }`;
  const VS_S = `#version 300 es
precision highp float; layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in float aK;
uniform mat3 R; uniform vec3 T,eye,fw,rt,up; uniform vec2 asp,nf; out vec3 L,N,W; flat out float K;
void main(){ L=aP; K=aK; N=R*aN; W=R*aP+T; vec3 v=W-eye; float z=dot(v,fw); gl_Position=vec4(dot(v,rt)/asp.x,dot(v,up)/asp.y,z*nf.x+nf.y,z); }`;
  // 가락 — 배: 켠 나무의 밝은 결 / 등: 껍질을 벗겨 그을린 둥근 면에 새긴 × 셋 / 마구리: 반달꼴 나이테
  const FS_S = `#version 300 es
precision highp float; in vec3 L,N,W; flat in float K; out vec4 o; uniform vec3 eye; uniform float seed,plain; ${LIB}
void main(){
  vec3 n=normalize(N), v=normalize(eye-W); float z=L.z-${BZ.toFixed(4)}, r=${RM.toFixed(4)}-${(RM - RE).toFixed(4)}*L.y*L.y; vec3 c; float gl=.10, cut=0.;
  float px=length(fwidth(L));
  if(K<.5){
    float w=(ns(vec2(L.y*1.3+seed*9.,seed*5.))-.5)*.16+(ns(vec2(L.y*3.1,L.x*4.+seed*3.))-.5)*.05, x=L.x+w;
    float g=ns(vec2(x*46.+seed*20.,L.y*1.7))*.55+ns(vec2(x*120.,L.y*3.+seed*8.))*.45, line=smoothstep(.55,.92,sin(x*(64.+14.*seed)+seed*30.+sin(L.y*1.1+seed*4.)*1.4)*.5+.5);
    c=mix(vec3(.93,.80,.585),vec3(.83,.665,.44),g*.75); c=mix(c,vec3(.70,.51,.31),line*.40); c=mix(c,vec3(.62,.42,.24),.55*exp(-pow((x-.015)*46.,2.)));
    float ed=(r-abs(L.x)); c*=mix(.70,1.,smoothstep(.0,.026,ed))*mix(.80,1.,smoothstep(.0,.035,1.-abs(L.y))); gl=.16;
  } else if(K<1.5){
    float a=atan(L.x,-z), u=a*r; float g=ns(vec2(u*30.+seed*17.,L.y*2.2+seed*5.))*.5+ns(vec2(u*85.,L.y*6.+seed*9.))*.5;
    c=mix(vec3(.235,.125,.066),vec3(.49,.285,.155),g); c*=.80+.42*ns(vec2(u*7.+seed*4.,L.y*2.6+seed*13.)); c=mix(c,vec3(.17,.085,.045),.55*smoothstep(.66,.80,ns(vec2(u*22.+3.,L.y*1.3+seed*21.))));
    float m=9.; vec2 dn=vec2(0.); for(int i=-1;i<=1;i++){ vec2 p=vec2(u,L.y-float(i)*.46); float b=step(max(abs(p.x),abs(p.y)),.155); float d1=abs(p.x*.80-p.y*.60), d2=abs(p.x*.80+p.y*.60); float dd=min(d1,d2)+(1.-b)*9.; if(dd<m){ m=dd; dn=d1<d2?vec2(.80,-.60)*sign(p.x*.80-p.y*.60):vec2(.80,.60)*sign(p.x*.80+p.y*.60);} }
    cut=1.-smoothstep(.022,.022+max(px,.006),m); c=mix(c,vec3(.93,.77,.52)*(.72+.34*g),cut); c*=1.-.55*smoothstep(.022,.026,m)*(1.-smoothstep(.026,.046,m));
    vec3 t=normalize(cross(n,vec3(n.y,-n.x,.3))); n=normalize(n+cut*.25*t*dn.x*smoothstep(.004,.02,m)); gl=mix(.34,.05,cut);
  } else {
    float q=length(vec2(L.x,z)); c=mix(vec3(.92,.76,.52),vec3(.70,.50,.30),smoothstep(.35,.9,sin(q*165.+seed*9.+ns(vec2(L.x,z)*14.)*2.4)*.5+.5)*.7); c*=mix(.50,1.,smoothstep(.0,.03,r-q)); c*=.9+.2*ns(vec2(L.x,z)*60.); gl=.05;
  }
  float nl=dot(n,sun), sh=plain>.5?1.:shade(W+n*.018,.004); float df=max(nl,0.)*min(1.,sh);
  float lo=mix(.50,1.,smoothstep(.0,.42,W.z+n.z*.16)); vec3 am=mix(vec3(.38,.31,.23),vec3(.56,.57,.62),n.z*.5+.5)*lo;
  vec3 hv=normalize(sun+v); float sp=pow(max(dot(n,hv),0.),34.)*gl*sh, fr=pow(1.-max(dot(n,v),0.),4.)*.10;
  c=c*(am+vec3(.86,.78,.66)*df)+vec3(1.,.93,.80)*sp+fr*vec3(.6,.6,.62)*lo; c=pow(c,vec3(.92)); o=vec4(c,1.); }`;
  const VS_D = `#version 300 es
precision highp float; layout(location=0) in vec3 aP; uniform mat3 R; uniform vec3 T,sx,sy,sun; uniform float srr;
void main(){ vec3 P=R*aP+T; gl_Position=vec4(dot(P,sx)/srr,dot(P,sy)/srr,-dot(P,sun)/srr,1.); }`;
  const FS_D = `#version 300 es
precision highp float; void main(){}`;

  // 가락의 모양 — 길이 방향으로 자리마다 반달꼴 단면을 잇는다. 배와 등이 만나는 모서리와 마구리 둘레는 살짝 죽인다
  const buildMesh = () => {
    const v = [], ix = [], NY = 18, NA = 20, B = .012, put = (x, y, z, a, b, c, k) => v.push([x, y, z, a, b, c, k]) - 1;
    const ys = []; for (let i = 0; i <= NY; i++) ys.push(-1 + 2 * i / NY); ys[0] = -1 + B; ys[NY] = 1 - B;
    const slope = (y) => 2 * (RM - RE) * y;                                     // 가운데가 볼록해 겉면이 끝으로 갈수록 기운다
    // 등
    let base = v.length;
    ys.forEach((y) => { const r = radius(y); for (let j = 0; j <= NA; j++) { const t = PI + PI * j / NA, x = Math.cos(t), z = Math.sin(t), q = unit([x, slope(y), z]); put(x * r, y, BZ - B + z * (r - B), q[0], q[1], q[2], 1); } });
    for (let i = 0; i < NY; i++) for (let j = 0; j < NA; j++) { const a = base + i * (NA + 1) + j, b = a + NA + 1; ix.push(a, b, a + 1, a + 1, b, b + 1); }
    // 모서리 죽인 자리(등 쪽 결)
    [-1, 1].forEach((s) => { const k = v.length; ys.forEach((y) => { const r = radius(y); put(s * r, y, BZ - B, s, 0, 0, 1); put(s * (r - B), y, BZ, s * .5, 0, .87, 0); }); for (let i = 0; i < NY; i++) { const a = k + i * 2; if (s > 0) ix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); else ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } });
    // 배
    base = v.length; ys.forEach((y) => { const r = radius(y) - B; put(-r, y, BZ, 0, 0, 1, 0); put(0, y, BZ, 0, 0, 1, 0); put(r, y, BZ, 0, 0, 1, 0); });
    for (let i = 0; i < NY; i++) for (let j = 0; j < 2; j++) { const a = base + i * 3 + j, b = a + 3; ix.push(a, a + 1, b, a + 1, b + 1, b); }
    // 마구리
    [-1, 1].forEach((s) => {
      const r = RE, ring = []; for (let j = 0; j <= NA; j++) { const t = PI + PI * j / NA; ring.push([Math.cos(t), Math.sin(t)]); }
      const edge = ring.map(([x, z]) => [[x * r, s * (1 - B), BZ - B + z * (r - B)], [x * (r - B), s, BZ - B + z * (r - 2 * B)], [x, z]]);
      edge.push([[r - B, s * (1 - B), BZ], [r - 2 * B, s, BZ - B], [0, 1]], [[-r + B, s * (1 - B), BZ], [-r + 2 * B, s, BZ - B], [0, 1]]);
      const k = v.length, n = edge.length; edge.forEach(([p, q, d]) => { const w = unit([d[0], s, d[1]]); put(p[0], p[1], p[2], w[0], w[1], w[2], 2); put(q[0], q[1], q[2], w[0], w[1], w[2], 2); });
      for (let j = 0; j < n; j++) { const a = k + j * 2, b = k + ((j + 1) % n) * 2; ix.push(a, b, a + 1, a + 1, b, b + 1); }
      const c = put(0, s, BZ - .07, 0, s, 0, 2), m = v.length; edge.forEach(([, q]) => put(q[0], q[1], q[2], 0, s, 0, 2)); for (let j = 0; j < n; j++) ix.push(c, m + j, m + (j + 1) % n);
    });
    return { v: new Float32Array(v.flat()), ix: new Uint16Array(ix) };
  };

  // ---------- 놓인 자세 ----------
  // 던지지 않고 놓을 때의 자리 넷(x, y, 길이축의 각도) — 배가 위든 등이 위든 서로 닿지 않는다
  const LAY = [[[-1.35, .35, 20], [-.45, -.1, -8], [.62, .3, 30], [1.72, -.25, -8]], [[-1.35, -.44, 32], [1.58, -.42, 10], [.14, -.44, 79], [-.26, .45, -75]], [[-1.5, .1, 6], [-.55, -.1, 26], [.75, .55, -64], [.8, -.6, -48]]];
  const rest = (x, y, deg, up) => { const a = deg * PI / 360; return { p: [x, y, up ? RM - BZ : BZ], q: up ? [Math.cos(a), 0, 0, Math.sin(a)] : qmul([Math.cos(a), 0, 0, Math.sin(a)], [0, 0, 1, 0]) }; };
  const layFor = (bits, k) => LAY[k % LAY.length].map(([x, y, d], i) => rest(x, y, d, bits[i]));
  const IDLE = () => [0, 1, 2, 3].map((i) => rest((i - 1.5) * .72, Math.abs(i - 1.5) * -.10 + .1, (1.5 - i) * 9, i % 2 === 0));
  const HOLD = [0, 1, 2, 3].map((i) => ({ p: [0, (i & 1 ? .3 : -.3), (i & 2 ? .3 : -.3)], q: qn([1, 0, 0, i & 2 ? 1.05 : .95]) }));   // 손에 모아 쥔 모양
  const PERM = []; (function go(a, l) { if (!l.length) { PERM.push(a); return; } l.forEach((x, i) => go(a.concat(x), l.filter((_, j) => j !== i))); })([], [0, 1, 2, 3]);
  const slerp = (a, b, t) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (d < 0) { d = -d; s = -1; } let x = 1 - t, y = t; if (d < .9995) { const h = Math.acos(d), i = 1 / Math.sin(h); x = Math.sin((1 - t) * h) * i; y = Math.sin(t * h) * i; } return qn([a[0] * x + b[0] * y * s, a[1] * x + b[1] * y * s, a[2] * x + b[2] * y * s, a[3] * x + b[3] * y * s]); };
  // 옮기는 길 — 들어 올리면서 모은다. 길마다 [더 뜨는 높이, 뜨는 때의 어긋남]
  const along = (a, b, u, w) => { const v = clamp(u * (1 + w[1]) - w[1] * w[2], 0, 1), e = ease(v), rise = b.p[2] > a.p[2] + .2; return { p: [mix(a.p[0], b.p[0], e), mix(a.p[1], b.p[1], e), mix(a.p[2], b.p[2], rise ? out3(v) : ease(Math.max(0, v * 1.25 - .25))) + Math.sin(PI * v) * w[0]], q: slerp(a.q, b.q, e) }; };
  const ZT = [0, 0, 0, 1];                                                      // 길이축을 뒤집는 반 바퀴 — 모양이 같은 자세
  const WAYS = [[0, 0, 0], [.35, 0, 0], [0, .5, 0], [.3, .5, .3], [.5, .9, .3], [.7, .3, .6], [1, 1, .5], [.6, 1.6, 0], [1.3, 1.4, .3], [.9, 2.2, .5], [1.5, .6, 0], [.4, 2.6, .3], [1.4, 3.4, 0], [1.4, 3.4, .5], [2.2, 4, .3], [2.4, 1.2, .3]];
  // 가락 넷을 어느 자리로 보낼지: 가까운 짝부터 보며, 가는 길에 서로 뚫지 않는 것을 고른다. 생김새가 같은 물건이라 어느 가락이 어느 자리로 가든 된다
  const match = (from, to, lift) => {
    const cost = PERM.map((p) => [p.reduce((s, j, i) => s + (from[i].p[0] - to[j].p[0]) ** 2 + (from[i].p[1] - to[j].p[1]) ** 2, 0), p]).sort((a, b) => a[0] - b[0]);
    let best = null, bg = -9; const m = [[], [], [], []];
    for (const w of WAYS) for (const [, p] of cost) {
      const t = p.map((j, i) => { const a = to[j], q2 = qmul(a.q, ZT), d = (q) => Math.abs(q[0] * from[i].q[0] + q[1] * from[i].q[1] + q[2] * from[i].q[2] + q[3] * from[i].q[3]), z = d(q2) > d(a.q), up = to.filter((b) => b.p[2] > a.p[2] + .01 || (Math.abs(b.p[2] - a.p[2]) <= .01 && b.p[1] < a.p[1])).length; return { p: a.p, q: z ? q2 : a.q, z, j, w: [lift + w[0] * (4 - up) / 4, w[1], w[2] ? (up * w[2] * 2) % 1.01 : up / 3] }; });
      let g = 9; for (let s = 1; s < 24 && g > bg; s++) { const x = t.map((b, i) => { const y = along(from[i], b, s / 24, b.w); qmat(y.q, m[i]); return y; }); for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) g = Math.min(g, gapOf(x[i].p, m[i], x[j].p, m[j])); }
      if (g > bg) { bg = g; best = t; } if (bg > .012) return { t: best, gap: bg };
    }
    return { t: best, gap: bg };
  };

  const make = (cv, hooks) => {
    let gl = null;
    try { gl = cv.getContext("webgl2", { antialias: true, alpha: false, depth: true, stencil: false, powerPreference: "low-power" }); } catch (e) { gl = null; }
    if (!gl || gl.isContextLost()) return null;
    const prog = (a, b) => {
      const g = gl.createProgram();
      for (const [t, s] of [[gl.VERTEX_SHADER, a], [gl.FRAGMENT_SHADER, b]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x) || "shader"); gl.attachShader(g, x); }
      gl.linkProgram(g); if (!gl.getProgramParameter(g, gl.LINK_STATUS)) throw new Error("link");
      const u = {}; for (let i = 0, k = gl.getProgramParameter(g, gl.ACTIVE_UNIFORMS); i < k; i++) { const nm = gl.getActiveUniform(g, i).name; u[nm.replace("[0]", "")] = gl.getUniformLocation(g, nm); }
      return { g, u };
    };
    let pF, pS, pD, vF, vS, cnt, shm, fb; const SM = 1024;
    try {
      pF = prog(VS_F, FS_F); pS = prog(VS_S, FS_S); pD = prog(VS_D, FS_D);
      vF = gl.createVertexArray(); gl.bindVertexArray(vF); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      const lp = gl.getAttribLocation(pF.g, "p"); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 0, 0);
      const m = buildMesh(); cnt = m.ix.length; vS = gl.createVertexArray(); gl.bindVertexArray(vS); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, m.v, gl.STATIC_DRAW);
      [[0, 3, 0], [1, 3, 12], [2, 1, 24]].forEach(([i, n, o]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 28, o); });
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.ix, gl.STATIC_DRAW); gl.bindVertexArray(null);
      shm = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, shm); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SM, SM);
      [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(([k, v]) => gl.texParameteri(gl.TEXTURE_2D, k, v));
      fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shm, 0); gl.drawBuffers([gl.NONE]);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error("fbo"); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      if (gl.getError()) throw new Error("gl");
    } catch (e) { return null; }

    let W = 300, H = 240, dead = false, raf = 0, last = 0, clock = 0, seen = true, dirty = true;
    // 가락 넷: 자세(p, q)와 나뭇결(g). j 는 이번 던지기의 몇째 가락(bits 의 자리)인지
    const V = IDLE().map((a, i) => ({ p: a.p, q: a.q, g: [.13, .41, .68, .93][i], j: i, m: [] }));
    let act = null, phase = "idle", lastGap = 9;
    const still = () => hooks.still();

    // ---------- 눈 ----------
    const cam = { x: 0, y: 0, z: 0, d: 14, yaw: 0, pit: .98 }, aim = Object.assign({}, cam); let uy = 0, up = 0, by = 0, camOn = false;   // by: 멈춘 뒤 가락이 가장 크게 보이는 쪽으로 살짝 도는 각도, uy·up: 사람이 끌어 돌린 만큼
    const basis = (c) => { const cp = Math.cos(c.pit), sp = Math.sin(c.pit), sy = Math.sin(c.yaw), cy = Math.cos(c.yaw), fw = [sy * cp, cy * cp, -sp], rt = [cy, -sy, 0]; return { eye: [c.x - fw[0] * c.d, c.y - fw[1] * c.d, c.z - fw[2] * c.d], fw, rt, up: cross(rt, fw) }; };
    const project = (B, p, w, h) => { const v = [p[0] - B.eye[0], p[1] - B.eye[1], p[2] - B.eye[2]], z = v[0] * B.fw[0] + v[1] * B.fw[1] + v[2] * B.fw[2], k = h / 2 / TF / z; return [w / 2 + (v[0] * B.rt[0] + v[1] * B.rt[1]) * k, h / 2 - (v[0] * B.up[0] + v[1] * B.up[1] + v[2] * B.up[2]) * k, k]; };
    // 점들이 여백 안에 꼭 들어오게 눈을 물린다
    const frameTo = (c, pts, w, h, pad, dMin) => {
      c.d = c.d || 12;
      for (let i = 0; i < 14; i++) {
        const B = basis(c); let a = 1e9, b = -1e9, s = 1e9, t = -1e9; for (const p of pts) { const q = project(B, p, w, h); a = Math.min(a, q[0]); b = Math.max(b, q[0]); s = Math.min(s, q[1]); t = Math.max(t, q[1]); }
        const f = Math.max((b - a) / (w - pad[1] - pad[3]), (t - s) / (h - pad[0] - pad[2])), k = h / 2 / TF / c.d, ox = (a + b) / 2 - (pad[3] + (w - pad[1] - pad[3]) / 2), oy = (s + t) / 2 - (pad[0] + (h - pad[0] - pad[2]) / 2), dy = -oy / k / Math.sin(c.pit);
        c.x += ox / k * Math.cos(c.yaw) + dy * Math.sin(c.yaw); c.y += -ox / k * Math.sin(c.yaw) + dy * Math.cos(c.yaw); c.d = Math.max(dMin, c.d * (1 + (f - 1) * .9));
      }
      return c;
    };
    const ends = (list) => { const o = []; for (const s of list) { const m = qmat(s.q, []); for (const y of [-1, 0, 1]) for (const [x, z] of [[-RM, BZ], [RM, BZ], [0, BZ - RM]]) o.push([m[0] * x + m[1] * y + m[2] * z + s.p[0], m[3] * x + m[4] * y + m[5] * z + s.p[1], m[6] * x + m[7] * y + m[8] * z + s.p[2]]); } return o; };
    const FLY = [[-2.5, -1.9, 0], [2.5, -1.9, 0], [-2.3, 1.7, 0], [2.3, 1.7, 0], [-1.2, -.7, 3.2], [1.2, -.7, 3.2]];
    const look = () => {
      aim.z = 0; aim.d = 12;
      if (phase === "fly") { aim.yaw = 0; aim.pit = .96; frameTo(aim, FLY, W, H, [6, 10, 10, 10], 5); }
      else {
        const idle = phase === "idle", pad = idle ? [20, 20, 52, 20] : [56, 12, 42, 12], near = idle ? 8.5 : 6.6, pts = ends(V); aim.pit = clamp((phase === "idle" ? 1.0 : 1.09) + up, .42, 1.5);
        if (by === null) { let best = 1e9; by = 0; for (const a of idle ? [0] : [0, .3, -.3, .6, -.6, .85, -.85]) { const d = frameTo(Object.assign({}, aim, { yaw: a, d: 12 }), pts, W, H, pad, near).d * (1 + Math.abs(a) * .12); if (d < best - .01) { best = d; by = a; } } }
        aim.yaw = by + uy; frameTo(aim, pts, W, H, pad, near); }
      if (!camOn || still()) { Object.assign(cam, aim); camOn = true; }
    };

    // ---------- 움직임 ----------
    const setAll = (list) => list.forEach((a, i) => { V[i].p = a.p; V[i].q = a.q; });
    const NOW = [0, 0, 0];
    const rot = (q, a) => qmul([Math.cos(a / 2), 0, 0, Math.sin(a / 2)], q);
    const start = (a) => { act = a; a.t = 0; wake(); };
    const moveTo = (to, dur, lift, then) => { const from = V.map((v) => ({ p: v.p, q: v.q })), r = match(from, to, lift); lastGap = r.gap; r.t.forEach((b, i) => { V[i].j = b.j; }); start({ k: "move", from, to: r.t, dur, then }); return r.t; };
    const finish = () => { const a = act; act = null; phase = "set"; setAll(a.end); by = null; look(); dirty = true; if (a.done) a.done(); };

    const step = (dt) => {
      let busy = false;
      if (act) {
        const a = act; a.t += dt; busy = true;
        if (a.k === "move") { const u = Math.min(1, a.t / a.dur); setAll(a.from.map((f, i) => along(f, a.to[i], u, a.to[i].w || NOW))); if (u >= 1) { act = null; a.then(); } }
        else if (a.k === "hold") { const u = Math.min(1, a.t / .26), e = ease(u); a.x += (a.gx - a.x) * (1 - Math.exp(-dt * 22)); a.y += (a.gy - a.y) * (1 - Math.exp(-dt * 22)); setAll(a.from.map((f, i) => { const w = along(f, a.to[i], u, a.to[i].w); w.p = [w.p[0] + a.x * e, w.p[1] + a.y * .8 * e, w.p[2] + Math.max(-.35, a.y * .45) * e]; return w; })); busy = u < 1 || Math.abs(a.gx - a.x) + Math.abs(a.gy - a.y) > .004; }
        else if (a.k === "fly") {
          const D = .06, t = (a.t - D) * a.rate;
          if (t < 0) { const e = 1 - (a.t / D) ** 2; setAll(a.at(0).map((w) => ({ p: [w.p[0], w.p[1] - .1 * e, w.p[2] - .33 * e], q: w.q }))); }
          else { while (a.h < a.r.hits.length && a.r.hits[a.h][0] <= t) { const h = a.r.hits[a.h++]; if (hooks.hit) hooks.hit(h[1], h[2]); } const x = t * HZ / REC; if (x >= a.r.n - 1) finish(); else setAll(a.at(x)); }
        }
      }
      const kk = still() ? 1 : 1 - Math.exp(-dt / (turning ? .045 : phase === "fly" ? .12 : .15)); let off = 0;
      for (const k in aim) { const d = aim[k] - cam[k]; off = Math.max(off, Math.abs(d)); cam[k] = off > .004 ? cam[k] + d * kk : aim[k]; }
      if (off > .004) busy = true;
      return busy;
    };
    let turning = false;

    // ---------- 그리기 ----------
    const scene = (list, B, w, h, plain) => {
      list.forEach((s) => { s.m = qmat(s.q, s.m || []); });
      const R9 = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]], nf = [(FAR + NEAR) / (FAR - NEAR), -2 * FAR * NEAR / (FAR - NEAR)], ax = TF * w / h;
      gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, SM, SM); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.useProgram(pD.g); gl.bindVertexArray(vS); gl.uniform3fv(pD.u.sx, SX); gl.uniform3fv(pD.u.sy, SY); gl.uniform3fv(pD.u.sun, SUN); gl.uniform1f(pD.u.srr, SR);
      list.forEach((s) => { gl.uniformMatrix3fv(pD.u.R, false, R9(s.m)); gl.uniform3fv(pD.u.T, s.p); gl.drawElements(gl.TRIANGLES, cnt, gl.UNSIGNED_SHORT, 0); });
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, cv.height - h, w, h); gl.scissor(0, cv.height - h, w, h); gl.enable(gl.SCISSOR_TEST); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.SCISSOR_TEST);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, shm);
      const common = (p) => { gl.uniform3fv(p.u.eye, B.eye); if (p.u.fw) { gl.uniform3fv(p.u.fw, B.fw); gl.uniform3fv(p.u.rt, B.rt); gl.uniform3fv(p.u.up, B.up); gl.uniform2f(p.u.asp, ax, TF); } gl.uniform3fv(p.u.sx, SX); gl.uniform3fv(p.u.sy, SY); gl.uniform3fv(p.u.sun, SUN); gl.uniform1f(p.u.srr, SR); gl.uniform1i(p.u.shm, 0); gl.uniform1f(p.u.plain, plain ? 1 : 0); };
      gl.disable(gl.DEPTH_TEST); gl.useProgram(pF.g); gl.bindVertexArray(vF); common(pF);
      const a = [], b = []; list.forEach((s) => { const m = s.m; a.push(s.p[0] - m[1] * .93, s.p[1] - m[4] * .93, s.p[2] - m[7] * .93); b.push(s.p[0] + m[1] * .93, s.p[1] + m[4] * .93, s.p[2] + m[7] * .93); });
      gl.uniform3fv(pF.u.sa, a); gl.uniform3fv(pF.u.sb, b); gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.enable(gl.DEPTH_TEST); gl.useProgram(pS.g); gl.bindVertexArray(vS); common(pS); gl.uniform2fv(pS.u.nf, nf);
      list.forEach((s) => { gl.uniformMatrix3fv(pS.u.R, false, R9(s.m)); gl.uniform3fv(pS.u.T, s.p); gl.uniform1f(pS.u.seed, s.g); gl.drawElements(gl.TRIANGLES, cnt, gl.UNSIGNED_SHORT, 0); });
      gl.bindVertexArray(null);
    };
    const draw = () => { if (dead || !seen || !cv.width) return; dirty = false; scene(V, basis(cam), cv.width, cv.height, false); };

    const tick = (now) => {
      raf = 0; if (dead) return;
      const dt = last ? Math.min(.05, (now - last) / 1000) : .016; last = now;
      const busy = step(dt); draw(); if ((busy || act && act.k !== "hold") && !document.hidden) raf = requestAnimationFrame(tick); else last = 0;
    };
    const wake = () => { dirty = true; if (!dead && !raf && !document.hidden && seen) raf = requestAnimationFrame(tick); };
    cv.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (dead) return; dead = true; if (raf) cancelAnimationFrame(raf); raf = 0; const a = act; act = null; hooks.lost(); if (a && a.done) a.done(); });
    document.addEventListener("visibilitychange", () => { if (document.hidden) { if (raf) cancelAnimationFrame(raf); raf = 0; last = 0; } else if (act || dirty) wake(); });

    const minis = new Map();
    const api = {
      size(w, h) {
        const r = Math.min(2, window.devicePixelRatio || 1), bw = Math.round(w * r), bh = Math.round(h * r);
        if (!w || !h || (w === W && h === H && cv.width === bw && cv.height === bh)) return;
        W = w; H = h; cv.width = bw; cv.height = bh; camOn = act ? camOn : false; by = null; look(); if (!act) draw(); wake();
      },
      // bits: 가락 넷의 배(1)·등(0) — 이미 정해진 값. power 0~2, dir 라디안(위쪽이 0, 오른쪽이 +), done 은 다 멈춘 뒤에 한 번
      throw(bits, o) {
        const key = bits[0] | bits[1] << 1 | bits[2] << 2 | bits[3] << 3, pool = SEEDS[o.power][key].slice(); uy = up = 0;
        let r = null; while (pool.length && !r) { r = simulate(pool.splice(Math.floor(Math.random() * pool.length), 1)[0], o.power); if (!r.ok || r.up.some((x, i) => x !== bits[i])) r = null; }   // Math.random 은 어느 던지는 모습을 보일지만 고른다
        if (!r) { api.place(bits, false); if (o.done) o.done(); return; }
        const mir = Math.random() < .5 ? -1 : 1, ph = -clamp(o.dir || 0, -.4, .4) + (Math.random() - .5) * .16, cs = Math.cos(ph), sn = Math.sin(ph), f = r.f;
        const place = (p, q) => { const x = p[0] * mir - HAND[0], y = p[1] - HAND[1]; return { p: [HAND[0] + x * cs - y * sn, HAND[1] + x * sn + y * cs, p[2]], q: rot(mir < 0 ? [q[0], q[1], -q[2], -q[3]] : q, ph) }; };
        const slot = (x, j) => { const i = Math.min(r.n - 2, Math.floor(x)), t = Math.min(1, x - i), a = i * 28 + j * 7, b = a + 28, s = f[a + 3] * f[b + 3] + f[a + 4] * f[b + 4] + f[a + 5] * f[b + 5] + f[a + 6] * f[b + 6] < 0 ? -1 : 1, m = (k) => mix(f[a + k], f[b + k], t), q = (k) => f[a + k] * (1 - t) + f[b + k] * t * s; return place([m(0), m(1), m(2)], qn([q(3), q(4), q(5), q(6)])); };
        const hand = [0, 1, 2, 3].map((j) => { const w = slot(0, j); w.p = [w.p[0], w.p[1] - .1, w.p[2] - .33]; return w; });
        phase = "fly"; look(); let map = null;
        const at = (x) => map.map((m) => { const w = slot(x, m.j); if (m.z) w.q = qmul(w.q, ZT); return w; });
        map = moveTo(hand, o.fast ? .24 : .36, 0, () => { fly.end = at(r.n - 1); start(fly); });
        const fly = { k: "fly", r, at, h: 0, rate: o.fast ? 1.5 : 1.12, done: o.done };
        act.done = o.done; act.end = at(r.n - 1);
        if (still() || !seen || document.hidden) api.skip();
      },
      // 던지지 않고 정해진 값대로 놓는다(넣은 윷·받은 윷·언어를 바꾸고 온 것)
      place(bits, anim, k) {
        const to = layFor(bits, k || 0); uy = up = 0;
        if (anim && !still() && seen && !document.hidden) { phase = "set"; const t = moveTo(to, .5, .9, () => { look(); }); act.end = t; const now = V.map((v) => ({ p: v.p, q: v.q })); setAll(t); by = null; look(); setAll(now); }
        else { act = null; setAll(to); V.forEach((v, i) => { v.j = i; }); phase = "set"; by = null; look(); draw(); wake(); }
      },
      idle(anim) { uy = up = 0; const to = IDLE(); if (anim && !still() && seen && !document.hidden) { phase = "idle"; const t = moveTo(to, .5, .5, () => { look(); }); act.end = t; const now = V.map((v) => ({ p: v.p, q: v.q })); setAll(t); by = null; look(); setAll(now); } else { act = null; setAll(to); phase = "idle"; by = null; look(); draw(); wake(); } },
      skip() { if (!act || !act.end) return false; finish(); if (!camOn || !seen) Object.assign(cam, aim); draw(); wake(); return true; },
      flying: () => !!(act && act.end && phase === "fly"),
      // 화면의 점이 윷가락 위인지(손가락 여유 16px)
      hit(x, y) { const B = basis(cam); return V.some((s) => { const m = qmat(s.q, []), a = project(B, [s.p[0] - m[1], s.p[1] - m[4], s.p[2] - m[7]], W, H), b = project(B, [s.p[0] + m[1], s.p[1] + m[4], s.p[2] + m[7]], W, H), dx = b[0] - a[0], dy = b[1] - a[1], t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0, 1); return Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t) < RM * a[2] + 16; }); },
      // 쥐기 — 가락을 손에 모아 손가락을 따라 움직인다. 놓으면 제자리로, 밀어 던지면 throw 로 이어진다
      grab() { if (act || still()) return; const from = V.map((v) => ({ p: v.p, q: v.q })), c = [0, 1].map((k) => V.reduce((s, v) => s + v.p[k], 0) / 4), to = HOLD.map((h) => ({ p: [c[0] * .5 + h.p[0], Math.min(-.2, c[1] - .5) + h.p[1], .85 + h.p[2]], q: h.q })), r = match(from, to, 0); start({ k: "hold", from, to: r.t, x: 0, y: 0, gx: 0, gy: 0, js: V.map((v) => v.j) }); },
      drag(dx, dy) { if (!act || act.k !== "hold") return; const k = H / 2 / TF / cam.d; act.gx = clamp(dx / k, -1.4, 1.4); act.gy = clamp(-dy / k, -.9, 1.3); wake(); },
      letGo() { if (!act || act.k !== "hold") return; const a = act, from = V.map((v) => ({ p: v.p, q: v.q })); start({ k: "move", from, to: a.from, dur: .3, then: () => {} }); },
      dropHold() { if (act && act.k === "hold") act = null; },
      orbit(dx, dy) { if (act) return; turning = true; uy = clamp(uy - dx * .009, -PI, PI); up = clamp(up + dy * .006, -.62, .4); look(); wake(); },
      orbitEnd() { turning = false; },
      seen(v) { if (seen === v) return; seen = v; if (!v) { if (raf) cancelAnimationFrame(raf); raf = 0; last = 0; if (act && act.end) { const a = act; act = null; phase = phase === "idle" ? "idle" : "set"; setAll(a.end); by = null; look(); Object.assign(cam, aim); dirty = true; if (a.done) a.done(); } } else wake(); },
      // 가지런히 놓은 작은 그림 — 같은 가락을 같은 빛으로 그려 2D 캔버스에 옮긴다
      mini(bits, to) {
        const key = bits.join(""), w = 264, h = 176; if (dead) return false;
        if (!minis.has(key)) {
          if (cv.width < w || cv.height < h) return false;
          const list = bits.map((b, i) => Object.assign(rest((i - 1.5) * .62, 0, [2, -2, 1, -1][i], b), { g: [.13, .41, .68, .93][i] })), c = { x: 0, y: 0, z: 0, d: 10, yaw: 0, pit: 1.12 };
          frameTo(c, ends(list), w, h, [12, 12, 12, 12], 3); scene(list, basis(c), w, h, false);
          const k = document.createElement("canvas"); k.width = w; k.height = h; k.getContext("2d").drawImage(cv, 0, 0, w, h, 0, 0, w, h); minis.set(key, k); draw();
        }
        to.width = w; to.height = h; to.getContext("2d").drawImage(minis.get(key), 0, 0); return true;
      },
      // 확인용: 가락마다 배가 위를 보는 정도(+1 위, −1 아래)를 bits 차례로, 서로의 틈, 화면 안의 자리
      report() { const o = V.slice().sort((a, b) => a.j - b.j), m = o.map((s) => qmat(s.q, [])), B = basis(aim), e = ends(V); let g = 9; for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) g = Math.min(g, gapOf(o[i].p, m[i], o[j].p, m[j])); const q = e.map((p) => project(B, p, W, H)); return { up: m.map((x) => x[8]), lean: m.map((x) => x[7]), gap: g, low: Math.min(...e.map((p) => p[2])), box: [Math.min(...q.map((p) => p[0])), Math.min(...q.map((p) => p[1])), Math.max(...q.map((p) => p[0])), Math.max(...q.map((p) => p[1]))], size: [W, H], raf: !!raf, phase, act: act ? act.k : "", way: lastGap }; },
      wake, get dead() { return dead; },
    };
    look();
    return api;
  };
  window.YUT_MAT = { make };
})();
