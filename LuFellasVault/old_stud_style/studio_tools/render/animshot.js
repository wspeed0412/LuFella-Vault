// node animshot.js MODEL OUTDIR MODE [size] [frames]   MODE = turntable | <ClipName>[@yaw]
// writes OUTDIR/f000.png ... transparent frames + OUTDIR/meta.json {fps, frames}
const {chromium}=require('playwright'), fs=require('fs');
(async()=>{const [model,outdir,mode,sz='512',nf='36']=process.argv.slice(2); fs.mkdirSync(outdir,{recursive:true});
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:+sz,height:+sz}}); p.on('pageerror',e=>console.log('err',e.message));
await p.goto(`http://localhost:8765/anim.html?s=${sz}&fit=${mode.startsWith("Grow")?1.2:.92}&m=${encodeURIComponent(model)}`); await p.waitForFunction(()=>document.title,{timeout:120000});
if((await p.title())!=='ready') throw new Error(await p.title());
const c=p.locator('canvas'); let frames=[], fps=24;
if(mode==='turntable'){ const n=+nf; for(let i=0;i<n;i++) frames.push([-50+360*i/n,null,0]); fps=18; }
else { const [clip,yaw='-50']=mode.split('@'); const dur=await p.evaluate(n=>window.clipDur[n],clip); if(!dur) throw new Error('no clip '+clip+' in '+await p.evaluate(()=>window.clipNames));
  const n=Math.max(2,Math.round(dur*fps)); for(let i=0;i<n;i++) frames.push([+yaw,clip,dur*i/n]); }
for(let i=0;i<frames.length;i++){ await p.evaluate(([y,cl,t])=>window.go(y,cl,t),frames[i]);
  await c.screenshot({path:`${outdir}/f${String(i).padStart(3,'0')}.png`,omitBackground:true}); }
fs.writeFileSync(`${outdir}/meta.json`,JSON.stringify({fps,frames:frames.length,mode})); console.log('frames',frames.length,'fps',fps); await b.close();})();
