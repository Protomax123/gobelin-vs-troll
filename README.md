# Gobelin vs Troll

Jeu web mobile (format paysage).

## Où sont les choses
- `jeu/gobelins-contre-trolls.html` : le jeu, seul fichier à modifier (images incluses).
- `outils/construire.py` : reconstruit `site/` après chaque changement du jeu.
- `outils/verifier.js` : vérification rapide avant envoi.
- `site/` : ce que Netlify met en ligne. Ne pas modifier à la main.
- `ressources/` : vignette et icônes de l'application.

## Mise en ligne
- Branche `test` : on y envoie les changements. Une demande de fusion `test` → `main`, qui reste toujours ouverte, donne le site de test (aperçu Netlify, adresse fixe).
- Branche `main` : production. On n'y touche qu'après un « en prod » explicite de Robin.
- Mise en production, sans le bouton « Merge » de GitHub (il fermerait la demande et changerait l'adresse de test) :
  `git checkout main && git merge --squash test && git commit -m "v2 : …" && git push origin main`,
  puis `git checkout test && git merge main && git push origin test`.
- Les numéros (`v2`, `v3`…) dans les intitulés permettent de revenir en arrière.

Avant chaque envoi : `node outils/verifier.js && python3 outils/construire.py && node outils/verifier_demarrage.js && node outils/verifier_tutoriel.js`
