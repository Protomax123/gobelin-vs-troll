# À lancer avant une mise en production : le numéro affiché dans les réglages doit être plus grand que celui en ligne.
# Usage, depuis la racine du dépôt, après « git fetch » : python3 outils/verifier_version.py
import re, subprocess, sys
F = 'jeu/gobelins-contre-trolls.html'
num = lambda t: (re.search(r"const VERSION='(\d+)'", t) or [0, '0'])[1]
ici = num(open(F, encoding='utf-8').read()); prod = num(subprocess.run(['git', 'show', 'origin/main:' + F], capture_output=True, text=True, check=True).stdout)
print('en production :', prod, '| à publier :', ici)
if int(ici) <= int(prod): sys.exit('ERREUR : augmenter VERSION (et VERSION_DATE) dans ' + F)
