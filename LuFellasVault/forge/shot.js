// node shot.js model.glb out.png '{"shots":[{"yaw":0}],"size":500}'
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const srv=http.createServer((q,s)=>{const u=decodeURIComponent(q.url.split('?')[0]),f=u=='/model.glb'?process.argv[2]:path.join(__dirname,u);
 if(!fs.existsSync(f)){s.writeHead(404);return s.end()}s.writeHead(200,{'content-type':{'.js':'text/javascript','.html':'text/html'}[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(s)}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto(`http://localhost:${srv.address().port}/view.html`);await p.waitForFunction(()=>document.title=='ready');const all=JSON.parse(process.argv[4]||'{}'),list=Array.isArray(all)?all:[all];
for(let i=0;i<list.length;i++){const o=Object.assign({size:500,shots:[0,-35,-90,-145,180].map(yaw=>({yaw}))},list[i],{model:'/model.glb'});await p.evaluate(o=>window.go(o),o);
 const d=await p.evaluate(()=>document.querySelector('canvas').toDataURL('image/png'));fs.writeFileSync(list.length>1?process.argv[3].replace('.png',`_${String(i).padStart(3,'0')}.png`):process.argv[3],Buffer.from(d.split(',')[1],'base64'))}
await b.close();srv.close()})();
