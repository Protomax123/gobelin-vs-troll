// Vérification rapide avant envoi : ouvre les écrans et joue un combat, échoue à la moindre erreur.
// Usage, depuis la racine du dépôt : node outils/verifier.js
const {chromium}=require('playwright'),path=require('path');
// d'abord la syntaxe (nom déclaré deux fois, parenthèse oubliée) : sinon le jeu reste bloqué sur l'écran de chargement sans dire pourquoi
const page=require('fs').readFileSync(path.resolve(__dirname,'../jeu/gobelins-contre-trolls.html'),'utf8');
for(const m of page.matchAll(/<script>([\s\S]*?)<\/script>/g))try{new (require('vm').Script)(m[1])}catch(e){console.log('ERREUR de syntaxe : '+e.message);process.exit(1)}
(async()=>{
  const b=await chromium.launch(),p=await b.newPage({viewport:{width:960,height:540}}),err=[];
  p.on('pageerror',e=>err.push(e.message));
  await p.goto('file://'+path.resolve(__dirname,'../jeu/gobelins-contre-trolls.html'));
  await p.waitForSelector('#charge',{state:'detached'});
  for(const ecran of ['accueil()','armes(accueil)','gobelins(accueil)','chateau(accueil)',"detail('cracheur',accueil)"]){
    await p.evaluate(ecran);await p.waitForTimeout(150);
  }
  for(const mur of [1,4,7]){
    await p.evaluate(mur=>{S0={or:10000,fait:32,acquis:['cracheur'],cadeau:1,paliers:{chateau:[mur,7,7]},equipe:['cracheur'],arme:'catapulte'};nouvelle(25)},mur);
    for(let i=0;i<5;i++){await p.mouse.move(400,300);await p.mouse.down();await p.mouse.move(280,360);await p.mouse.up();await p.mouse.click(810,120);await p.waitForTimeout(500)}
  }
  await b.close();
  if(err.length){console.error('ERREURS',err);process.exit(1)}
  console.log('OK : aucune erreur');
})();
