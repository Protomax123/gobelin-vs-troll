# Construit le dossier site/ (ce que Netlify met en ligne) à partir de jeu/gobelins-contre-trolls.html
# Usage, depuis la racine du dépôt : python3 outils/construire.py
import os,sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import re,base64,hashlib,io,os,shutil,json
src=open('jeu/gobelins-contre-trolls.html',encoding='utf-8').read()
# musiques : ressources/musiques/<nom>.mp3 (préparées par outils/generer_musique.py), nommées par leur contenu
sons={f[:-4]:open('ressources/musiques/'+f,'rb').read() for f in sorted(os.listdir('ressources/musiques')) if f.endswith('.mp3')} if os.path.isdir('ressources/musiques') else {}
assert set(sons)<={'accueil','combat',*('monde%d'%k for k in range(1,7))},sons.keys()
SONS={k:'son/%s-%s.mp3'%(k,hashlib.sha1(b).hexdigest()[:8]) for k,b in sons.items()}
assert src.count('const MORCEAUX={};')==1
src=src.replace('const MORCEAUX={};','const MORCEAUX='+json.dumps(SONS)+';')
# code de la version, affiché dans les réglages : même code en test et en production = même jeu
assert src.count("CODE='local'")==1
src=src.replace("CODE='local'","CODE='"+hashlib.sha1(src.encode()).hexdigest()[:5]+"'")
D='site';shutil.rmtree(D,ignore_errors=True);os.makedirs(D+'/img');os.makedirs(D+'/icones')
if sons:
    os.makedirs(D+'/son')
    for k,f in SONS.items(): open(D+'/'+f,'wb').write(sons[k])
vus={}
def sortir(m):
    b=base64.b64decode(m.group(1));h=hashlib.sha1(b).hexdigest()[:10]
    if h not in vus: vus[h]=f'img/{h}.webp';open(f'{D}/img/{h}.webp','wb').write(b)
    return vus[h]
html=re.sub(r'data:image/webp;base64,([A-Za-z0-9+/=]+)',sortir,src)
assert 'data:image' not in html
# icônes préparées à partir de la vignette de Robin (ressources/vignette.jpg)
for f in os.listdir('ressources/icones'):shutil.copy('ressources/icones/'+f,D+'/icones/'+f)
json.dump({"name":"Goblins vs Trolls","short_name":"Goblins","lang":"fr","start_url":"./","scope":"./","id":"./",
 "display":"fullscreen","display_override":["fullscreen","standalone"],"orientation":"landscape","background_color":"#1d1420","theme_color":"#2b1d33",
 "icons":[{"src":"icones/icone-192.png","sizes":"192x192","type":"image/png"},{"src":"icones/icone-512.png","sizes":"512x512","type":"image/png"},
          {"src":"icones/masque-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]},
 open(D+'/manifest.webmanifest','w'),ensure_ascii=False,indent=1)
tetes='''<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icones/apple-180.png">
<link rel="icon" href="icones/icone-192.png">
<meta name="theme-color" content="#2b1d33">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Goblins">
<style>
html,body{overscroll-behavior:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
#tourne{position:fixed;inset:0;z-index:20;display:none;flex-direction:column;gap:18px;align-items:center;justify-content:center;background:#1d1420;color:#ffe9b8;font:bold 22px ui-rounded,"Trebuchet MS",sans-serif;text-align:center;padding:24px}
#tourne img{width:96px;height:96px;border-radius:22px;animation:pivot 1.8s ease-in-out infinite}
@keyframes pivot{0%,25%{transform:rotate(0)}65%,100%{transform:rotate(-90deg)}}
@media (orientation:portrait) and (pointer:coarse){#tourne{display:flex}}
</style>
</head>'''
html=re.sub(r'<meta name="claude:search"[^>]*>\n?','',html)
assert html.count('</head>')==1;html=html.replace('</head>',tetes)
assert html.count('<body>')==1;html=html.replace('<body>','<body>\n<div id="tourne"><img src="icones/icone-192.png" alt="">Tourne ton téléphone !</div>')
# en pause tant que le téléphone est droit
o="if(actif&&!avancerPreparation()&&!figer(t))maj(t*allure);";assert html.count(o)==1
html=html.replace(o,"if(actif&&!avancerPreparation()&&!DROIT.matches&&!figer(t))maj(t*allure);")
o="function boucle(n){";html=html.replace(o,"const DROIT=matchMedia('(orientation:portrait) and (pointer:coarse)');\n"+o)
# installer : bouton sur l'accueil tant que le jeu tourne dans le navigateur, et plein écran sur Android
installe="""<style>
#installer{position:fixed;left:50%;bottom:calc(6px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);z-index:12;display:none;background:#2e5c1e;border-color:#e9ffd0;color:#fff;white-space:nowrap}
#installer.oui.accueil{display:block}
body:has(#installer.oui.accueil) .guide.libre .parle{top:60%!important}
#aide{position:fixed;inset:0;z-index:15;display:none;align-items:center;justify-content:center;background:#1d1420e6;padding:16px}
#aide div{max-width:420px;background:#fdf1d2;color:#2a1a14;border:4px solid #2a1a14;border-radius:16px;padding:14px 18px;text-align:left;font-size:15px}
#aide ol{margin:8px 0 12px;padding-left:20px}#aide li{margin:6px 0}
</style>
<button id="installer" type="button">Installer le jeu</button>
<div id="aide"><div><b>Installer le jeu en plein écran</b><ol id="etapes"></ol><button type="button" id="ferme">Compris</button></div></div>
<script>
(()=>{
  const appli=matchMedia('(display-mode: standalone),(display-mode: fullscreen)').matches||navigator.standalone===true;
  const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
  const tactile=matchMedia('(pointer:coarse)').matches,b=document.getElementById('installer'),aide=document.getElementById('aide');
  let invite=null;
  if(!appli&&tactile)b.classList.add('oui');
  addEventListener('beforeinstallprompt',e=>{e.preventDefault();invite=e;if(!appli)b.classList.add('oui')});
  addEventListener('appinstalled',()=>b.classList.remove('oui'));
  // le bouton n'apparaît que sur l'écran d'accueil réellement affiché
  setInterval(()=>{const i=document.querySelector('img[alt="Gobelin contre Troll"]');b.classList.toggle('accueil',!!i&&i.getClientRects().length>0&&getComputedStyle(i).visibility!=='hidden')},250);
  b.onclick=()=>{
    if(invite){invite.prompt();invite=null;return}
    const etapes=ios?['Ouvre cette page dans <b>Safari</b>.','Touche le bouton <b>Partager</b> (le carré avec une flèche vers le haut), parfois rangé derrière <b>⋯</b>.','Choisis <b>Sur l’écran d’accueil</b>, puis <b>Ajouter</b>.','Ferme Safari et lance le jeu depuis sa nouvelle icône.']
      :['Ouvre cette page dans <b>Chrome</b>.','Touche le menu <b>⋮</b> en haut à droite.','Choisis <b>Installer l’application</b> ou <b>Ajouter à l’écran d’accueil</b>.','Lance le jeu depuis sa nouvelle icône.'];
    document.getElementById('etapes').innerHTML=etapes.map(t=>'<li>'+t+'</li>').join('');aide.style.display='flex';
  };
  document.getElementById('ferme').onclick=()=>aide.style.display='none';
  // Android dans le navigateur : le premier toucher passe en plein écran et en paysage
  if(!appli&&!ios&&tactile&&document.fullscreenEnabled)addEventListener('click',e=>{
    if(document.fullscreenElement||e.target.closest('#installer,#aide'))return;
    document.documentElement.requestFullscreen({navigationUI:'hide'}).then(()=>screen.orientation.lock('landscape')).catch(()=>{});
  });
})();
</script>"""
html=html.replace('</body>',installe+'\n</body>',1)
assert html.count('</body>')==1
# mise à jour : l'appli la cherche au lancement et à chaque retour dessus, puis se recharge seule, mais seulement sur l'écran d'accueil
html=html.replace('</body>',"""<script>if('serviceWorker' in navigator)addEventListener('load',()=>{
  const S=navigator.serviceWorker;let avait=!!S.controller;
  S.register('sw.js').then(r=>document.addEventListener('visibilitychange',()=>{if(!document.hidden)r.update().catch(()=>{})}));
  const recharge=()=>{if(!actif&&contenu.querySelector('img[alt="Gobelin contre Troll"]'))location.reload();else setTimeout(recharge,1000)};
  S.addEventListener('controllerchange',()=>{if(!avait){avait=true;return}recharge()});
})</script>\n</body>""")
open(D+'/index.html','w').write(html)
fichiers=['./','index.html','manifest.webmanifest']+sorted(vus.values())+['icones/'+f for f in sorted(os.listdir(D+'/icones'))]
version=hashlib.sha1(html.encode()+b''.join(open(D+'/'+f,'rb').read() for f in fichiers[1:])).hexdigest()[:8]
open(D+'/sw.js','w').write('''// le jeu garde tous ses fichiers pour marcher sans réseau
const CACHE='gct-%s',FICHIERS=%s;
// les musiques sont lourdes : gardées à part, seulement quand on les a entendues une fois, et conservées d'une version à l'autre
const SONS=%s;
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FICHIERS.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==CACHE&&n!=='gct-musique').map(n=>caches.delete(n)))).then(()=>caches.open('gct-musique')).then(c=>c.keys().then(l=>Promise.all(l.filter(r=>!SONS.some(s=>r.url.endsWith(s))).map(r=>c.delete(r))))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  // la page : le réseau d'abord, pour recevoir les mises à jour ; les images : le cache d'abord
  if(r.mode==='navigate')e.respondWith(fetch(r).catch(()=>caches.match('index.html')));
  else if(SONS.some(s=>r.url.endsWith(s)))e.respondWith(caches.open('gct-musique').then(c=>c.match(r).then(x=>x||fetch(r).then(n=>{if(n.status===200)c.put(r,n.clone()).catch(()=>{});return n}))));
  else e.respondWith(caches.match(r).then(x=>x||fetch(r)));
});
'''%(version,json.dumps(fichiers),json.dumps(sorted(SONS.values()))))
print('Version',re.search(r"VERSION='([^']+)'",src).group(1),'code',re.search(r"CODE='([^']+)'",src).group(1))
print(len(sons),'musiques',sum(map(len,sons.values()))//1024,'Ko')
print(len(vus),'images',os.path.getsize(D+'/index.html')//1024,'Ko page, version',version)
