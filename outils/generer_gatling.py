#!/usr/bin/env python3
"""La mitrailleuse dorée de Looping niveau 6, d'après le dessin de Robin (ressources/gatling/dessin_robin.jpg).
affut.webp : la platine vissée sous la coque, elle ne bouge pas. canon.webp : bras + arme, canon remis à l'horizontale,
5 images l'une sous l'autre : le dessin tel quel (repos), puis 4 images où les six tubes tournent (un sixième de tour, en boucle).
Les deux tournent autour du même axe. Usage : python3 outils/generer_gatling.py"""
import cv2, numpy as np
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent.parent / 'ressources' / 'gatling'
AXE, PENTE, ECH = (995, 318), 8.1, .2
im = cv2.cvtColor(cv2.imread(str(D / 'dessin_robin.jpg')), cv2.COLOR_BGR2RGB); H, W = im.shape[:2]

def detourer(a):
    """fond blanc enlevé (trous compris), bords adoucis sans liseré clair"""
    a = a.astype(np.float32); m = a.min(-1); fond = (m > 232).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(fond); fond = np.isin(lab, [k for k in range(1, n) if st[k, 4] > 30]).astype(np.uint8)
    bord = cv2.dilate(fond, np.ones((7, 7), np.uint8)); al = np.where(fond > 0, 0, np.where(bord > 0, np.clip((248 - m) / 170, 0, 1), 1)).astype(np.float32)
    return np.where(bord[..., None] > 0, np.minimum(a, [58, 34, 14]), a), al
def reduire(c, al, e=ECH):
    t = (round(c.shape[1] * e), round(c.shape[0] * e)); p = cv2.resize(np.dstack([c * al[..., None], al * 255]), t, interpolation=cv2.INTER_AREA); q = p[..., 3:] / 255
    return Image.fromarray(np.clip(np.dstack([np.where(q > .004, p[..., :3] / np.maximum(q, .004), 0), p[..., 3]]) + .5, 0, 255).astype(np.uint8), 'RGBA')

# ---- la platine : plaque et trapèze ; les vis et le haut des bras partent avec l'arme
plat = np.zeros((H, W), np.uint8); cv2.fillPoly(plat, [np.array([(826, 200), (1266, 200), (1266, 248), (1214, 262), (1210, 352), (1100, 362), (985, 362), (890, 350), (868, 250), (826, 246)])], 1)
c0, a0 = detourer(im); vis = np.zeros((H, W), np.uint8)
for x, y in ((931, 313), (1060, 318)): cv2.circle(vis, (x, y), 50, 1, -1)
ca = c0.copy(); aa = a0 * plat; gr = cv2.resize(im[313 - 46:313 + 46, 931 - 46:931 + 46], None, fx=1.45, fy=1.45, interpolation=cv2.INTER_CUBIC); r = gr.shape[0] // 2   # un gros axe cache l'articulation
yy, xx = np.mgrid[-r:gr.shape[0] - r, -r:gr.shape[1] - r]; d = np.hypot(xx, yy) < r - 9; z = (slice(AXE[1] - r, AXE[1] - r + gr.shape[0]), slice(AXE[0] - r, AXE[0] - r + gr.shape[1])); ca[z][d] = gr[d]; aa[z] = np.maximum(aa[z], d)
AF = (820, 195, 1270, 395); reduire(ca[AF[1]:AF[3], AF[0]:AF[2]], aa[AF[1]:AF[3], AF[0]:AF[2]]).save(D / 'affut.webp', quality=92, method=6)

# ---- l'arme, canon à l'horizontale
M = cv2.getRotationMatrix2D(AXE, PENTE, 1); droit = lambda a, v: cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=v)
sans = im.copy(); sans[(plat > 0) & (vis == 0)] = 255; G = droit(sans, (255, 255, 255))
CY, tube = 688, G[628:681, 1700:1760].mean(1)                     # le profil d'un tube, pris dans le dessin
def barre(o, x0, x1, y, h, f):
    """un tube couché, de x0 à x1, avec son trait"""
    p = cv2.resize(tube[:, None].astype(np.float32), (1, h))[:, 0] * f; y0 = int(y - h / 2); cv2.rectangle(o, (int(x0) - 5, y0 - 5), (int(x1), y0 + h + 4), (52, 28, 12), -1); cv2.ellipse(o, (int(x0), int(y)), (17, h // 2 + 5), 0, 0, 360, (52, 28, 12), -1)
    for k in range(h): dx = int(12 * np.sqrt(max(0, 1 - ((k - h / 2) / (h / 2)) ** 2))); o[y0 + k, int(x0) - dx:int(x1)] = p[k]
def section(o, fx, rx, xm, ph):
    """les tubes entre deux bagues : fx, rx = la face d'où ils sortent ; xm = bord gauche de la bague suivante"""
    c = o.copy(); cv2.ellipse(c, (fx + 12, CY), (rx + 14, 121), 0, 0, 360, (52, 28, 12), -1); cv2.ellipse(c, (fx + 12, CY), (rx + 9, 116), 0, 0, 360, (140, 92, 36), -1); cv2.rectangle(c, (fx + 6, CY - 92), (xm + 90, CY + 92), (66, 38, 16), -1)
    for a in sorted((ph + k * np.pi / 3 for k in range(6)), key=np.cos): q = np.cos(a); barre(c, fx - rx * q, xm + 90, CY + 97 * np.sin(a), 46 + int(6 * max(0, q)), .42 if q < -.3 else .62 + .38 * min(1, max(0, q + .3)) - .16 * max(0, np.sin(a)))
    y, x = np.mgrid[0:H, 0:W]; droite = xm + 84 * (1 - np.sqrt(np.clip(1 - ((y - CY) / 142.) ** 2, 0, 1))); m = (x > fx - rx - 22) & (x < droite + 2) & (abs(y - CY) < 128); m &= (x > fx) | (((x - fx - 12) / (rx + 14.)) ** 2 + ((y - CY) / 121.) ** 2 < 1)
    o[m] = c[m]
def bouches(o, ph):
    cv2.ellipse(o, (2092, CY), (70, 121), 0, 0, 360, (150, 100, 40), -1); cv2.ellipse(o, (2092, CY), (52, 84), 0, 0, 360, (172, 118, 50), -1); o[CY - 150:CY + 150, 2166:2230] = 255
    for a in sorted((ph + k * np.pi / 3 for k in range(6)), key=np.cos):
        x, y = 2127 - 46 * np.cos(a), CY + 3 + 94 * np.sin(a); barre(o, x - 46, x, y, 50, .96); cv2.ellipse(o, (int(x), int(y)), (23, 31), 0, 0, 360, (52, 28, 12), -1); cv2.ellipse(o, (int(x), int(y)), (19, 27), 0, 0, 360, (214, 158, 66), -1); cv2.ellipse(o, (int(x) + 1, int(y)), (12, 18), 0, 0, 360, (40, 20, 10), -1)
CA = (560 - 120, 250, 2240, 1310); P0 = np.radians(-17); f = []
for k in range(5):
    o = G.copy()
    if k:
        ph = P0 + (k - 1) * np.pi / 12
        section(o, 1335, 58, 1503, ph); section(o, 1622, 45, 1853, ph); section(o, 1950, 42, 1984, ph); bouches(o, ph)
    f.append(reduire(*[v[CA[1]:CA[3], CA[0]:CA[2]] for v in detourer(o)]))
l, h = f[0].size; s = Image.new('RGBA', (l, h * 5))
for k, i in enumerate(f): s.paste(i, (0, k * h))
s.save(D / 'canon.webp', quality=90, method=6)
print('affut', Image.open(D / 'affut.webp').size, 'axe', [round((AXE[i] - AF[i]) * ECH, 1) for i in (0, 1)], '| canon', (l, h), 'axe', [round((AXE[i] - CA[i]) * ECH, 1) for i in (0, 1)], 'bouche', [round((v - CA[i]) * ECH, 1) for i, v in enumerate((2150, CY))])
