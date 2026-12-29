// 씨앗 모으기: node lib.js 세기 → lib-k.json { 무늬: [씨앗…] }
const fs=require('fs');const src=fs.readFileSync(__dirname+'/core.js','utf8');const M=new Function(src+';return {simulate}')();
const k=+process.argv[2],K=+process.argv[3]||12,out=Array.from({length:16},()=>[]);let s=0,n=0;const t0=Date.now(),mx=[2.3,2.6,2.8][k];
while(out.some(a=>a.length<K)&&s<46600){s++;const r=M.simulate(s,k);if(!r.ok||r.first<.02||r.t>mx||r.t<1||r.deep>.036||r.flat<.995||Math.min(...r.turn)<4.3||r.gap<.06)continue;const p=r.up[0]|r.up[1]<<1|r.up[2]<<2|r.up[3]<<3;if(out[p].length<K){out[p].push(s);n++}if(n%5==0)fs.writeFileSync(__dirname+'/lib-'+k+'.json',JSON.stringify(out))}
fs.writeFileSync(__dirname+'/lib-'+k+'.json',JSON.stringify(out));console.log(k,s,n,(Date.now()-t0)/1000,out.map(a=>a.length).join());
