// node animeshot.js "query" W H out.png[,yaw,pitch[,clip,t]] ...   (one page, many shots)
const {chromium}=require('playwright');
(async()=>{const [qs,w,h,...shots]=process.argv.slice(2);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:+w,height:+h}}); p.on('pageerror',e=>console.log('err',e.message));
await p.goto(`http://localhost:8765/anime.html?w=${w}&h=${h}&${qs}`); await p.waitForFunction(()=>document.title,{timeout:180000});
if((await p.title())!=='ready') throw new Error(await p.title());
for(const s of shots){ const [out,yaw='0',pitch='4',clip='',t='0']=s.split(','); await p.evaluate(([a,b,c,d])=>window.go(+a,+b,c,+d),[yaw,pitch,clip,t]);
  await p.locator('canvas').screenshot({path:out,omitBackground:true}); }
await b.close();})();
