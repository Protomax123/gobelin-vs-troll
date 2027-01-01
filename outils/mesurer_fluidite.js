// Fluidité : pour chaque gobelin, temps de calcul par image et travail demandé au téléphone (surface peinte, dégradés, copies WebGL).
// node outils/mesurer_fluidite.js [fichier] [niveaux, ex. 1,6,7] [ralentissement du processeur, ex. 4]
const {chromium}=require('playwright');(async()=>{const f=process.argv[2]||require('path').resolve(__dirname,'../jeu/gobelins-contre-trolls.html'),niveaux=(process.argv[3]||'1,6,7').split(',').map(Number),frein=+(process.argv[4]||4);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:915,height:412},deviceScaleFactor:2.6});p.on('pageerror',e=>console.log('ERR',e.message));
await p.addInitScript(()=>{const K=window.__K={};const P=CanvasRenderingContext2D.prototype,plus=(k,v=1)=>K[k]=(K[k]||0)+v;
 const aire=(c,l,h)=>{const m=c.getTransform();return Math.abs(l*h*(m.a*m.d-m.b*m.c))};
 const di=P.drawImage;P.drawImage=function(...a){plus('images');if(this.canvas.id){const n=a.length;plus('surface',Math.min(4e6,aire(this,n===3?a[0].width||0:n===5?a[3]:a[7],n===3?a[0].height||0:n===5?a[4]:a[8])))}if(a[0]&&a[0].__gl)plus('copiesGL');return di.apply(this,a)};
 for(const k of ['createRadialGradient','createLinearGradient','getImageData','putImageData','clip','strokeText','fillText']){const o=P[k];P[k]=function(...a){plus(k);return o.apply(this,a)}}
 const fr=P.fillRect;P.fillRect=function(...a){if(this.canvas.id)plus('surface',Math.min(4e6,aire(this,a[2],a[3])));plus('rects');return fr.apply(this,a)};
 const gc=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const c=gc.call(this,t,...a);if(/webgl/.test(t)){this.__gl=1;if(c&&!c.__vu){c.__vu=1;for(const k of ['texImage2D','drawElements','drawArrays']){const o=c[k];c[k]=function(...a){plus(k);return o.apply(this,a)}}}}return c}});
await p.goto('file://'+f);await p.waitForSelector('#charge',{state:'detached'});await p.waitForTimeout(1500);
const cdp=await p.context().newCDPSession(p);await cdp.send('Emulation.setCPUThrottlingRate',{rate:frein});
for(const nv of niveaux)for(const id of ['rien',...await p.evaluate(()=>Object.keys(GOBS))]){
 const r=await p.evaluate(([id,nv])=>{S0={or:0,fait:48,acquis:Object.keys(GOBS),six:1,paliers:{chateau:[6,2,1]},niveaux:Object.fromEntries(Object.keys(GOBS).map(k=>[k,nv])),equipe:id==='rien'?[]:[id],arme:'catapulte',tuto:9,vus:Object.keys(TYPES)};nouvelle(41);actif=false;menu.style.display='none';tu=null;
  const t0=performance.now(),nbp=typeof aPreparer==='undefined'?0:aPreparer.length;if(nbp)while(aPreparer.length)aPreparer.shift()();const prep=performance.now()-t0;
  const pose=()=>['rasta','punk','chev','phaco','rombo','moto'].forEach((t,i)=>{aTirer=3;creer();const m=trolls[trolls.length-1];m.type=t;m.x=480+i*85;m.v=45;m.pv=m.max=m.vu=m.fant=m.tot=nv>6?40:4000;m.bou=m.boumax=0});trolls.length=0;pose();attente=99;
  const K=window.__K,T=[],C={};for(let i=0;i<15;i++){maj(1/30);actif=false;dessin()}if(id!=='rien')invoquer(0);
  for(let i=0;i<170;i++){for(const k in K)K[k]=0;const t=performance.now();maj(1/30);actif=false;dessin();T.push([performance.now()-t,i,{...K}])}
  const s=T.map(u=>u[0]).sort((a,b)=>a-b),m=k=>{const l=T.map(u=>u[2][k]||0);return[l.reduce((a,b)=>a+b,0)/l.length,Math.max(...l)]};
  return{prep,nbp,moy:s.reduce((a,b)=>a+b,0)/s.length,p95:s[Math.floor(s.length*.95)],pires:[...T].sort((a,b)=>b[0]-a[0]).slice(0,4).map(u=>Math.round(u[0])+'@'+u[1]),surf:m('surface').map(v=>v/(c.width*c.height)),im:m('images'),gr:m('createRadialGradient'),gl:m('copiesGL'),tex:T.reduce((a,u)=>a+(u[2].texImage2D||0),0),gid:T.reduce((a,u)=>a+(u[2].getImageData||0),0),cv:c.width+'x'+c.height}},[id,nv]);
 const n=v=>v.toFixed(1);console.log(`niv ${nv} ${id.padEnd(9)} moy ${n(r.moy)} ms, 95% ${n(r.p95)}, pires ${r.pires.join(' ')} | préparation ${Math.round(r.prep)} ms (${r.nbp}) | écrans peints ${r.surf.map(n).join(' max ')} | images ${r.im.map(Math.round).join('/')} | halos ${r.gr.map(Math.round).join('/')} | copies 3D ${r.gl.map(Math.round).join('/')} | textures ${r.tex} | lectures ${r.gid} ${r.cv}`)}
await b.close()})()
