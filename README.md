# Gobelin vs Troll

Jeu web mobile (format paysage).

## Où sont les choses
- `jeu/gobelins-contre-trolls.html` : le jeu, seul fichier à modifier (images incluses).
- `outils/construire.py` : reconstruit `site/` après chaque changement du jeu.
- `outils/verifier.js` : vérification rapide avant envoi.
- `site/` : ce que Netlify met en ligne. Ne pas modifier à la main.
- `ressources/` : vignette et icônes de l'application.

## Mise en ligne
- Branche `test` : site de test, pour essayer ensemble.
- Branche `main` : production. On n'y touche qu'après un « en prod » explicite de Robin.
- Chaque mise en production est un commit de fusion numéroté sur `main` (« v2 : … »), pour pouvoir revenir en arrière.

Avant chaque envoi : `node outils/verifier.js && python3 outils/construire.py`
