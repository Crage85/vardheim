// node kit/shoot.cjs work/<name>   -> work/<name>/shots/*.png + stats.json
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'../..'),dir=path.relative(root,path.resolve(process.argv[2]));
const T={'.html':'text/html','.js':'text/javascript','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.json':'application/json'};
(async()=>{
 const sv=http.createServer((q,s)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,b)=>{s.writeHead(e?404:200,{'content-type':T[path.extname(f)]||'application/octet-stream'});s.end(b)})}).listen(0,'127.0.0.1');
 await new Promise(r=>sv.on('listening',r));
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:1100,height:1100}});
 p.on('console',m=>{if(m.type()==='error'||process.env.V)console.log('[page]',m.text())});p.on('pageerror',e=>console.log('[pageerror]',e.message));
 await p.goto(`http://127.0.0.1:${sv.address().port}/kit/view.html`);await p.waitForFunction('window.ready');
 const kind=fs.existsSync(path.join(root,dir,'scene.js'))?'js':'glb';
 const st=await p.evaluate(([d,k])=>window.load(d,k),[dir,kind]);
 const out=path.join(root,dir,'turn');fs.mkdirSync(out,{recursive:true});
 const V={};for(const a of [0,20,45,70,83,97,110,135,160,180,250,300])V['t'+a]={az:a,el:6};
 for(const[n,o]of Object.entries(V))fs.writeFileSync(path.join(out,n+'.png'),Buffer.from((await p.evaluate(o=>window.shot(o),o)).split(',')[1],'base64'));
 st.bytes=['model.glb','scene.js'].map(f=>path.join(root,dir,f)).filter(fs.existsSync).reduce((a,f)=>a+fs.statSync(f).size,0);
 fs.writeFileSync(path.join(out,'stats.json'),JSON.stringify(st));console.log(JSON.stringify(st));await b.close();sv.close();
})().catch(e=>{console.error(e);process.exit(1)});
