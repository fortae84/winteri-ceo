#!/usr/bin/env node
// contracts/화면-디자인.md 의 숫자를 잰다. 읽기만 한다. 크롬 하나로 차례대로 본다.
//   node scripts/ui-check.mjs <사이트 폴더> / /mbti/ …      고른 쪽
//   node scripts/ui-check.mjs <사이트 폴더> --all [--lang ru] [--every 5]   모든 쪽(다섯에 하나씩)
//   --json 파일   낱낱의 값을 남긴다
import { spawn } from 'node:child_process'; import { setTimeout as sl } from 'node:timers/promises'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import http from 'node:http';
const A = process.argv.slice(2), root = path.resolve(A[0] || '.'), opt = k => { const i = A.indexOf('--' + k); return i < 0 ? null : A[i + 1]; };
const lang = opt('lang'), every = +(opt('every') || 1), json = opt('json'), LG = ['en', 'ja', 'zh', 'ru', 'es'];
let pages = A.slice(1).filter((x, i, a) => x.startsWith('/') && a[i - 1] !== '--json');
if (A.includes('--all')) {
  pages = []; const walk = (d, r) => { if (fs.existsSync(d + '/index.html')) pages.push(r); for (const e of fs.readdirSync(d, { withFileTypes: true })) if (e.isDirectory() && !/^(\.|js|img|og|fonts|scripts|tests|tools|node_modules|k8s)$|^\./.test(e.name) && !LG.includes(e.name)) walk(d + '/' + e.name, r + e.name + '/'); };
  walk(root, '/'); pages = pages.filter((_, i) => i % every === 0);
}
if (lang) pages = pages.map(p => fs.existsSync(root + p + lang + '/index.html') ? p + lang + '/' : p);
if (!pages.length) { console.log('쪽을 고르거나 --all'); process.exit(2); }
const T = { html: 'text/html; charset=utf-8', css: 'text/css', js: 'text/javascript', mjs: 'text/javascript', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2', wasm: 'application/wasm' };
const sv = http.createServer((q, s) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html'; const f = path.join(root, p); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(s); });
await new Promise(r => sv.listen(0, '127.0.0.1', r)); const O = `http://127.0.0.1:${sv.address().port}`, prof = fs.mkdtempSync(path.join(os.tmpdir(), 'uichk-')), dp = 20000 + Math.floor(Math.random() * 20000);
const c = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=' + dp, '--user-data-dir=' + prof, '--no-first-run', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', 'about:blank'], { stdio: 'ignore' });
const end = async n => { c.kill(); sv.close(); await sl(800); fs.rmSync(prof, { recursive: true, force: true }); process.exit(n); }; process.on('SIGINT', () => end(1)); process.on('SIGTERM', () => end(1));
const M = `const V=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'};const m=document.querySelector('main')||document.body;
const act=[...m.querySelectorAll('input:not([type=hidden]),select,textarea,button,a.btn,.btn')].filter(V).filter(e=>!e.closest('main [class*=crumb],main [class*=fav]')&&!/^☆/.test(e.textContent.trim()));
const F={};let small=0,smEx='';const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const t=n.data.trim(),p=n.parentElement;if(!t||!p||/SCRIPT|STYLE|NOSCRIPT|TITLE/.test(p.tagName)||p.closest('svg')||!V(p))continue;const z=Math.round(parseFloat(getComputedStyle(p).fontSize)*10)/10;F[z]=(F[z]||0)+t.length;if(z<12){small++;smEx||(smEx=t.slice(0,14)+'@'+z)}}
return {h:document.documentElement.scrollHeight,act:act.length?Math.round(act[0].getBoundingClientRect().top+scrollY):-1,ov:document.documentElement.scrollWidth-innerWidth,sizes:Object.keys(F).length,F,small,smEx}`;
let bad = 0; const out = [];
try {
  let t; for (let i = 0; i < 160 && !t; i++) { await sl(250); try { t = (await (await fetch(`http://127.0.0.1:${dp}/json`)).json()).find(x => x.type === 'page'); } catch {} }
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const W = {}; ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) W[m.id]?.(m); };
  const send = (method, params = {}) => new Promise(r => { W[++id] = r; ws.send(JSON.stringify({ id, method, params })); }), ev = async x => (await send('Runtime.evaluate', { expression: `(()=>{${x}})()`, returnByValue: true })).result?.result?.value;
  await send('Page.enable'); console.log('쪽\t휴대폰 첫 조작\tPC 첫 조작\t글자 크기 수(휴대폰/PC)\t12px 미만\t가로 넘침\t높이');
  for (const p of pages) {
    const r = { p }; await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true }); await send('Page.navigate', { url: O + p + '?cb=' + Math.random().toString(36).slice(2) });
    for (let i = 0; i < 60; i++) { await sl(120); if (await ev(`return document.readyState==='complete'`)) break; } await sl(450); r.m = await ev(M);
    await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false }); await sl(250); r.d = await ev(M); out.push(r);
    if (!r.m || !r.d) { console.log(p + '\t못 잼'); bad++; continue; }
    console.log([p, r.m.act, r.d.act, r.m.sizes + '/' + r.d.sizes, r.m.small + r.d.small + (r.m.smEx || r.d.smEx ? ' ' + (r.m.smEx || r.d.smEx) : ''), Math.max(r.m.ov, r.d.ov), r.m.h].join('\t'));
  }
  const md = k => { const a = out.filter(r => r.m && r.d).map(k).sort((x, y) => x - y); return a[a.length >> 1]; }, R = out.filter(r => r.m && r.d);
  console.log(`가운데값: 휴대폰 첫 조작 ${md(r => r.m.act)} · PC ${md(r => r.d.act)} · 글자 크기 ${md(r => r.m.sizes)}/${md(r => r.d.sizes)} | 첫 화면 밖 ${R.filter(r => r.m.act > 780 || r.m.act < 0).length}/${R.length} · 12px 미만 ${R.filter(r => r.m.small + r.d.small).length} · 넘침 ${R.filter(r => r.m.ov > 0 || r.d.ov > 0).length}`);
  if (json) fs.writeFileSync(json, JSON.stringify(out));
} catch (e) { console.error(e); bad = 1; }
await end(bad ? 1 : 0);
