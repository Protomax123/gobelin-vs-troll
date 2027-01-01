"""Le livre des trolls posé sur l'accueil, repris de la maquette de Robin.
Entrée : ressources/menus/accueil_livre_dessin.jpg, et l'image d'accueil lue dans le jeu (pour recaler l'une sur l'autre).
Sortie : ressources/menus/accueil_livre.webp, un calque aux bords fondus (le livre, son ombre, l'herbe autour).
Affiche sa place en % de l'écran d'accueil et le contour du livre en % du calque."""
import re, base64, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
R = Path(__file__).resolve().parent.parent
s = (R / 'jeu/gobelins-contre-trolls.html').read_text()
a = cv2.imdecode(np.frombuffer(base64.b64decode(re.search(r"ACCUEIL='data:image/\w+;base64,([^']+)'", s)[1]), np.uint8), 1)
m = cv2.imread(str(R / 'ressources/menus/accueil_livre_dessin.jpg'))
o = cv2.SIFT_create(6000); ka, da = o.detectAndCompute(a, None); km, dm = o.detectAndCompute(m, None)
g = [p for p, q in cv2.BFMatcher().knnMatch(dm, da, k=2) if p.distance < .7 * q.distance]
H, _ = cv2.findHomography(np.float32([km[p.queryIdx].pt for p in g]), np.float32([ka[p.trainIdx].pt for p in g]), cv2.RANSAC, 2)
E = 1.6; X0, Y0, X1, Y1 = 8, 752, 460, 899                    # zone du calque, dans l'accueil (1600 x 900)
T = np.array([[E, 0, -X0 * E], [0, E, -Y0 * E], [0, 0, 1]])
L, h = round((X1 - X0) * E), round((Y1 - Y0) * E)
p = cv2.warpPerspective(m, T @ H, (L, h), flags=cv2.INTER_CUBIC)
v = lambda pts: cv2.perspectiveTransform(np.float32([[(x, y + 1240) for x, y in pts]]), T @ H)[0]   # pts : coin bas gauche de la maquette
# zone reprise : livre, ombre, coin en fer ; le fondu tombe dans le bois de la carte et dans l'herbe, identiques sur les deux images
al = np.zeros((h, L), np.float32)
cv2.fillPoly(al, [v([(30, 120), (62, 60), (140, 32), (200, 30), (640, 30), (690, 40), (712, 100), (704, 150), (660, 196), (640, 222), (150, 223), (120, 223), (60, 196), (34, 170)]).astype(np.int32)], 1)
al = cv2.GaussianBlur(al, (0, 0), 5)
Image.fromarray(np.dstack([p[..., ::-1], (al * 255).astype(np.uint8)])).save(R / 'ressources/menus/accueil_livre.webp', quality=90, method=6)
c = v([(68, 92), (82, 78), (190, 42), (192, 52), (205, 59), (300, 59), (300, 53), (585, 53), (588, 59), (667, 63), (668, 112), (688, 118), (686, 130), (563, 214), (485, 212), (120, 182), (76, 176), (66, 140)])
print('place %', [round(k, 3) for k in (X0 / 16, Y0 / 9, (X1 - X0) / 16, (Y1 - Y0) / 9)])
print('contour', ','.join(f'{x / L * 100:.1f}% {y / h * 100:.1f}%' for x, y in c))
