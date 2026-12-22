const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:+process.argv[3],height:+process.argv[3]}});
p.on('console',m=>console.log('console',m.text())); p.on('pageerror',e=>console.log('err',e.message));
await p.goto('http://localhost:8765/index.html?'+process.argv[2]); await p.waitForFunction(()=>document.title,{timeout:120000});
console.log(await p.title()); await p.locator('canvas').screenshot({path:process.argv[4],omitBackground:true}); await b.close();})();
