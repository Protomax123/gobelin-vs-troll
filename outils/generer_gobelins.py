#!/usr/bin/env python3
"""Découpe les planches des 5 gobelins (6 niveaux chacun) et calcule leur relief pour le rendu 3D du jeu.
Entrée : ressources/gobelins/planche_<id>.jpg (dessins Gemini de Robin).
Sorties, dans ressources/gobelins/ : <id><n>.webp (dessin détouré, sans flamme, hélice ni élastique),
<id><n>_r.webp (relief en gris : hauteur | normale x | normale y), rotor<n>_<k>.webp, souffle<n>.webp, vol<n>.webp,
et points.json (ancrages : pieds, bouche, canons, mèches, moyeux, attaches des élastiques)."""
import json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from scipy import ndimage as nd
D = Path(__file__).resolve().parent.parent / 'ressources' / 'gobelins'
E = .62                                  # échelle des planches vers le jeu
HMAX = 90.                               # hauteur du relief correspondant à 255
BOITES = {
 'fronde': [(287, 60, 885, 706), (985, 55, 1622, 706), (1680, 55, 2366, 708), (276, 755, 928, 1422), (964, 770, 1670, 1422), (1650, 722, 2384, 1422)],
 'kamikaze': [(330, 120, 768, 692), (1066, 80, 1536, 692), (1768, 100, 2240, 692), (284, 780, 836, 1390), (996, 755, 1578, 1390), (1788, 712, 2302, 1390)],
 'helico': [(140, 74, 742, 706), (890, 64, 1640, 702), (1740, 106, 2510, 700), (62, 772, 852, 1392), (886, 780, 1675, 1394), (1680, 766, 2520, 1394)],
 'cracheur': [(195, 60, 770, 704), (945, 30, 1640, 704), (1785, 30, 2530, 704), (100, 700, 862, 1426), (880, 670, 1700, 1428), (1652, 630, 2576, 1430)],
 'bazooka': [(196, 85, 790, 692), (922, 100, 1600, 688), (1706, 86, 2436, 690), (130, 768, 854, 1408), (906, 730, 1680, 1408), (1718, 736, 2496, 1410)]}
# flamme : contour, puis partie du corps cachée derrière (à reconstituer), puis point de départ
FLAMME = [
 ([500,322,508,311,538,294,556,282,575,268,600,230,590,60,770,60,770,250,680,285,640,286,585,292,545,312,512,326], [500,322,508,311,537,293,529,318,512,327], (508,318)),
 ([1340,294,1350,282,1383,264,1415,247,1424,215,1440,180,1440,30,1660,20,1660,240,1560,264,1450,287,1400,285,1352,301], [1340,294,1350,282,1384,263,1377,293,1352,302], (1349,290)),
 ([2170,284,2184,272,2230,248,2262,232,2275,200,2300,160,2300,20,2540,20,2540,250,2400,277,2300,270,2240,278,2188,294], [2170,284,2184,272,2231,247,2222,284,2188,295], (2183,281)),
 ([480,1028,492,1012,527,988,552,975,562,950,600,920,600,700,870,700,870,1010,700,1004,590,1008,540,1020,495,1037], [480,1028,492,1012,528,987,518,1026,495,1038], (490,1023)),
 ([1250,1032,1268,1008,1325,984,1350,965,1386,942,1372,880,1362,760,1380,660,1700,660,1700,1012,1500,1014,1420,1002,1350,1020,1300,1036,1262,1046], [1250,1032,1268,1008,1322,986,1348,966,1344,1012,1330,1026,1300,1038,1262,1046], (1270,1026)),
 ([2126,1042,2140,1020,2235,985,2262,965,2290,930,2330,880,2345,800,2390,690,2430,620,2580,620,2580,1065,2430,1036,2330,1032,2240,1022,2190,1038,2150,1052], [2126,1042,2140,1020,2225,986,2250,972,2250,1012,2215,1032,2150,1050], (2146,1034))]
# lance-pierre : poche, attache gauche, attache droite, fin et reprise de l'élastique droit derrière la fourche, épaisseur
ELAST = [((648,270),(757,158),(843,166),(769,206),(794,193),15), ((1302,312),(1470,164),(1568,162),(1484,209),(1511,194),17), ((2008,308),(2190,160),(2303,154),(2203,198),(2234,184),30),
         ((580,1018),(748,868),(874,860),(769,914),(802,897),17), ((1288,1040),(1463,857),(1590,860),(1483,926),(1524,901),17), ((2023,1018),(2194,871),(2306,870),(2203,922),(2234,906),18)]
# rotors : cx, cy, rx, ry, demi-largeur du mât, arrière (1 = petite hélice de queue)
ROTOR = [[(428,145,292,79,26,0)], [(1248,137,316,84,27,0), (953,323,62,80,13,1)], [(1945,156,184,55,16,0), (2342,225,177,53,16,0), (1802,345,57,79,13,1)],
         [(313,829,241,66,22,0), (674,887,200,56,16,0)], [(1262,857,344,90,31,0)], [(2072,856,340,90,36,0)]]
MECHE = [[(400,226)], [(1513,208)], [(1835,204)], [(368,894)], [(1424,800),(1052,944),(1519,1288)], [(1962,736)]]
BORD = [(563,312,150,34), (1285,322,165,38), (2008,308,160,38), (560,1034,172,34), (1290,1014,170,34), (2005,1040,185,30)]   # bord avant du tonneau
CANON = [((745,238),(232,386)), ((1552,235),(958,366)), ((2392,208),(2150,262)), ((800,908),(172,992)), ((1590,935),(952,950)), ((2425,905),(1758,942))]
PIEDS = {'fronde': [(505,690),(1250,690),(1985,692),(520,1405),(1250,1405),(1980,1405)], 'cracheur': [(390,684),(1210,684),(2060,684),(370,1408),(1180,1410),(2040,1412)],
         'bazooka': [(455,674),(1265,672),(2040,674),(430,1392),(1230,1392),(2040,1394)], 'kamikaze': [(563,684),(1285,684),(2010,684),(575,1382),(1290,1382),(2005,1382)],
         'helico': [(480,690),(1290,690),(2110,690),(500,1382),(1290,1384),(2110,1384)]}

def poly(pts, forme, ep=0):
    m = np.zeros(forme, np.uint8); q = np.array(pts, np.int32).reshape(-1, 2)
    if ep: cv2.polylines(m, [q], False, 255, ep)
    else: cv2.fillPoly(m, [q], 255)
    return m > 0

def blades(k, r, forme, large=1.):
    """zone des pales : l'ellipse, sans le mât ni ce qui se trouve dessous"""
    cx, cy, rx, ry, w, queue = r; yy, xx = np.mgrid[0:forme[0], 0:forme[1]]; dx, dy = xx - cx, yy - cy
    m = (dx / (rx * large)) ** 2 + (dy / (ry * large)) ** 2 < 1
    if queue: return m & (np.hypot(dx, dy) > w) & ~((dx > 0) & (abs(dy) < 15))
    m &= abs(dx) > w
    if k == 0: m &= ~((abs(dx) < 58) & (yy > 170)) & ~((dx > 0) & (yy > 175))
    if k == 1: m &= ~((abs(dx) < 62) & (yy > 198))
    if k in (4, 5): m &= ~((abs(dx) < 88) & (yy > 884)) & ~((dx > 60) & (dx < 190) & (yy > 903))
    return m

def detoure(im, seuil=238):
    m = im.min(-1).astype(int); sat = im.max(-1).astype(int) - m
    clair = (m > 224) & (sat < 16); lab, _ = nd.label(clair)
    bord = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]); fond = np.isin(lab, bord[bord > 0])
    l2, _ = nd.label((m > 243) & (sat < 8) & ~fond); t = np.bincount(l2.ravel()); graines = (t[l2] > 45) & (l2 > 0)
    dans = np.unique(lab[graines]); fond |= np.isin(lab, dans[dans > 0])                     # trous blancs entre bras, câbles, patins
    fg = nd.binary_opening(~fond, iterations=1)
    return nd.binary_erosion(fg, iterations=2)

def plus_gros(a):
    lab, _ = nd.label(nd.binary_dilation(a, iterations=2)); t = np.bincount(lab.ravel()); t[0] = 0
    return a & (lab == t.argmax())

def sans_blanc(im, m, gain=1.25):
    """rend la transparence d'un dessin posé sur du blanc (flammes, pales floues)"""
    f = im.astype(np.float32); a = np.clip((250 - f.min(-1)) / 250 * gain, 0, 1) * m
    c = np.where(a[..., None] > .02, (f - 255 * (1 - a[..., None])) / np.maximum(a, .02)[..., None], 0)
    return np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8)

def reduit(rgba, b, e=E):
    c = rgba[b[1]:b[3], b[0]:b[2]].astype(np.float32); c[..., :3] *= c[..., 3:] / 255
    s = (max(1, round((b[2] - b[0]) * e)), max(1, round((b[3] - b[1]) * e))); c = cv2.resize(c, s, interpolation=cv2.INTER_AREA); a = c[..., 3:]
    c[..., :3] = np.where(a > 1, c[..., :3] * 255 / np.maximum(a, 1), 0); return np.clip(c, 0, 255)

def dome(d, r): return np.sqrt(np.clip(1 - (1 - np.minimum(d, r) / r) ** 2, 0, 1)) * r

def relief(c, id_):
    """gonfle la silhouette, puis chaque morceau cerné d'encre, puis les petits détails"""
    a = c[..., 3] > 110; rgb = c[..., :3]; L = rgb @ np.float32([.3, .59, .11]); p = np.pad(a.astype(np.uint8), 1)
    d1 = cv2.distanceTransform(p, cv2.DIST_L2, 5)[1:-1, 1:-1]; gros = cv2.GaussianBlur(dome(d1, 62), (0, 0), 4)
    encre = L < 50; seg = (a & ~encre).astype(np.uint8); d2 = cv2.distanceTransform(np.pad(seg, 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    moyen = cv2.GaussianBlur(dome(d2, 15).astype(np.float32), (0, 0), 1.6)
    Lm = np.where(a, L, 0); flou = cv2.GaussianBlur(Lm, (0, 0), 7) / np.maximum(cv2.GaussianBlur(a.astype(np.float32), (0, 0), 7), .05)
    fin = cv2.GaussianBlur(np.where(a, L - flou, 0).astype(np.float32), (0, 0), 1.1) * .045
    h = gros * .85 + moyen * 1.05 + fin
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, gy, np.full_like(gx, .85)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    creux = np.clip((cv2.GaussianBlur(h, (0, 0), 9) - h) / 13, 0, 1) * a
    # l'encre intérieure s'adoucit et les creux s'assombrissent : l'ombre remplace le trait
    dedans = cv2.GaussianBlur((encre & (d1 > 5)).astype(np.float32), (0, 0), .8)[..., None]
    voisin = cv2.GaussianBlur(np.where(seg[..., None] > 0, rgb, 0), (0, 0), 4) / np.maximum(cv2.GaussianBlur(seg.astype(np.float32), (0, 0), 4), .05)[..., None]
    out = rgb * (1 - .42 * dedans) + voisin * .5 * .42 * dedans; out = out * (1 - .22 * creux[..., None])
    prof = cv2.GaussianBlur(gros + moyen * .5, (0, 0), 3); prof = np.where(a, prof, 0)
    for _ in range(14): prof = np.where(a, prof, cv2.dilate(prof, np.ones((3, 3))))           # le bord ne s'effondre pas hors du dessin
    return np.dstack([np.clip(out, 0, 255), c[..., 3]]), prof, n

def webp(a, nom, q=86):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(D / (nom + '.webp'), quality=q, method=6)

def main(ids):  # noqa
    pts = json.loads((D / 'points.json').read_text()) if (D / 'points.json').exists() else {}
    for id_ in ids:
        im = np.array(Image.open(D / f'planche_{id_}.jpg').convert('RGB')); F = im.shape[:2]; pts[id_] = []
        tourne = np.array(Image.open(D / 'planche_helico_t.jpg').convert('RGB')) if id_ == 'helico' else None
        for k, b in enumerate(BOITES[id_]):
            src = im.copy(); rel = lambda p: [round((p[0] - b[0]) * E, 1), round((p[1] - b[1]) * E, 1)]
            info = dict(pied=rel(PIEDS[id_][k]))
            zone = np.zeros(F, bool); zone[b[1]:b[3], b[0]:b[2]] = True
            if id_ == 'fronde':
                p, g, dr, fin, rep, ep = ELAST[k]
                m = poly([p, g], F, ep) | poly([p, fin], F, ep) | poly([rep, dr], F, ep)
                cv2_m = np.zeros(F, np.uint8); cv2.circle(cv2_m, p, 25 if k in (0, 1, 2) else 24, 255, -1); m |= cv2_m > 0
                m = nd.binary_dilation(m, iterations=2); plein = (src.min(-1) < 215) & ~m
                part = cv2.GaussianBlur(plein.astype(np.float32), (0, 0), 13) / np.maximum(cv2.GaussianBlur((~m).astype(np.float32), (0, 0), 13), .02)
                src[m & (part < .56)] = 255; m &= part >= .56
                src = cv2.inpaint(src, m.astype(np.uint8), 5, cv2.INPAINT_TELEA)
                info |= dict(poche=rel(p), g=rel(g), d=rel(dr), cache=[round((fin[0] - p[0]) / (dr[0] - p[0]), 3), round((rep[0] - p[0]) / (dr[0] - p[0]), 3)])
            if id_ == 'cracheur':
                pf, pd, dep = FLAMME[k]; mf = poly(pf, F); md = poly(pd, F)
                fl = sans_blanc(src, mf & zone, 1.9)
                dur = nd.binary_fill_holes(fl[..., 3] > 120); dur = cv2.GaussianBlur(nd.binary_erosion(dur, iterations=5).astype(np.float32), (0, 0), 3)[..., None]
                fl = np.dstack([fl[..., :3] * (1 - dur) + src * dur, np.maximum(fl[..., 3], 255 * dur[..., 0])]).astype(np.uint8)
                # dans la bouche et devant l'épaule, on ne garde que le feu
                hsv = cv2.cvtColor(src, cv2.COLOR_RGB2HSV); v = hsv[..., 2] / 255.; s = hsv[..., 1] / 255.
                feu = np.clip((v - .72) / .2, 0, 1) if k < 5 else np.clip((v - .5) / .3, 0, 1)
                if k < 4: feu = feu * np.clip((s - .12) / .12, 0, 1)                     # pas le fond blanc entre les dents
                fl[..., 3] = np.where(md, 255 * cv2.GaussianBlur(feu.astype(np.float32), (0, 0), 1.5), fl[..., 3])
                fl[..., :3] = np.where(md[..., None], src, fl[..., :3])
                hf = cv2.cvtColor(fl[..., :3], cv2.COLOR_RGB2HSV); hh = hf[..., 0] * 2.
                if k == 5: fl[..., 3] = np.where((hh > 4) & (hh < 70) & (hf[..., 1] > 40), 0, fl[..., 3])
                if k == 4: fl[..., 3] = np.where((hf[..., 2] < 90) & ~md, 0, fl[..., 3]); fl[..., 3] *= nd.binary_dilation(plus_gros(fl[..., 3] > 60), iterations=8).astype(np.uint8)
                if k == 5: fl[..., 3] = (fl[..., 3] * np.clip((2572 - np.mgrid[0:F[0], 0:F[1]][1]) / 150, 0, 1)).astype(np.uint8)
                src[mf & ~md] = 255
                src = cv2.inpaint(src, nd.binary_dilation(md, iterations=2).astype(np.uint8), 6, cv2.INPAINT_TELEA)
                if k == 3: src[690:842, 0:272] = 255; src[690:828, 235:380] = 255                 # la fumée est animée par le jeu
                h = hsv[..., 0] * 2; autour = nd.binary_dilation(mf, iterations=26) & ~nd.binary_dilation(md, iterations=3)
                if k == 5: src[autour & (h > 245) & (h < 325) & (s > .16)] = 255
                if k == 4: src[autour & (h > 180) & (h < 250) & (s > .22) & (v > .5) & (np.mgrid[0:F[0], 0:F[1]][1] > 1345)] = 255
                if k < 4: src[autour & ((h < 50) | (h > 340)) & (v > .72) & (s > .1) & (np.mgrid[0:F[0], 0:F[1]][1] > dep[0] + 66)] = 255
                ys, xs = np.where((fl[..., 3] > 12)); fb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
                webp(reduit(fl, fb, .5), f'souffle{k + 1}', 84)
                info |= dict(bouche=rel(dep), souffle=[round((dep[0] - fb[0]) * .5, 1), round((dep[1] - fb[1]) * .5, 1), round(.5 / E, 4)])
                if k == 3: info['cheminees'] = [rel((228, 842)), rel((343, 830))]
            if id_ == 'helico':
                info['rotors'] = []
                for j, r in enumerate(ROTOR[k]):
                    m = blades(k, r, F, 1.); m2 = m & (tourne.min(-1) < 252)
                    if k == 3: autre = ROTOR[3][1 - j]; yy, xx = np.mgrid[0:F[0], 0:F[1]]; m2 &= ((xx - r[0]) / r[2]) ** 2 + ((yy - r[1]) / r[3]) ** 2 < ((xx - autre[0]) / autre[2]) ** 2 + ((yy - autre[1]) / autre[3]) ** 2
                    bx = (r[0] - r[2], r[1] - r[3], r[0] + r[2], r[1] + r[3]); q = reduit(sans_blanc(tourne, m2, 1.35), bx); mm = reduit(np.dstack([tourne, m2.astype(np.uint8) * 255]), bx)[..., 3]
                    if k != 3 or True: mir = q[:, ::-1]; ell = reduit(np.dstack([tourne, blades(k, (*r[:4], 0 if r[5] else r[4], 0), F).astype(np.uint8) * 255]), bx)[..., 3]; yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]]; trou = (mm < 128) & (abs(xx - q.shape[1] / 2) > r[4] * E) & ((k in (4, 5)) & (yy > q.shape[0] * .74) | (r[5] == 1)); q = np.where(trou[..., None], mir, q)
                    if r[5]: v180 = q[::-1, ::-1]; q = np.where((q[..., 3:] < 20) & (v180[..., 3:] > 20), v180, q)
                    webp(q, f'rotor{k + 1}_{j}', 84)
                    info['rotors'].append(rel((r[0], r[1])) + [round(r[2] * E, 1), round(r[3] * E, 1), r[5]])
                    src[blades(k, r, F, 1.04)] = 255
                if k == 2: src[200:300, 1780:1892] = 255
            if id_ == 'kamikaze': info['meches'] = [rel(p) for p in MECHE[k]]
            if id_ == 'bazooka': info |= dict(canon=rel(CANON[k][0]), arriere=rel(CANON[k][1]))
            a = plus_gros(detoure(np.where(zone[..., None], src, 255).astype(np.uint8)))
            c = reduit(np.dstack([src, a.astype(np.uint8) * 255]), b)
            coul, prof, n = relief(c, id_); webp(coul, f'{id_}{k + 1}', 87)
            d2 = (c.shape[1] // 2, c.shape[0] // 2)
            planes = [cv2.resize(x_.astype(np.float32), d2, interpolation=cv2.INTER_AREA) for x_ in (prof / HMAX * 255, n[..., 0] * 127.5 + 127.5, n[..., 1] * 127.5 + 127.5)]
            webp(np.hstack(planes), f'{id_}{k + 1}_r', 82)
            if id_ == 'kamikaze':
                cx, cy, rx, ry = BORD[k]; yy, xx = np.mgrid[0:F[0], 0:F[1]]; lim = cy + ry * np.sqrt(np.clip(1 - ((xx - cx) / rx) ** 2, 0, 1)); vm = a & (yy < lim) & ((abs(xx - cx) < rx) | (yy < cy - 30))
                vm = plus_gros(vm); vb = np.where(vm); vb = (vb[1].min(), vb[0].min(), vb[1].max() + 1, vb[0].max() + 1); webp(reduit(np.dstack([src, vm.astype(np.uint8) * 255]), vb, .42), f'vol{k + 1}', 84)
            info['t'] = [c.shape[1], c.shape[0]]; pts[id_].append(info)
        print(id_, [i['t'] for i in pts[id_]], flush=True)
    (D / 'points.json').write_text(json.dumps(pts, separators=(',', ':')))
if __name__ == '__main__': main(sys.argv[1:] or list(BOITES))
