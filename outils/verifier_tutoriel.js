// Joue tout le tutoriel comme un nouveau joueur sans or : tirer, recruter Seb, améliorer l'arme, renforcer le château.
// node outils/verifier_tutoriel.js [dossier où ranger des captures]
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:844,height:390}}),err=[];p.on('pageerror',e=>err.push(e.message));
await p.goto('file://'+require('path').resolve(__dirname,'../jeu/gobelins-contre-trolls.html'));await p.waitForSelector('#charge',{state:'detached'});
const depart0=await p.evaluate(()=>S0.or);
let n=0;const photo=async t=>{await p.waitForTimeout(450);if(process.argv[2])await p.screenshot({path:`${process.argv[2]}/${String(n).padStart(2,'0')}.png`});n++;if(process.argv[2])console.log(n-1,t,await p.evaluate(()=>JSON.stringify({tuto:S0.tuto,k:tu&&tu.k,or:S0.or,fait:S0.fait,vague,niv,eq:S0.equipe,cat:S0.paliers.catapulte,ch:S0.paliers.chateau})))};
const att=async(k,ms=25000)=>p.waitForFunction(k=>tu&&tu.k===k,k,{timeout:ms,polling:50});
const pt=(x,y)=>p.evaluate(([x,y])=>{const r=c.getBoundingClientRect();return[r.left+x*r.width/960,r.top+y*r.height/540]},[x,y]);
const tap=async(x,y)=>{const q=await pt(x,y);await p.mouse.click(...q)};
const tirer=async(dx,dy)=>{const a=await pt(640,250),z=await pt(640-dx,250+dy);await p.mouse.move(...a);await p.mouse.down();await p.mouse.move(...z,{steps:4});await p.mouse.up()};
// fait tomber tous les trolls de la vague, jusqu'à l'écran suivant
const finir=async()=>{for(let i=0;i<400;i++){if(await p.evaluate(()=>{if(actif){tu=null;aTirer=0;for(const m of trolls)m.pv=0;for(let k=0;k<20;k++)if(actif)maj(1/30)}return!actif}))return;await p.waitForTimeout(30)}};
await photo('accueil');await p.click('[aria-label="Aventure"]');await att('viser');await p.waitForTimeout(1300);await photo('viser');
await tirer(10,5);await photo('trop court');await tirer(40,40);await att('viser');await photo('raté');
// tir juste, comme la démonstration
const v=await p.evaluate(()=>{const [sx,sy]=depart(),dx=trolls[0].x-sx,dy=SOL-70-sy;return dx*Math.sqrt(G/2/(dx+dy))/5});await tirer(v,v);await att('jauge');await photo('jauge');await p.waitForTimeout(500);await tap(480,300);await att('vie');await photo('vie');await p.waitForTimeout(500);await tap(480,300);await photo('fin leçon');
await finir();const or1=await p.evaluate(()=>S0.or);await photo('choisir Seb');await p.click('.trou');await photo('recruter');await p.click('.trou');await photo('annonce Seb');const paye=await p.evaluate(()=>S0.or)-or1;await p.click('.suite');
await att('attendSeb');await att('seb',40000);await photo('appeler Seb');await tap(480,300);await tap(810,120);await p.waitForTimeout(900);await photo('Seb crache');
await finir();await photo('arme');
// il quitte le jeu et revient
await p.reload();await p.waitForSelector('#charge',{state:'detached'});await photo('reprise');await p.click('[aria-label="Aventure"]');await photo('arme, au retour');await p.click('.trou');await photo('boulets');await p.click('.trou');await photo('annonce arme');await p.click('.suite');
await att('feu');await photo('choix boulet');await p.waitForTimeout(500);await tap(480,200);await finir();await photo('étape 1 gagnée');await p.click('button.combat');await photo('château');await p.click('.trou');await photo('annonce château');await p.click('.suite');await p.waitForTimeout(3000);await photo('étape 2, tuto fini');
await p.evaluate(()=>reglages());await photo('réglages');
const f=await p.evaluate(()=>S0.tuto===9&&S0.fait===1&&niv===1&&tu===null&&S0.equipe[0]==='cracheur'&&S0.paliers.catapulte[0]===2&&S0.paliers.chateau[0]===2&&!gratis&&S0.or>150)&&depart0===0&&paye===0;await b.close();if(err.length||!f){console.error('ERREURS',err,f);process.exit(1)}console.log('OK : tutoriel');process.exit(require('child_process').spawnSync('node',[__dirname+'/verifier_tir_tuto.js'],{stdio:'inherit'}).status)})().catch(e=>{console.log('STOP',e.message.slice(0,300));process.exit(1)})
