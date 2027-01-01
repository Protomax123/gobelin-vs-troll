// Tutoriel de tir, avec un nouveau joueur qui n'attend pas la leçon : tir avant, doigt déjà posé, plusieurs tirs...
const {chromium}=require('playwright');(async()=>{const f=process.argv[2]||require('path').resolve(__dirname,'../jeu/gobelins-contre-trolls.html');const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});let rate=0;
// node outils/verifier_tir_tuto.js [fichier]
for(const cas of ['attend','tir avant','tir juste avant','doigt pose','doigt pose puis lache trop court','mitraille','tue avant','pause']){const p=await b.newPage({viewport:{width:844,height:390}}),err=[];p.on('pageerror',e=>err.push(e.message));await p.goto('file://'+f);await p.waitForSelector('#charge',{state:'detached'});
const pt=(x,y)=>p.evaluate(([x,y])=>{const r=c.getBoundingClientRect();return[r.left+x*r.width/960,r.top+y*r.height/540]},[x,y]);
const bas=async()=>{await p.mouse.move(...await pt(640,250));await p.mouse.down()},vers=async(dx,dy)=>p.mouse.move(...await pt(640-dx,250+dy),{steps:3}),haut=()=>p.mouse.up();
const juste=()=>p.evaluate(()=>{if(!trolls[0])return 40;const [sx,sy]=depart(),dx=trolls[0].x-sx,dy=SOL-70-sy;return dx*Math.sqrt(G/2/(dx+dy))/5});
await p.click('[aria-label="Aventure"]');await p.waitForFunction(()=>actif&&trolls.length,null,{polling:30});const jusqua=x=>p.waitForFunction(x=>tu&&tu.k!=='attend'||trolls[0]&&trolls[0].x<x,x,{polling:16,timeout:30000});
if(cas==='tir avant'){await jusqua(900);await bas();await vers(60,30);await haut()}
if(cas==='tir juste avant'){await jusqua(752);await bas();await vers(45,45);await haut()}
if(cas.startsWith('doigt pose')){await jusqua(760);await bas();await vers(50,40);await p.waitForFunction(()=>tu&&tu.k==='viser',null,{timeout:20000});await p.waitForTimeout(500);if(/court/.test(cas))await vers(8,4);await haut()}
if(cas==='mitraille')for(let i=0;i<9;i++){await bas();await vers(20+i*3,20);await haut();await p.waitForTimeout(330)}
if(cas==='tue avant'){await jusqua(900);await p.evaluate(()=>{trolls[0].pv=0})}
if(cas==='pause'){await jusqua(745);await bas();await vers(45,45);await haut();await p.waitForTimeout(150);await p.evaluate(()=>pause());await p.waitForTimeout(300);await p.evaluate(()=>{[...document.querySelectorAll('button')].find(b=>/Reprendre/.test(b.textContent)).click()})}
// ensuite il joue normalement : a-t-il bien accès au tir et la leçon avance-t-elle jusqu'au bout ?
let ok=false,etat;for(let i=0;i<45&&!ok;i++){await p.waitForTimeout(350);etat=await p.evaluate(()=>({k:tu&&tu.k,fige:tu&&tu.fige,rech:+recharge.toFixed(2),vise:!!vise,roc:rochers.length,tr:trolls.length,actif}));if(etat.k==='viser'){const v=await juste();await bas();await vers(v,v);await haut()}else if(etat.k==='jauge'||etat.k==='vie'){await p.waitForTimeout(800);await p.mouse.click(...await pt(480,300))}else if(!etat.k||etat.k==='fin')ok=true}
if(!ok||err.length)rate++;console.log(ok&&!err.length?'OK   ':'BLOQUÉ',cas,JSON.stringify(etat),err.join());await p.close()}
await b.close();console.log(rate?'ERREUR : tutoriel de tir bloqué':'OK : tutoriel de tir, tous les gestes');process.exit(rate?1:0)})()
