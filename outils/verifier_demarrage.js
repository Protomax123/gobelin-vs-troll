// Démarre le vrai site (dossier site/) comme sur un téléphone : équipe déjà enregistrée, connexion lente, images qui échouent.
// Le jeu doit attendre ses images, puis tourner. (Bug de la v4 : la boucle s'arrêtait à la première image.)
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const R=path.resolve(process.argv[2]||path.join(__dirname,'../site')),T={'.html':'text/html','.js':'text/javascript','.webp':'image/webp','.png':'image/png','.webmanifest':'application/manifest+json'};
(async()=>{
  let ok=true;const vus={};let mode='';
  const sv=http.createServer((q,r)=>{let f=q.url.split('?')[0];if(f.endsWith('/'))f+='index.html';const image=/webp$/.test(f);vus[f]=(vus[f]||0)+1;
    if(image&&mode==='panne'&&vus[f]===1&&parseInt(f.slice(5,7),16)%9===0){r.writeHead(503);return r.end()}
    if(image&&mode==='coupure'){r.writeHead(503);return r.end()}
    setTimeout(()=>fs.readFile(R+f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'});r.end(d)}),image?(mode==='lent'?450:15):0)}).listen(8177);
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  for(mode of ['normal','lent','panne','coupure']){
    for(const k in vus)delete vus[k];
    const c=await b.newContext({viewport:{width:844,height:390},serviceWorkers:'block'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
    await p.addInitScript(()=>localStorage['gct-sauvegarde']=JSON.stringify({or:900,fait:9,acquis:['cracheur','kamikaze','fronde','bazooka','helico'],cadeau:1,paliers:{},niveaux:{cracheur:3,bazooka:2},equipe:['cracheur','bazooka','helico','kamikaze'],arme:'catapulte'}));
    await p.goto('http://127.0.0.1:8177/');let r;
    if(mode==='coupure'){await p.waitForTimeout(14000);r=await p.evaluate(()=>({attend:!!document.getElementById('charge'),texte:document.getElementById('pct')?.textContent}));if(!r.attend||err.length)ok=false}
    else{await p.waitForSelector('#charge',{state:'detached',timeout:90000});
      r=await p.evaluate(async()=>{nouvelle(1);const a=vague+'|'+trolls.length;await new Promise(f=>setTimeout(f,2500));const px=c.getContext('2d').getImageData(c.width/2,c.height*.9,1,1).data;return{manquantes:TOUT.filter(i=>!i.naturalWidth).length,trolls:trolls.length,sol:[...px].slice(0,3)}});
      if(r.manquantes||!r.trolls||err.length||String(r.sol)==='107,74,134')ok=false}
    console.log(mode,JSON.stringify(r),err.slice(0,2));await c.close();
  }
  await b.close();sv.close();console.log(ok?'OK : démarrage':'ÉCHEC : démarrage');process.exit(ok?0:1);
})();
