#!/usr/bin/env python3
"""Enlève les anciens portraits peints dans les fonds du menu des gobelins.
ressources/menus/ec_gob.webp : le menu, cartes et bac (6 places) vides (le jeu y pose les médaillons du niveau en cours).
ressources/menus/ec_fiche.webp : le panneau de la fiche seul, détouré, à poser sur le menu assombri."""
import numpy as np, cv2
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
POLICE = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
D = Path(__file__).resolve().parent.parent / 'ressources' / 'menus'
g = np.array(Image.open(D / 'ec_gob_dessin.png').convert('RGB')).astype(np.float32); src = g.copy()
CX, CY, CW, CH = 112, 178, 326, 272                         # carte de Seb, avec une marge
gris = lambda a: cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY)

# ---- cartes : on aligne les quatre du haut sur leurs coins en fer, la médiane efface ce qui déborde
coin = gris(src[CY:CY + 60, CX:CX + 70]); pos = []
for x0, y0 in ((118, 184), (468, 184), (817, 184), (1168, 184), (1168, 470)):
    z = gris(src[y0 - 18:y0 + 66, x0 - 18:x0 + 76]); _, _, _, m = cv2.minMaxLoc(cv2.matchTemplate(z, coin, cv2.TM_CCOEFF_NORMED)); pos.append((x0 - 18 + m[0], y0 - 18 + m[1]))
print('cartes', pos)
pile = np.stack([src[y:y + CH, x:x + CW] for x, y in pos[:4]]); T = np.median(pile, 0)
# intérieur : chaque ligne de bois est prolongée d'un bord à l'autre
rng = np.random.default_rng(2)
def bois(img, y0, y1, bandes, x0, x1):
    """remplit [x0,x1[ ligne par ligne entre des bandes propres (a,b)"""
    c = np.array([(a + b) / 2 for a, b in bandes]); M = np.stack([np.median(img[y0:y1, a:b], 1) for a, b in bandes], 1); X = np.arange(x0, x1)
    out = np.stack([np.stack([np.interp(X, c, M[r, :, k]) for k in range(3)], -1) for r in range(y1 - y0)])
    n = cv2.GaussianBlur(rng.normal(size=out.shape[:2]).astype(np.float32), (0, 0), sigmaX=26, sigmaY=.9); n = n / n.std() * 1.7
    return out + n[..., None]
yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
lig = 92 + np.abs((np.arange(CH) - 92) % 200 - 100)         # lignes propres, entre les coins en fer, en aller-retour
F = bois(T, 0, CH, [(39, 45), (282, 288)], 0, CW)[np.clip(lig, 0, CH - 1)]; F = cv2.GaussianBlur(F, (0, 0), .5)
R = bois(T, 0, CH, [(73, 80), (246, 253)], 0, CW)           # traverse du haut
fer = np.zeros((CH, CW), np.uint8)                          # les coins en fer restent
for sx in (0, 1):
    for sy in (0, 1): p = np.array([[0, 0], [74, 0], [72, 14], [62, 34], [48, 42], [42, 56], [40, 78], [0, 78]]); p[:, 0] = np.where(sx, CW - p[:, 0], p[:, 0]); p[:, 1] = np.where(sy, CH - p[:, 1], p[:, 1]); cv2.fillPoly(fer, [p.astype(np.int32)], 1)
m = ((xx > 38) & (xx < 289) & (yy > 34) & (yy < 256) & (fer == 0)).astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), 2)[..., None]
h = ((xx > 76) & (xx < 250) & (yy <= 35) & (yy > 8)).astype(np.float32); h = cv2.GaussianBlur(h, (0, 0), 1)[..., None]
bord = np.clip(np.minimum.reduce([xx - 30, 297 - xx, yy - 32, 262 - yy]) / 26, 0, 1)[..., None]
T = T * (1 - h) + R * h; T = T * (1 - m) + F * (.80 + .20 * bord) * m
forme = np.zeros((CH, CW), np.uint8); cv2.fillPoly(forme, [np.array([(6,16),(14,6),(71,6),(69,10),(258,10),(256,6),(313,6),(321,14),(321,74),(314,72),(314,203),(321,202),(321,258),(312,267),(256,267),(254,261),(72,261),(74,267),(15,267),(6,259),(6,202),(12,203),(12,72),(6,74)])], 255)
fm = cv2.GaussianBlur(forme.astype(np.float32) / 255, (0, 0), .7)[..., None]
plaque = np.zeros((CH, CW), np.uint8); cv2.fillPoly(plaque, [np.array([(66,221),(259,221),(260,262),(67,262)])], 255); pq = cv2.GaussianBlur(plaque.astype(np.float32) / 255, (0, 0), .6)[..., None]
for k, (x, y) in enumerate(pos):
    # ce qui dépasse autour de la carte : fumée, cordages, liseré clair de la carte de Looping
    tour = np.zeros(g.shape[:2], np.uint8)
    if k == 3: tour[158:y + 12, x + 30:x + 152] = 1
    if k == 2: tour[y - 6:y + 10, x + 76:x + 250] = 1
    if k == 4: tour[y + 1:y + 272, x + 2:x + 325] = 1
    if tour.any():
        z = tour.copy(); z2 = z[y:y + CH, x:x + CW]; z2[:] = np.maximum(z2, (forme > 0) * 1)
        plein = cv2.inpaint(g.astype(np.uint8), z, 5, cv2.INPAINT_TELEA).astype(np.float32)
        if k == 3:                                          # ciel : du bord gauche au bord droit de la fumée
            for r in range(158, y + 12):
                a_, b_ = src[r, x + 18:x + 28].mean(0), src[r, x + 156:x + 168].mean(0); u = np.linspace(0, 1, 122)[:, None]; plein[r, x + 30:x + 152] = a_ * (1 - u) + b_ * u
        q = cv2.GaussianBlur(tour.astype(np.float32), (0, 0), 3 if k == 3 else 1)[..., None]; g = g * (1 - q) + plein * q
    z = g[y:y + CH, x:x + CW]; neuf = z * (1 - fm) + T * fm
    neuf = neuf * (1 - pq) + src[y:y + CH, x:x + CW] * pq
    g[y:y + CH, x:x + CW] = neuf

# ---- bac de l'équipe
L = bois(src, 746, 900, [(634, 648), (794, 808), (951, 962)], 484, 1116); mm = np.zeros((154, 632), np.float32)
for cx, r in ((553.5, 73), (717, 73), (880.5, 73), (1040, 79)): cv2.circle(mm, (round(cx - 484), 75), r, 1, -1)
rond = cv2.GaussianBlur(mm, (0, 0), 1.6); mm[20:] = 1; mm[:16, :] *= 1; mm[:, 0] = 0; mm = cv2.GaussianBlur(mm, (0, 0), 1.6); mm *= np.clip(np.minimum(np.arange(632), 631 - np.arange(632)) / 22, 0, 1)[None]; mm = np.maximum(mm, rond)[..., None]
g[746:900, 484:1116] = g[746:900, 484:1116] * (1 - mm) + L * mm
# trait horizontal d'une ancienne retouche, au-dessus du bac
fl = cv2.GaussianBlur(g, (0, 0), sigmaX=.5, sigmaY=3); q = np.clip(1 - np.abs(np.arange(900) - 752) / 7, 0, 1)[:, None, None]; g[:, 350:1250] = (g * (1 - q) + fl * q)[:, 350:1250]
# ---- carte du Sapeur (encore enchaînée) -> carte vide du Bulldozer, sur le modèle de celle de Looping
x4, y4 = pos[4]; x6, y6 = x4 - 700, y4 - 2; carte = g[y4:y4 + CH, x4:x4 + CW].copy()
c0, c1, l0, l1 = 92, 236, 226, 258                          # texte de la plaque : effacé ligne par ligne, puis réécrit
ga, dr = carte[l0:l1, c0 - 8:c0].mean(1), carte[l0:l1, c1:c1 + 8].mean(1); u = np.linspace(0, 1, c1 - c0)[None, :, None]; carte[l0:l1, c0:c1] = ga[:, None] * (1 - u) + dr[:, None] * u + rng.normal(size=(l1 - l0, c1 - c0, 1)) * 1.2
t = Image.new('L', (CW * 4, CH * 4)); ImageDraw.Draw(t).text((164 * 4, 243 * 4), 'Bulldozer', font=ImageFont.truetype(POLICE, 26 * 4), fill=255, anchor='mm'); t = np.array(t.resize((CW, CH), Image.LANCZOS)).astype(np.float32)[..., None] / 255
carte = carte * (1 - t) + np.array([52, 32, 22], np.float32) * t
g[y6:y6 + CH, x6:x6 + CW] = g[y6:y6 + CH, x6:x6 + CW] * (1 - fm) + carte * fm
# ---- bac élargi pour 6 gobelins : le bois du milieu est étiré, les deux bouts en fer sont écartés de DX de chaque côté
DX, ss = 163, 4; av = g.copy()
def pochoir(pts, trou=None):
    i = Image.new('L', (1600 * ss, 900 * ss)); d = ImageDraw.Draw(i); d.polygon([((x + .5) * ss, (y + .5) * ss) for x, y in pts], fill=255)
    if trou: d.polygon([((x + .5) * ss, (y + .5) * ss) for x, y in trou], fill=0)
    return np.array(i.resize((1600, 900), Image.LANCZOS)).astype(np.float32)[..., None] / 255
BOUT = [(366.5,905),(366.5,867),(372,861),(392,861),(392,857),(397,854),(398,848),(403,838),(411,830),(421,826),(429,825.5),(431,822),(438,820.5),(438,809),(435.5,807),(435.5,772),(446,761),(483,761),(482,770),(480,777),(469,780),(461,786),(459,793),(459,804),(455.5,809),(455.5,869),(459,871),(461,880),(472,886),(473.5,905)]
TROU = [(415,859),(416,852),(420,846),(429,843),(431,845),(438,846),(439.5,862.5),(418,862.5),(418,860)]
z0, z1 = 450 - DX, 1150 + DX; g[763:900, z0:z1] = cv2.resize(av[763:900, 490:1110], (z1 - z0, 137), interpolation=cv2.INTER_CUBIC)
g[760:763, z0:z1] = g[760:763, z0:z1] * .5 + cv2.resize(av[760:763, 490:1110], (z1 - z0, 3)) * .5
for sens in (-1, 1):
    mir = lambda P: P if sens < 0 else [(1599 - x, y) for x, y in P]
    k = np.roll(pochoir(mir(BOUT), mir(TROU)), sens * DX, 1); g = g * (1 - k) + np.roll(av, sens * DX, 1) * k
Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(D / 'ec_gob.webp', quality=88, method=6)

# ---- panneau de la fiche
f = np.array(Image.open(D / 'ec_fiche_dessin.png').convert('RGB')); f[396:440, 334:356] = f[444:488, 334:356]      # bout de plaque resté sur le cadre
P = [(330,216),(338,208),(412,208),(410,214),(478,214),(484,206),(494,203),(502,205),(509,214),(561,214),(566,209),(566,192),(578,187),(585,173),(622,173),(625,176),(976,176),(979,173),(1015,173),(1024,186),(1034,193),(1035,206),(1041,214),
     (1091,214),(1096,206),(1105,204),(1114,205),(1122,214),(1189,214),(1187,209),(1211,209),(1218,204),(1267,204),(1274,211),(1274,260),(1270,266),(1271,295),(1264,291),(1264,701),(1269,699),(1272,703),(1272,771),(1259,784),(1190,784),
     (1192,779),(1138,779),(1131,794),(1121,804),(877,804),(866,791),(860,779),(409,779),(411,784),(345,784),(330,770),(330,701),(333,699),(336,701),(336,291),(330,294)]
S = 4; ma = Image.new('L', (1600 * S, 900 * S)); ImageDraw.Draw(ma).polygon([((x + .5) * S, (y + .5) * S) for x, y in P], fill=255); ma = np.array(ma.resize((1600, 900), Image.LANCZOS))
b = (328, 170, 1278, 808); print('panneau', b)
Image.fromarray(np.dstack([f, ma])).crop(b).save(D / 'ec_fiche.webp', quality=88, method=6)
