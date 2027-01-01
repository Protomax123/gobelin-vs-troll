#!/usr/bin/env python3
"""Gobelin bulldozer, à partir de la planche de Robin (ressources/gobelins/planche_bulldozer.jpg, 6 niveaux).
Pour chaque niveau : bulldozer<n>.webp, 4 images où seules les roues ou les chenilles tournent (le reste est rigide), et son relief
bulldozer<n>_r.webp. Les mesures (bulldozer.json) sont à reporter dans P3.bulldozer et ENGIN dans le jeu."""
import json, cv2, numpy as np
from PIL import Image
from scipy import ndimage as nd
import generer_trolls as gt
from generer_gobelins import D, detoure, plus_gros
NB = 4
# boîte, pieds (milieu des roues, au sol), fond du godet, tête (x, y, rayon), échelle (unités d'écran par pixel), pot d'échappement
B = [((150, 165, 795, 668), (330, 640), 690, (405, 275, 135), .232, None), ((920, 98, 1665, 670), (1150, 645), 1545, (1240, 225, 150), .225, (1000, 285)),
     ((1728, 95, 2520, 670), (1960, 640), 2385, (2060, 215, 150), .225, (1815, 258)), ((85, 775, 866, 1375), (300, 1338), 730, (410, 895, 150), .225, (170, 915)),
     ((890, 765, 1702, 1388), (1115, 1338), 1560, (1240, 885, 155), .228, (1012, 845)), ((1715, 722, 2546, 1388), (1938, 1338), 2410, (2062, 865, 165), .232, (1815, 835))]
# flancs des roues : centre et rayons
ROUES = [[(209, 561, 42, 50), (429, 596, 38, 50)], [(1003, 546, 66, 84), (1259, 583, 56, 68)], [(1807, 538, 66, 84), (2063, 575, 57, 68)], [(191, 1179, 32, 36)], [(1006, 1162, 32, 38)], [(1833, 1158, 32, 38)]]
# ligne médiane de la chenille (niveau 4), dans le sens de la marche : x, y, demi-largeur, longueur d'un patin
CH = np.array([(104, 1258, 15, 24), (104, 1224, 15, 24), (117, 1187, 15, 25), (138, 1149, 15, 27), (172, 1128, 13, 30), (239, 1139, 17, 33), (303, 1173, 17, 35), (367, 1207, 18, 36), (420, 1226, 22, 34), (455, 1240, 32, 28),
      (462, 1266, 36, 25), (460, 1293, 36, 24), (444, 1317, 28, 24), (412, 1336, 12, 26), (377, 1338, 9, 27), (303, 1328, 9, 27), (228, 1315, 9, 27), (159, 1302, 9, 26), (122, 1286, 12, 25)], np.float32)
CHENILLES = {3: CH, 4: CH * [1, 1.127, 1, 1] + [815.5, 1162 - 1179 * 1.127, 0, 0], 5: CH * [.98, 1.127, 1, 1] + [1833 - 191 * .98, 1158 - 1179 * 1.127, 0, 0]}
CACHE = {3: [(205, 1090, 335, 1152), (395, 1120, 520, 1196)], 4: [(1030, 1060, 1145, 1136)], 5: [(1850, 1060, 1970, 1136)]}       # carrosserie devant la chenille

TROUS = {0: [(380, 330, 700, 520)], 3: [(195, 850, 350, 1000), (480, 880, 520, 990)], 5: [(1880, 840, 1975, 960)]}

def roue(im, r, a):
    """fait tourner les détails du flanc ; l'ombre et la lumière restent en place"""
    cx, cy, rx, ry = r; yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32); u, v = (xx - cx) / rx, (yy - cy) / ry; d = np.hypot(u, v)
    k, s = np.cos(a), np.sin(a); q = cv2.remap(im, (cx + (u * k + v * s) * rx).astype(np.float32), (cy + (-u * s + v * k) * ry).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    fl = lambda z: cv2.GaussianBlur(z, (0, 0), rx * .30); m = np.clip((1 - d) / .05, 0, 1)[..., None]
    return im * (1 - m) + np.clip(q - .8 * fl(q) + .8 * fl(im), 0, 255) * m

def chenille(im, k, t):
    """fait avancer les patins d'une fraction t de leur longueur le long de la chenille"""
    P = CHENILLES[k]; n = len(P); S = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(P, -1, 0) - P)[:, :2].T))]); u = np.arange(0, S[-1], 1.); L = np.vstack([P, P[:1]]); Q = np.stack([np.interp(u, S, L[:, j]) for j in range(4)], 1)
    for j in range(2): Q[:, j] = np.real(np.fft.ifft(np.fft.fft(Q[:, j]) * np.exp(-(np.fft.fftfreq(len(u)) * len(u) / 16) ** 2)))                  # tracé lissé
    T = np.roll(Q[:, :2], -3, 0) - np.roll(Q[:, :2], 3, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
    x0, y0, x1, y1 = int(P[:, 0].min() - 45), int(P[:, 1].min() - 30), int(P[:, 0].max() + 50), int(P[:, 1].max() + 30); yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); pt = np.stack([xx, yy], -1).reshape(-1, 1, 2)
    i = np.concatenate([np.argmin(((c - Q[None, :, :2]) ** 2).sum(-1), 1) for c in np.array_split(pt, 60)]); e = pt[:, 0] - Q[i, :2]; n_ = (e * N[i]).sum(-1); l = (e * T[i]).sum(-1)
    j = (i - Q[i, 3] * t); j0 = np.round(j).astype(int) % len(u); src = Q[j0, :2] + N[j0] * n_[:, None] * (Q[j0, 2] / Q[i, 2])[:, None] + T[j0] * l[:, None]
    f = yy.shape; q = cv2.remap(im, src[:, 0].reshape(f).astype(np.float32), src[:, 1].reshape(f).astype(np.float32), cv2.INTER_LINEAR); m = np.clip((Q[i, 2] - np.abs(n_)) / 3, 0, 1).reshape(f)
    z = im[y0:y1, x0:x1]; gris = lambda a: np.ones(a.shape[:2], np.float32) if k == 5 else np.clip((62 - (a[..., :3].max(-1) - a[..., :3].min(-1))) / 12, 0, 1)
    for a, b, c, d in CACHE[k]: m = m * ~((xx > a) & (xx < c) & (yy > b) & (yy < d))
    m = m * gris(z) * gris(q) * (z[..., 3] > 200) * (q[..., 3] > 200); m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)[..., None]; o = im.copy(); o[y0:y1, x0:x1] = z * (1 - m) + q * m; return o

if __name__ == '__main__':
    im = np.array(Image.open(D / 'planche_bulldozer.jpg').convert('RGB')); gt.D = D; gt.F = 2.2; res = []
    for k, (b, pied, god, tete, ech, pot) in enumerate(B):
        zone = np.full_like(im, 255); zone[b[1]:b[3], b[0]:b[2]] = im[b[1]:b[3], b[0]:b[2]]; m = plus_gros(detoure(zone)); blanc = (zone.min(-1) > 232) & (zone.max(-1).astype(int) - zone.min(-1) < 14); lab, n_ = nd.label(blanc); t_ = np.bincount(lab.ravel()); t_[0] = 0
        for a_, b_, c_, d_ in TROUS.get(k, []):                       # fond blanc vu à travers la grille, entre les leviers
            q_ = np.zeros_like(m); q_[b_:d_, a_:c_] = True; m &= ~nd.binary_dilation(q_ & (t_[lab] > 14), iterations=2)
        base = np.dstack([zone * m[..., None], m * 255]).astype(np.float32); ims = []
        for i in range(NB):
            o = base
            for r in ROUES[k]: o = roue(o, r, np.radians(45 * i / NB))
            if k > 2 and i: o = chenille(o, k, i / NB)
            ims.append(o)
        x0, x1, y0, y1 = b[0] - 20, b[2] + 20, b[1] - 20, b[3] + 20; x0, y0 = max(0, x0), max(0, y0); c = [o[y0:y1, x0:x1] for o in ims]
        w, h, L, H, ax, ay, nb, col = gt.planche(f'bulldozer{k + 1}', c, [(pied[0] - x0, pied[1] - y0)] * NB, ech, NB, .8); e = ech * gt.F; P = lambda p: [round((p[0] - pied[0]) * e + ax * gt.F, 1), round((p[1] - pied[1]) * e + ay * gt.F, 1)]
        res.append(dict(t=[w, h], pied=P(pied), tete=P(tete[:2]) + [round(tete[2] * e, 1)], L=L, H=H, ax=ax, ay=ay, lame=round((god - pied[0]) * ech), av=round((b[2] - pied[0]) * ech), ar=round((pied[0] - b[0]) * ech), pot=pot and [round((pot[0] - pied[0]) * ech), round((pot[1] - pied[1]) * ech)])); print(k + 1, res[-1], flush=True)
    (D / 'bulldozer.json').write_text(json.dumps(res, separators=(',', ':')))
