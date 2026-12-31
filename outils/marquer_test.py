# Lancé par Netlify sur la branche test seulement : l'appli de test porte un autre nom sur le téléphone.
import json, pathlib

site = pathlib.Path('site')
manifeste = site / 'manifest.webmanifest'
d = json.loads(manifeste.read_text(encoding='utf-8'))
d['name'], d['short_name'] = 'Goblins TEST', 'TEST'
manifeste.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')

page = site / 'index.html'
avant = '<meta name="apple-mobile-web-app-title" content="Goblins">'
texte = page.read_text(encoding='utf-8')
assert avant in texte
page.write_text(texte.replace(avant, avant.replace('Goblins', 'TEST')), encoding='utf-8')
