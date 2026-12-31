// Équilibre des gobelins : part des dégâts que chacun évite au rempart, seul, sans catapulte, à niveau égal, dans les 4 mondes.
// node outils/mesurer_gobelins.js [fichier du jeu] [code à essayer, par exemple "GOBS.bazooka.force=[1,4,4,4,3,3]"]
const {chromium}=require('playwright');(async()=>{const f=process.argv[2]||require('path').resolve(__dirname,'../jeu/gobelins-contre-trolls.html'),mod=process.argv[3]||'';const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+f);await p.waitForSelector('#charge',{state:'detached'});
const r=await p.evaluate(mod=>{eval(mod);const out=[];
 const joue=(eq,n,D,w)=>{S0={or:0,fait:32,acquis:Object.keys(GOBS),cadeau:1,paliers:{chateau:[1,1,1],catapulte:[1,1,1]},niveaux:Object.fromEntries(Object.keys(GOBS).map(i=>[i,n])),equipe:eq,arme:'catapulte',vus:Object.keys(TYPES)};nouvelle(w*8+6);d=D;aTirer=2+D*2;let s=0,k=0;actif=true;
   while(k++<30*60&&(trolls.length||aTirer)){if(trolls.length>=2||(trolls.length&&trolls[0].x<700))eq.forEach((_,i)=>invoquer(i));vie=1e5;maj(1/30);s+=1e5-vie;if(!actif)break}return s};
 const DN=[[1,2],[3,5],[6,9],[9,13],[12,17],[16,22]],ids=Object.keys(GOBS);
 for(let n=1;n<=6;n++){const m=eq=>{let s=0,c=0;for(const D of DN[n-1])for(const w of [0,1,2,3])for(let i=0;i<5;i++){s+=joue(eq,n,D,w);c++}return s/c};const z=m([]);out.push([n,Math.round(z),...ids.map(i=>1-m([i])/z)])}
 return[ids,out]},mod);
console.log('part des dégâts évités au rempart, gobelin seul ; niveau, dégâts sans gobelin,',r[0].join(' '));for(const l of r[1])console.log(l[0],String(l[1]).padStart(6),l.slice(2).map(v=>(v*100).toFixed(0).padStart(5)+' %').join(' '));await b.close()})()
