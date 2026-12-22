const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const [q,W,H,...outs]=process.argv.slice(2); const p=await b.newPage({viewport:{width:+W,height:+H}});
p.on('pageerror',e=>console.log('err',e.message));
const jobs=q.split('|'); for(let i=0;i<jobs.length;i++){ await p.goto('http://localhost:8765/sword.html?w='+W+'&h='+H+'&'+jobs[i]);
 await p.waitForFunction(()=>document.title==='ok',{timeout:120000}); await p.locator('canvas').screenshot({path:outs[i]}); }
await b.close();})();
