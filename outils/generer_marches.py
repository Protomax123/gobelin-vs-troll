#!/usr/bin/env python3
"""Cycles de marche du punk, du chevalier, du motard, du troll des montagnes et galop du rat.
Même principe que generer_marche.py (troll rasta) : un seul dessin découpé en pantin.
Sortie : ressources/troll_<nom>_marche.webp, et la foulée de chacun à l'écran."""
import numpy as np, cv2, sys
from scipy import ndimage as nd
from PIL import Image
from pathlib import Path
RES = Path(__file__).resolve().parent.parent / 'ressources'
E, M = 3, 14                     # suréchantillonnage, marge ajoutée à gauche et à droite

# cadre, taille, images, échelle à l'écran, contours des jambes (avant, arrière), zones souples : cx,cy,rx,ry, ax,ay, retard
T = {
 'punk': dict(f=3, w=170, h=210, n=20, ech=.8, serre=13, amp=.42, leve=7,
  av=[44,158,47,153,53,153,55,159,58,156,62,162,67,164,68,167,66,176,66,180,60,188,60,200,55,204,45,203,36,199,26,195,17,189,19,180,25,176,34,178,42,179,42,165],
  ar=[100,167,104,160,109,163,113,156,118,161,121,160,124,163,130,167,134,178,139,182,139,200,135,208,108,208,105,199,113,193,115,186,105,175],
  zones=[(70,55,42,38,1.1,2,1.1),(140,25,30,28,2.6,3,1.9),(15,82,18,18,.8,1.8,1.7),(72,125,26,22,.8,2,2.2),(135,125,20,38,-3.2,1.2,.6),(82,170,40,14,2.4,0,.5)]),
 'chev': dict(f=0, w=170, h=210, n=20, ech=.8, serre=13, amp=.36, leve=6,
  av=[50,163,53,157,60,156,66,162,70,161,77,164,77,170,76,180,69,188,69,196,66,204,58,206,40,200,28,191,31,183,40,181,49,183,50,172],
  ar=[104,166,108,165,115,162,122,161,130,162,132,165,139,172,140,180,146,185,146,203,141,207,117,207,114,198,122,194,124,188,113,182,107,174],
  zones=[(80,55,36,30,.8,1.6,1.1),(110,12,26,18,4,2,2.2),(150,20,24,22,1.6,2.4,1.9),(20,88,20,20,.8,1.6,1.7),(132,140,18,34,-2.2,.8,.6),(88,172,18,16,3,0,.7)]),
 'moto': dict(f=0, w=120, h=185, n=20, ech=.9, serre=11, amp=.46, leve=7,
  av=[36,143,39,136,42,132,47,136,50,134,54,143,55,146,54,152,54,160,49,167,49,177,40,178,28,174,17,169,15,163,20,157,28,160,35,159],
  ar=[76,144,80,137,84,131,88,134,95,141,101,142,107,148,109,155,114,158,113,178,106,180,88,179,86,173,94,171,95,163,82,153],
  zones=[(52,48,36,34,1.0,2,1.1),(108,32,18,18,2,2.6,1.9),(12,82,16,16,.8,1.6,1.7),(55,112,24,16,.7,2,2.2),(100,125,14,28,-2.6,1,.6),(64,142,30,12,2,0,.5)]),
 'mont': dict(f=5, w=216, h=288, n=16, ech=1, serre=20, amp=.36, leve=9,
  av=[60,226,66,214,72,210,78,217,83,215,87,222,92,222,95,231,89,235,92,243,89,252,88,264,86,272,78,281,62,277,48,275,32,263,35,255,60,254,61,238],
  ar=[125,233,128,225,132,226,137,212,145,223,150,216,157,222,160,227,168,228,175,236,187,246,188,275,186,283,152,283,149,275,160,262,157,257,140,247],
  zones=[(80,115,44,36,1.4,2.6,1.1),(150,45,46,40,3,3.6,1.9),(80,45,40,40,4,2,2.4),(20,120,24,26,1,2.4,1.7),(90,185,50,26,1.4,2.6,2.2),(115,235,50,20,3.4,0,.5)]),
}

def nettoie(im, haut=0):
    """retire le liseré blanc et les restes de fond blanc enfermés dans le dessin"""
    c = im.copy(); rgb = c[..., :3].min(-1); a = c[..., 3]
    lab, n = nd.label((rgb > 226) & (a > 100))
    if n:
        t = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
        gros = np.isin(lab, np.where(t >= 14)[0] + 1); gros[:haut] = False
        a[nd.binary_dilation(gros, iterations=2) & (rgb > 150)] = 0
    for _ in range(2):
        bord = (a > 0) & ~nd.binary_erosion(a > 60, border_value=1)
        a[bord & (rgb > 125)] = 0
    return c

def cadre(nom, f, w, h, haut=0):
    im = np.array(Image.open(RES / f'troll_{nom}_dessin.png').convert('RGBA').crop((f * w, 0, f * w + w, h)))
    if nom == 'mont': im[:260, :7][im[:260, :7, :3].astype(int).sum(-1) < 190] = 0
    im = np.pad(nettoie(im, haut), ((0, 0), (M, M), (0, 0)))
    p = im.astype(np.float32); p[..., :3] *= p[..., 3:] / 255                      # prémultiplié
    return np.clip(cv2.resize(p, None, fx=E, fy=E, interpolation=cv2.INTER_CUBIC), 0, 255)

def poly(pts, forme, adouci=0):
    m = np.zeros(forme, np.uint8)
    q = np.array(pts, np.float32).reshape(-1, 2); q[:, 0] += M
    cv2.fillPoly(m, [np.round(q * E).astype(int)], 255)
    return (cv2.GaussianBlur(m, (0, 0), adouci) if adouci else m).astype(np.float32) / 255

def poser(d, c): d *= 1 - c[..., 3:] / 255; d += c
def pivoter(c, o, ang, dx=0, dy=0):
    k, s = np.cos(ang), np.sin(ang); x, y = o
    return np.clip(cv2.warpAffine(c, np.float32([[k, -s, x - k * x + s * y + dx], [s, k, y - s * x - k * y + dy]]), c.shape[1::-1], flags=cv2.INTER_LINEAR), 0, 255)
def souple(c, dx, dy):
    yy, xx = np.mgrid[0:c.shape[0], 0:c.shape[1]].astype(np.float32)
    return np.clip(cv2.remap(c, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR), 0, 255)
def bosse(forme, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:forme[0], 0:forme[1]]
    return np.exp(-(((xx - (cx + M) * E) / (rx * E)) ** 2 + ((yy - cy * E) / (ry * E)) ** 2)).astype(np.float32)
def fini(t, w, h):
    t = cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA); a = t[..., 3:]
    t[..., :3] = np.where(a > 1, t[..., :3] * 255 / np.maximum(a, 1), 0)
    return Image.fromarray(np.clip(t, 0, 255).astype(np.uint8), 'RGBA')
def ombrer(c, f): return c * np.float32(f)

def prolonge(j, m, haut):
    """la cuisse continue sous le vêtement"""
    ys0 = np.where(m.any(1))[0].min()
    for x in np.where(m.any(0))[0]:
        y0 = np.where(m[:, x])[0].min()
        if y0 > ys0 + 16 * E: continue
        y1 = min(y0 + 4 * E, np.where(m[:, x])[0].max())
        if j[y1, x, 3] > 200: j[max(0, y0 - haut):y1, x] = j[y1, x]
    return j

def sans_restes(c, zones, y0):
    """enlève du torse les filets de contour laissés par les jambes"""
    plein = c[..., 3] > 60; R_ = 2 * E
    gras = cv2.dilate(cv2.erode(plein.astype(np.uint8), cv2.getStructuringElement(2, (2 * R_ + 1,) * 2)), cv2.getStructuringElement(2, (2 * R_ + 3,) * 2)) > 0
    lab, n = nd.label(gras); t = np.bincount(lab.ravel()); t[0] = 0
    yy = np.mgrid[0:c.shape[0], 0:c.shape[1]][0]
    ote = zones & (yy > y0) & (lab != t.argmax())
    return c * (1 - cv2.GaussianBlur(ote.astype(np.float32), (0, 0), 1))[..., None]

def bipede(nom):
    c = T[nom]; im = cadre(nom, c['f'], c['w'], c['h'], 90 if nom == 'mont' else 0); F = im.shape[:2]
    torse = im.copy(); jambes = []; pres = np.zeros(F, bool)
    for cote, pts in ((1, c['av']), (-1, c['ar'])):
        m = poly(pts, F); torse *= 1 - m[..., None]; pres |= cv2.dilate(m, np.ones((12 * E,) * 2)) > .5
        ys, xs = np.where(m > .5); j = prolonge(im * m[..., None], m > .5, 24 * E)
        hx = xs[ys < ys.min() + 14 * E].mean(); hy = ys.min() - 8 * E
        b = ys > ys.max() - 14 * E; fx, fy = xs[b].mean(), ys[b].mean()
        jambes.append((j, (hx, hy), np.arctan2(hx - fx, fy - hy), np.hypot(fx - hx, fy - hy), cote))
    torse = sans_restes(torse, pres, min(j[1][1] for j in jambes) + 9 * E)
    sol = max(np.where(im[..., 3].max(1) > 60)[0])
    L = (jambes[0][3] + jambes[1][3]) / 2; A = c['amp']
    zones = [(bosse(F, *z[:4]), *z[4:]) for z in c['zones']]
    centre = ((jambes[0][1][0] + jambes[1][1][0]) / 2, jambes[0][1][1])
    ims = []
    for k in range(c['n']):
        f = 2 * np.pi * k / c['n']; toile = np.zeros_like(im)
        appui = A * np.sin(f) * (1 if np.cos(f) <= 0 else -1)
        bassin = L * (1 - np.cos(appui)) - 1.5 * E * abs(np.cos(f))
        for i, ph in ((1, np.pi), (0, 0)):
            j, h_, repos, l, cote = jambes[i]; a = A * np.sin(f + ph); leve = max(0, np.cos(f + ph)) * c['leve'] * E
            # genou : la jambe se raccourcit quand le pied passe ; la pointe se relève à l'attaque
            r = pivoter(j, h_, a - repos, cote * c['serre'] * E, 0)
            bas = np.where(r[..., 3].max(1) > 60)[0].max()
            r = pivoter(r, h_, 0, 0, sol - leve - bas)
            poser(toile, ombrer(r, [.70, .70, .76, 1]) if i else r)
        dx = sum(z * ax * E * np.sin(f - q) for z, ax, ay, q in zones); dy = sum(z * ay * E * np.sin(2 * f - q) for z, ax, ay, q in zones)
        poser(toile, pivoter(souple(torse, dx, dy), centre, -.012 + .026 * np.sin(f), 0, bassin))
        ims.append(fini(toile, c['w'] + 2 * M, c['h']))
    return ims, 4 * L / E * np.sin(A) * c['ech']

def rat():
    w, h, n = 165, 233, 20; im = cadre('rat', 0, w, h); F = im.shape[:2]
    # contour à retirer du corps, contour de la patte (épaule comprise), articulation, débattement (milieu, amplitude), phase, au premier plan
    P = [([36,190,50,198,47,203,29,205,28,215,20,218,14,210,17,202,27,197],)*2 + ((44,190), -.45, .62, .55, 0),
         ([84,201,97,199,99,208,88,222,71,223,68,216,74,212,85,211],)*2 + ((92,194), -.05, .62, np.pi+.45, 0),
         ([54,200,62,198,72,204,70,208,52,212,46,222,35,222,31,213,38,207,48,202], [54,192,60,180,72,180,75,196,73,206,68,208,52,212,46,222,35,222,31,213,38,207,48,201], (64,186), -.45, .66, 0, 1),
         ([131,188,137,184,143,194,150,209,147,216,138,214,133,203,130,197], [112,176,126,172,137,184,143,194,150,209,147,216,138,214,133,203,128,199,116,199,108,192], (118,183), .55, .62, np.pi, 1)]
    corps = im.copy(); pattes = []; pres = np.zeros(F, bool)
    for ote, garde, o, mi, am, ph, devant in P:
        z = poly(ote, F); corps *= 1 - z[..., None]; pres |= cv2.dilate(z, np.ones((10 * E,) * 2)) > .5
    for k, (ote, garde, o, mi, am, ph, devant) in enumerate(P):
        # les pattes du fond reprennent le dessin de celles de devant, décalées et dans l'ombre
        ote, garde, o = P[k if devant else k + 2][:3]; dec = 0 if devant else (-15, -17)[k]
        z = poly(ote, F); m = np.maximum(poly(garde, F, 5) * (z < .5), z); j = im * m[..., None]
        if dec: mi, am = P[k + 2][3:5]
        j = np.roll(j, dec * E, 1); pattes.append((j, ((o[0] + M + dec) * E, o[1] * E), mi, am, ph, devant))
    corps = sans_restes(corps, pres, 186 * E)
    yy, xx = np.mgrid[0:F[0], 0:F[1]].astype(np.float32)
    queue = np.clip((xx / E - M - 122) / 40, 0, 1) * (yy / E < 175)
    cavalier = bosse(F, 78, 92, 48, 40); tete = bosse(F, 25, 168, 34, 30); foulard = bosse(F, 104, 76, 12, 12)
    ims = []
    for k in range(n):
        f = 2 * np.pi * k / n; toile = np.zeros_like(im)
        saut = -5.5 * E * max(0, np.sin(f + .4)); tangue = .055 * np.sin(f - .5)
        def patte(p, sombre):
            j, o, mi, am, ph, _ = p; a = mi + am * np.sin(f + ph)
            r = pivoter(j, o, a, 0, 0); poser(toile, pivoter(ombrer(r, [.68, .68, .74, 1]) if sombre else r, centre, tangue, 0, saut + 1.5 * E))
        centre = ((85 + M) * E, 180 * E)
        for p in pattes[:2]: patte(p, True)
        dx = cavalier * 1.6 * E * np.sin(f - 1.2) + foulard * 3 * E * np.sin(2 * f)
        dy = cavalier * 4.2 * E * np.sin(f - 1.5) + tete * 2.2 * E * np.sin(f - .8) + queue ** 1.5 * 13 * E * np.sin(f - 1.2 - queue * 2.2)
        poser(toile, pivoter(souple(corps, dx, dy), centre, tangue, 0, saut + 1.5 * E))
        for p in pattes[2:]: patte(p, False)
        ims.append(fini(toile, w + 2 * M, h))
    return ims, 100

if __name__ == '__main__':
    for nom in sys.argv[1:] or [*T, 'rat']:
        ims, foulee = rat() if nom == 'rat' else bipede(nom)
        w, h = ims[0].size; o = Image.new('RGBA', (w * len(ims), h))
        for k, i in enumerate(ims): o.paste(i, (k * w, 0))
        o.save(RES / f'troll_{nom}_marche.webp', quality=88, method=6)
        print(nom, w, h, len(ims), 'foulée', round(foulee))
