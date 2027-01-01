#!/usr/bin/env python3
"""Sépare le sol peint de chaque château (ressources/fortN_dessin.png) et refait une base par monde.
Sorties : ressources/fortN.webp (château sans sol) et ressources/base<N>_<monde>.webp (sol du monde, bord fondu,
congères ou cendres contre le mur), à poser par-dessus au même endroit."""
import numpy as np, cv2, sys
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
RES = Path(__file__).resolve().parent.parent / 'ressources'
# pied du mur de chaque château, de gauche à droite, relevé sur les dessins
PIED = [
 [0,352,20,356,66,366,112,376,140,392,170,390,195,390,215,376,270,348,286,346,340,306,374,300,400,284,412,274,418,256,475,240],
 [0,452,14,478,34,480,60,470,115,494,122,518,140,518,160,512,190,512,212,506,226,506,250,472,280,470,284,448,338,424,355,420,400,398,430,380,440,360,471,340],
 [0,498,16,520,44,534,60,522,120,550,130,572,148,572,162,560,190,562,212,556,262,520,284,522,290,494,345,466,362,464,390,466,402,448,436,428,440,410,460,400],
 [0,440,20,448,40,466,142,492,150,512,210,538,265,508,290,482,300,456,345,446,365,444,398,440,447,424,449,372,490,360],
 [0,326,28,350,33,372,80,390,92,392,130,402,150,420,200,442,255,470,308,448,326,418,370,404,388,396,400,398,452,380,458,344,490,330],
 [0,330,26,350,30,376,82,398,94,394,130,414,150,424,200,446,256,474,308,456,332,428,370,408,392,400,406,398,456,382,460,346,490,330]]
# piquets et étais en bois peints au pied des murs : leur couleur ressemble au sable, on les protège (x0, y0, x1, y1)
BOIS = [[(138, 318, 172, 404), (262, 290, 290, 352), (352, 236, 380, 304)], [(208, 436, 340, 536), (380, 356, 471, 430), (116, 410, 160, 526), (10, 380, 60, 490), (185, 410, 232, 512), (245, 392, 286, 476)],
        [(208, 484, 340, 582), (392, 396, 460, 474), (120, 484, 166, 578), (16, 450, 60, 538), (250, 446, 290, 528), (50, 524, 104, 562)],
        [(6, 446, 112, 520), (100, 464, 194, 564), (224, 460, 358, 566), (404, 348, 490, 460)],
        [(10, 322, 40, 374), (96, 392, 180, 452), (172, 410, 246, 490), (268, 410, 380, 490), (418, 322, 490, 412)],
        [(10, 326, 40, 376), (96, 394, 180, 454), (172, 412, 246, 492), (268, 412, 380, 492), (418, 324, 490, 414)]]
# petits piquets en bois peints, à retirer : la zone devient du sol (x0, y0, x1, y1, tout effacer même au-dessus du pied du mur)
ENLEVE = [[], [(198, 440, 346, 542, 0), (380, 372, 490, 432, 0), (430, 350, 490, 432, 1)], [(194, 484, 342, 590, 0), (392, 410, 490, 476, 0), (430, 360, 490, 490, 1)],
          [(400, 340, 490, 470, 0), (449, 330, 490, 470, 1)], [(400, 380, 490, 420, 0), (458, 310, 490, 420, 1), (0, 310, 27, 380, 1)], [(400, 382, 490, 420, 0), (460, 312, 490, 420, 1), (0, 312, 26, 380, 1)]]
MONDE = [None, ('150f12', '463331', '745449'), ('4d6888', 'a9c0da', 'f6faff'), None]
C = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
G = np.random.default_rng(4).random((128, 128)).astype(np.float32)
def bruit(x, y):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    g = lambda i, j: G[(yi + j) & 127, (xi + i) & 127]
    return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
def pas(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def separe(k):
    im = np.array(Image.open(RES / f'fort{k}_dessin.png').convert('RGBA')); H, W = im.shape[:2]; a = im[..., 3]
    hsv = cv2.cvtColor(im[..., :3], cv2.COLOR_RGB2HSV); h, s, v = hsv[..., 0] * 2., hsv[..., 1] / 255., hsv[..., 2] / 255.
    p = np.array(PIED[k], float).reshape(-1, 2); pied = np.interp(np.arange(W), p[:, 0], p[:, 1]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = yy - pied[None]
    sable = (h >= 27) & (h < 50) & (s > .30) & (v > .52); herbe = (h >= 44) & (h < 110) & (s > .30) & (v > .12)
    boisz = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in BOIS[k]: boisz[y0:y1, x0:x1] = True
    large = (h >= 24) & (h < 64) & (s > .22) & (v > .22) & (d > 3) & ~boisz        # sable à l'ombre, miettes
    if k < 3: large &= d > 7
    sable = (sable & (v > .60) & (s < .66)) if k < 3 else sable
    pointes = np.zeros((H, W), bool); ote = np.zeros((H, W), bool)
    for x0, y0, x1, y1, tout in ENLEVE[k]: z = np.zeros((H, W), bool); z[y0:y1, x0:x1] = True; ote |= z & (a > 0) & (d > (-99 if tout else 1))
    sable = sable & ~pointes | large
    sol = (a > 20) & ((d > -1) & (sable | herbe) | (d > -13) & herbe & (h > 52) & (s > .34))
    pale = (a > 20) & (d > 6) & (im[..., :3].min(-1) > 205); sol |= pale     # restes blancs du détourage
    sol = nd.binary_closing(sol, np.ones((3, 3)), iterations=2) & (a > 20) & (d > -13)
    lab, n = nd.label(sol); t = np.bincount(lab.ravel()); t[0] = 0; sol = t[lab] > 60
    # petits trous (traits d'herbe, fissures) rendus au sol ; les pierres et les piquets restent
    lab, n = nd.label((a > 20) & (d > 1) & ~sol); t = np.bincount(lab.ravel()); t[0] = 9999; sol |= (t[lab] < 45) & ~pointes & ~(boisz & (k > 2) & (v < .5)); sol &= ~pointes
    # vieux contour du sol, le long du bord extérieur : on garde seulement ce qui est épais (pierres, piquets)
    dist = cv2.distanceTransform((a > 60).astype(np.uint8), cv2.DIST_L2, 5); reste = (a > 0) & ~sol & (d > 1)
    epais = nd.binary_dilation(nd.binary_opening(reste, np.ones((4, 4))), iterations=2)
    sol |= reste & ~epais & (((dist < 9) | (d > 6) & (k < 3)) & ~boisz | (dist < 2.5))
    # liseré de sable resté autour des piquets en acier
    sol |= boisz & (k > 2) & nd.binary_dilation(sol, iterations=2) & (h > 24) & (h < 62) & (s > .34) & (a > 0)
    if ote.any():
        plein = (ote & ~(sable | herbe) | nd.binary_dilation(ote & (h < 34) & (v < .75), iterations=2) & ote).astype(np.uint8)
        im[..., :3] = np.where(ote[..., None], cv2.inpaint(im[..., :3], nd.binary_dilation(plein, iterations=2).astype(np.uint8), 7, cv2.INPAINT_TELEA), im[..., :3]); sol |= ote
        im[..., 3] = np.where(ote & (d < 0), 0, im[..., 3])
    return im, sol, d, xx, yy

def fait(k):
    im, sol, d, xx, yy = separe(k); a = im[..., 3].astype(np.float32); H, W = a.shape; rgb = im[..., :3].astype(np.float32)
    m = cv2.GaussianBlur(nd.binary_dilation(sol, iterations=1).astype(np.float32), (0, 0), .8) * (a > 8)
    fort = im.copy(); bordure = cv2.distanceTransform((a > 60).astype(np.uint8), cv2.DIST_L2, 5) < 5
    fort[..., 3] = np.where(nd.binary_erosion(sol, iterations=1, border_value=1) | sol & bordure | (a < 60) & (d > 1) & nd.binary_dilation(sol, iterations=4), 0, a)
    # liseré clair du détourage, sous le mur
    bord = (a > 0) & ~nd.binary_erosion(a > 60, iterations=2, border_value=1) & (d > -4); fort[..., 3][bord & (rgb.min(-1) > 120) & ~sol] = 0
    Image.fromarray(fort).save(RES / f'fort{k}.webp', quality=90, method=6)
    # le bord extérieur se fond dans le décor
    dist = cv2.distanceTransform((a > 60).astype(np.uint8), cv2.DIST_L2, 5)
    dist = np.where(xx < 3, 99, dist); large = 30 + 26 * bruit(xx / 17, yy / 11)
    fondu = pas(0, 1, (dist - 3) / large)
    lum = (rgb @ np.float32([.3, .59, .11])) / 190.
    hsv = cv2.cvtColor(im[..., :3], cv2.COLOR_RGB2HSV); vert = pas(44, 56, hsv[..., 0] * 2.)[..., None]
    piquet = (~sol) & (d > 2) & (a > 60); pierre = nd.binary_opening(piquet, cv2.getStructuringElement(2, (11, 9)).astype(bool)); pierre = nd.binary_dilation(pierre, iterations=2) & piquet
    for w in range(6):
        if w == 0: c = rgb.copy()
        elif w == 4:                                                     # mines : terre battue sombre, mousse éteinte
            c = rgb * (1 - vert) * np.float32([.78, .70, .62]) + rgb * vert * np.float32([.72, .80, .62])
        elif w == 5: c = rgb * (1 - vert) * np.float32([1.0, .93, .82]) + rgb * vert * np.float32([.86, 1.0, .70])
        elif w == 3: c = rgb * (1 - vert) * np.float32([.93, .84, .78]) + rgb * vert * np.float32([.72, .98, .72])
        else:
            c0, c1, c2 = map(C, MONDE[w]); l = np.clip(lum + (.06 if w == 2 else 0), 0, 1)[..., None]
            c = np.where(l < .5, c0 + (c1 - c0) * l * 2, c1 + (c2 - c1) * (l * 2 - 1))
            n = bruit(xx / 26, yy / 9)[..., None] * .6 + bruit(xx / 7, yy / 4)[..., None] * .4
            c = c * (.90 + .2 * n) if w == 1 else c * (1 - .10 * n) + C('8fb0d6') * .10 * n
            c = c * (1 - .28 * vert * (w == 1))                          # l'herbe est brûlée
        al = m * fondu
        if w in (1, 2):
            # neige ou cendre amoncelée contre le mur
            x = xx[0]; haut = (7.5 if w == 2 else 5) * (.45 + 1.1 * bruit(x / 21 + k * 7, x * 0 + 3.3)) + 2.5 * bruit(x / 6, x * 0 + 9.1)
            bas = 7 + 5 * bruit(x / 15, x * 0 + 5.5); q = (d + haut[None]) / (haut + bas)[None]         # 0 en haut du tas, 1 en bas
            tas = pas(0, .10, q) * (1 - pas(.72, 1, q)) * ~nd.binary_dilation(piquet & (d > 5), iterations=1) * (a > 60)
            tas = cv2.GaussianBlur(tas.astype(np.float32), (0, 0), .7)
            relief = np.clip(1.08 - q * .62 + .16 * (bruit(xx / 9, yy / 5) - .5), 0, 1)[..., None]
            ct = (C('8daccd') + (C('ffffff') - C('8daccd')) * relief) if w == 2 else (C('241a1b') + (C('7c6058') - C('241a1b')) * relief)
            trait = (pas(-.10, -.02, q) * (1 - pas(.0, .07, q)) * (a > 60))[..., None]
            ct = ct * (1 - .55 * trait) + (C('4a6a92') if w == 2 else C('120c0e')) * .55 * trait
            c = c * (1 - tas[..., None]) + ct * tas[..., None]; al = np.maximum(al, tas)
        if w == 2:                                                       # les pierres sont coiffées de neige
            ep = 5; coiffe = pierre & ~np.roll(pierre, ep, 0); coiffe = cv2.GaussianBlur(coiffe.astype(np.float32), (0, 0), .9)
            c = c * (1 - coiffe[..., None]) + C('f4f9ff') * coiffe[..., None]; al = np.maximum(al, coiffe)
        if w == 1:                                                       # quelques braises
            r = np.random.default_rng(k); ys, xs = np.where(sol & (fondu > .3) & (d > 9)); e = np.zeros((H, W), np.float32)
            pris = []
            for i in r.permutation(len(ys)):
                if len(pris) < 11 and all(np.hypot(ys[i] - q, xs[i] - z) > 26 for q, z in pris): pris.append((ys[i], xs[i])); e[ys[i], xs[i]] = 1
            c = c + (cv2.GaussianBlur(e, (0, 0), 1.1) * 6)[..., None] * C('ff7a1c') + (cv2.GaussianBlur(e, (0, 0), 6) * 45)[..., None] * C('c23a08') * .7
        o = np.dstack([np.clip(c, 0, 255), np.clip(al, 0, 1) * 255 * (a / 255 if w == 0 else 1)]).astype(np.uint8)
        Image.fromarray(o[HAUT[k]:]).save(RES / f'base{k}_{w}.webp', quality=84, method=6)

HAUT = [236, 330, 380, 350, 300, 300]                                    # première ligne gardée de chaque base
if __name__ == '__main__':
    for k in map(int, sys.argv[1:] or range(6)): fait(k)
