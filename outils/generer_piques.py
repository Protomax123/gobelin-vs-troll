#!/usr/bin/env python3
"""Modélise et calcule en 3D les défenses du château : ressources/pique1..5.webp et herse.webp.
Vrais volumes (pieux, lances, cordes, barbelés, fioles), vus sous le même angle que le château, avec lumière, ombres
portées et contour. Chaque niveau est rendu en deux couches, derrière et devant les trolls ; la terre au pied des pieux
est à part, en gris, pour prendre la couleur de chaque monde.
Planche : colonnes = [objets, terre] ; lignes = [derrière, devant] (la herse a 4 temps de sortie, côte à côte)."""
import numpy as np, cv2, sys
from pathlib import Path
from PIL import Image
RES = Path(__file__).resolve().parent.parent / 'ressources'
P, SS = 2, 3                          # pixels par unité d'écran dans l'image, suréchantillonnage
K = P * SS
# repère : u le long du mur (vers le fond), y vers le haut, v vers les trolls
R_ = np.array([.612, 0, .791]); UP = np.array([.316, .916, -.245]); F_ = np.array([-.724, .401, .560])
LUM = .42 * R_ + .70 * UP + .58 * F_; LUM /= np.linalg.norm(LUM)
CONTRE = -.8 * R_ + .45 * UP + .1 * F_; CONTRE /= np.linalg.norm(CONTRE)
BOIS, COUPE, ACIER, NOIR, CORDE, FIL, POISON, VERRE, TERRE, PIERRE, FER, LIEGE = range(12)
rng = np.random.default_rng(3)

class Scene:
    def __init__(s): s.t = []; s.n = 0
    def ajoute(s, V, N, S, T, I, mat, couche, mats=None):
        """V sommets, N normales, (S,T) coordonnées de matière, I triangles"""
        s.n += 1
        for k, (a, b, c) in enumerate(I):
            s.t.append((V[[a, b, c]], N[[a, b, c]], S[[a, b, c]], T[[a, b, c]], mat if mats is None else mats[k], s.n, couche))

def base(ax):
    ax = ax / np.linalg.norm(ax); h = np.array([0, 1., 0]) if abs(ax[1]) < .9 else np.array([1., 0, 0])
    e1 = np.cross(ax, h); e1 /= np.linalg.norm(e1); return ax, e1, np.cross(ax, e1)

def tour(sc, o, ax, profil, couche, n=14, plat=1., rugueux=0., facettes=False, phase=0., bouts=(1, 1)):
    """solide de révolution : profil = [(position le long de l'axe, rayon, matière)]"""
    ax, e1, e2 = base(np.asarray(ax, float)); o = np.asarray(o, float)
    an = np.arange(n) * 2 * np.pi / n + phase; co, si = np.cos(an), np.sin(an) * plat
    bos = 1 + rugueux * rng.normal(size=n) * .5
    A = []
    for s_, r, _ in profil:
        rr = r * bos * (1 + rugueux * .35 * rng.normal(size=n))
        A.append(o + ax * s_ + np.outer(co * rr, e1) + np.outer(si * rr, e2))
    V, N, S, T, I, M = [], [], [], [], [], []
    for k in range(len(profil) - 1):
        (s0, r0, _), (s1, r1, m) = profil[k], profil[k + 1]; pente = (r0 - r1) / max(abs(s1 - s0), 1e-3) * np.sign(s1 - s0 + 1e-9)
        for i in range(n):
            j = (i + 1) % n; q = len(V)
            if facettes:
                mid = (an[i] + an[i] + 2 * np.pi / n) / 2; nn = np.cos(mid) * plat * e1 + np.sin(mid) * e2; nn = nn / np.linalg.norm(nn) + ax * pente; ns = [nn] * 4
            else:
                f = lambda a: (np.cos(a) * plat * e1 + np.sin(a) * e2) / np.hypot(np.cos(a) * plat, np.sin(a)) + ax * pente
                ns = [f(an[i]), f(an[j]), f(an[j]), f(an[i])]
            V += [A[k][i], A[k][j], A[k + 1][j], A[k + 1][i]]; N += [v / np.linalg.norm(v) for v in ns]
            S += [s0, s0, s1, s1]; T += [an[i], an[i] + 2 * np.pi / n, an[i] + 2 * np.pi / n, an[i]]
            I += [(q, q + 1, q + 2), (q, q + 2, q + 3)]; M += [m, m]
    if bouts:
        for k, sg in ((0, -1), (-1, 1)):
            if not bouts[k]: continue
            if profil[k][1] < .3: continue
            q = len(V); V.append(o + ax * profil[k][0]); V += list(A[k]); N += [ax * sg] * (n + 1); S += [900.] + [900. + profil[k][1]] * n; T += [0.] + list(an)
            I += [(q, q + 1 + i, q + 1 + (i + 1) % n) for i in range(n)]; M += [COUPE if profil[k][2] == BOIS else profil[k][2]] * n
    sc.ajoute(np.array(V), np.array(N), np.array(S), np.array(T), I, 0, couche, M)

def tube(sc, pts, r, mat, couche, n=6, ferme=False):
    """fil ou corde qui suit une courbe"""
    pts = np.asarray(pts, float); m = len(pts); V, N, S, T, I = [], [], [], [], []; L = 0
    d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = base(d[0])[1]
    for k in range(m):
        e = e - d[k] * (e @ d[k]); e /= np.linalg.norm(e); f = np.cross(d[k], e)
        if k: L += np.linalg.norm(pts[k] - pts[k - 1])
        for i in range(n):
            a = i * 2 * np.pi / n; nn = np.cos(a) * e + np.sin(a) * f; V.append(pts[k] + nn * r); N.append(nn); S.append(L); T.append(a)
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n; a, b, c_, e_ = k * n + i, k * n + j, k * n + n + j, k * n + n + i; I += [(a, b, c_), (a, c_, e_)]
    sc.ajoute(np.array(V), np.array(N), np.array(S), np.array(T), I, mat, couche)

def boule(sc, c, r, mat, couche, ecr=1., n=14, m=8, rug=0.):
    pr = [(-np.cos(a) * r * ecr, max(np.sin(a) * r, .01), mat) for a in np.linspace(0, np.pi, m)]
    tour(sc, c, (0, 1, 0), pr, couche, n, rugueux=rug, bouts=(0, 0))

def lien(sc, o, ax, r, couche, tours=4, ep=1.25):
    """cordage enroulé"""
    ax, e1, e2 = base(np.asarray(ax, float)); a = np.linspace(0, 2 * np.pi * tours, 14 * tours)
    tube(sc, [np.asarray(o) + ax * (t / (2 * np.pi) - tours / 2) * ep * 1.7 + (np.cos(t) * e1 + np.sin(t) * e2) * (r + ep * .5) for t in a], ep, CORDE, couche, 7)

def motte(sc, u, v, r, couche):
    boule(sc, (u, -r * .12, v), r, TERRE, couche, .42, 16, 9, .16)
    for _ in range(3):
        a = rng.random() * 6.3; q = r * (.9 + .5 * rng.random()); t = r * (.14 + .14 * rng.random())
        boule(sc, (u + np.cos(a) * q, t * .3, v + np.sin(a) * q), t, PIERRE, couche, .7, 7, 5, .25)

DEVANT = lambda u, v: int(.316 * u - .245 * v < 4)      # au niveau des pieds des trolls ou plus près de nous

def dirige(pen, dev=0.): return np.array([np.sin(dev), np.cos(pen), np.sin(pen)])

def pieu(sc, u, v, L, r, pen, dev, sorte, enfonce=8):
    """un pieu planté en (u,v), penché vers les trolls"""
    c = DEVANT(u, v); d = dirige(pen, dev); d /= np.linalg.norm(d); o = np.array([u, 0, v]) - d * enfonce; L += enfonce
    if sorte == 'bois':
        tour(sc, o, d, [(0, r * 1.08, BOIS), (L * .35, r, BOIS), (L * .72, r * .94, BOIS), (L * .725, r * .9, COUPE), (L * .87, r * .5, COUPE), (L, .15, COUPE)], c, 11, rugueux=.11)
    else:
        lame = NOIR if sorte == 'poison' else ACIER; H = L * .40; b = L - H
        tour(sc, o, d, [(0, r, FER), (b * .5, r * .95, FER), (b, r * .85, FER)], c, 10)
        for q in (.34, .93): tour(sc, o, d, [(b * q - 2.2, r * 1.3, lame), (b * q - 1.4, r * 1.5, lame), (b * q + 1.4, r * 1.5, lame), (b * q + 2.2, r * 1.3, lame)], c, 10)
        # fer de lance à quatre pans
        W = r * 2.05; f = o + d * b
        prof = [(0, r * .9, lame), (H * .14, W, lame), (H * .26, W * .84, lame), (H * .6, W * .52, lame), (H, .1, lame)]
        if sorte == 'poison': prof = [(0, r * .9, lame), (H * .16, W, lame), (H * .34, W * .82, lame), (H * .36, W * .86, POISON), (H * .62, W * .52, POISON), (H, .1, POISON)]
        tour(sc, f, d, prof, c, 4, plat=.55, facettes=True, phase=.25)
        if sorte == 'poison':
            for k in range(3):
                g = f + d * H * (.36 + .13 * k) + np.array([0, -r * .7, 0]); l = r * (1.6 + 1.7 * rng.random()); w = r * .42
                g = g + base(d)[1] * (k - 1) * W * .4
                tour(sc, g, (0, -1, 0), [(0, w * .7, POISON), (l * .6, w * .6, POISON), (l * .85, w, POISON), (l + w, .1, POISON)], c, 8)
    return o, d

def poutre(sc, u0, u1, y, v, r, cerclee=False):
    n = int((u1 - u0) / 9) + 1; us = np.linspace(u0, u1, n + 1)
    for c in (0, 1):                                    # chaque tronçon va dans la bonne couche
        seg = [k for k in range(n) if DEVANT((us[k] + us[k + 1]) / 2, v) == c]
        if seg: tour(sc, (us[seg[0]], y, v), (1, 0, 0), [(us[k] - us[seg[0]], r * (1 + .05 * np.sin(k * 2.1)), BOIS) for k in seg + [seg[-1] + 1]], c, 12, rugueux=.0, bouts=(seg[0] == 0, seg[-1] == n - 1))
    if cerclee:
        for u in (u0 + 5, u1 - 5): tour(sc, (u, y, v), (1, 0, 0), [(-3, r * 1.12, ACIER), (-2.4, r * 1.24, ACIER), (2.4, r * 1.24, ACIER), (3, r * 1.12, ACIER)], DEVANT(u, v), 14)

def barbele(sc, u0, u1, y, v, r):
    tours = (u1 - u0) / 15; a = np.linspace(0, 2 * np.pi * tours, int(tours * 26)); pts = np.stack([np.linspace(u0, u1, len(a)), y + np.sin(a) * r, v + np.cos(a) * r * .95], 1)
    c = np.array([DEVANT(p[0], v) for p in pts]); k = int(np.argmin(c)) if c.min() < 1 else len(c)
    for s_, q in ((slice(0, k + 1), 1), (slice(k, None), 0)):
        if len(pts[s_]) > 3: tube(sc, pts[s_], .75, FIL, q, 6)
    for i in range(3, len(pts) - 1, 5):
        t = pts[i + 1] - pts[i]; t /= np.linalg.norm(t); e1, e2 = base(t)[1:]
        for w in (e1, -e1, e2):
            tour(sc, pts[i], w + t * .5, [(0, .8, FIL), (4.2, .05, FIL)], int(c[i]), 5, bouts=(0, 0))

def fiole(sc, u, y, v, r):
    c = DEVANT(u, v)
    tube(sc, [(u, y + r * 3.4, v - 1), (u, y + r * 2.2, v), (u, y + r * 1.7, v)], .8, CORDE, c)
    boule(sc, (u, y, v), r, VERRE, c, 1, 16, 10)
    tour(sc, (u, y + r * .85, v), (0, 1, 0), [(0, r * .42, VERRE), (r * .55, r * .38, VERRE), (r * .6, r * .52, VERRE), (r * .75, r * .52, VERRE)], c, 12)
    tour(sc, (u, y + r * 1.5, v), (0, 1, 0), [(0, r * .36, LIEGE), (r * .5, r * .42, LIEGE)], c, 10)

def scene(niv):
    sc = Scene(); al = lambda e: (rng.random() - .5) * 2 * e
    if niv == 1:                                        # une rangée de pieux taillés, tenus par une perche
        us = np.linspace(-86, 86, 8); y = 25; v = 11
        us = [u + al(3) for u in us]
        for u in us:
             pen = .42 + al(.06); pieu(sc, u, 0, 64 + al(7), 5.6 + al(.5), pen, al(.16), 'bois'); motte(sc, u, 1, 9 + al(1.5), DEVANT(u, 0))
        poutre(sc, -96, 96, y, v - 8.5, 3.1)
        for u in us: lien(sc, (u, y, v), (.0, .9, .4), 6.4, DEVANT(u, 0), 3, 1.1)
    else:
        sorte = {2: 'bois', 3: 'acier', 4: 'acier', 5: 'poison'}[niv]
        n = {2: 7, 3: 6, 4: 6, 5: 6}[niv]; L = {2: 74, 3: 92, 4: 98, 5: 108}[niv]; r = {2: 5.0, 3: 3.7, 4: 3.9, 5: 4.2}[niv]
        y = {2: 27, 3: 29, 4: 31, 5: 33}[niv]; pas = 176 / (n - 1)
        poutre(sc, -100, 100, y, 0, {2: 5.4, 3: 6, 4: 6.2, 5: 6.6}[niv], niv > 2)
        for k in range(n):                              # chevaux de frise : pieux croisés, attachés sur la poutre
            u = -88 + k * pas + al(1.5); pen = .46 + al(.04); t = y * np.tan(pen); dv = (.13 if k % 2 else -.10) + al(.03); e = r + 1
            pieu(sc, u - e, -t, L + al(6), r, pen, dv, sorte, 7)
            pieu(sc, u + e, t * .86, L * .78 + al(4), r * .95, -.44 + al(.04), -dv, 'bois' if niv == 2 else 'acier' if niv < 5 else 'poison', 7)
            motte(sc, u - e, -t, 7.5, DEVANT(u - e, -t)); motte(sc, u + e, t * .86, 7.5, DEVANT(u + e, t * .86))
            lien(sc, (u, y, 0), (1, .2, .25), 7.6, DEVANT(u, 0), 5 if niv < 4 else 4, 1.35)
        # rangée basse, au ras du sol, pointée vers les trolls
        for k in range(n - 1):
            u = -88 + (k + .5) * pas + al(3); v = 30 + al(2)
            pieu(sc, u, v, {2: 36, 3: 44, 4: 47, 5: 52}[niv] + al(4), r * .85, .60 + al(.06), al(.2), sorte, 6); motte(sc, u, v, 7, DEVANT(u, v))
        if niv >= 4: barbele(sc, -96, 96, y - 3, 11, 13 if niv == 4 else 14)
        if niv == 5:
            for u in (-74, -16, 44): fiole(sc, u, y - 15, 12, 6.6)
    return sc

def scene_herse(h):
    """la herse jaillit du sol ; h = part sortie (0 à 1)"""
    global rng; rng = np.random.default_rng(11); sc = Scene()
    for rang, (v, L, dec) in enumerate(((-26, 98, 0), (0, 122, .5), (26, 86, 0))):
        for k in range(7 if rang != 1 else 6):
            u = -84 + (k + dec) * 28 + (rng.random() - .5) * 6; l = L * (.88 + .24 * rng.random()); pen = .20 + .15 * rang + (rng.random() - .5) * .12
            d = dirige(pen, (rng.random() - .5) * .4); d /= np.linalg.norm(d); bas = np.array([u, 0, v]) - d * l * (1 - h) - d * 8
            c = DEVANT(u, v); H = l * .4; b = l + 8 - H; r = 4.3
            tour(sc, bas, d, [(0, r, FER), (b, r * .85, FER)], c, 10)
            tour(sc, bas, d, [(b - 3, r * 1.3, NOIR), (b - 2, r * 1.6, NOIR), (b + 1, r * 1.6, NOIR), (b + 2, r * 1.2, NOIR)], c, 10)
            tour(sc, bas + d * b, d, [(0, r, ACIER), (H * .13, r * 2.1, ACIER), (H * .26, r * 1.8, ACIER), (H * .6, r * 1.1, ACIER), (H, .1, ACIER)], c, 4, plat=.55, facettes=True, phase=.25)
            motte(sc, u, v, 10 + 3 * h, c)
            for _ in range(3):                          # mottes soulevées par la poussée
                a = rng.random() * 6.3; boule(sc, (u + np.cos(a) * 13, 2, v + np.sin(a) * 13), 2.5 + 2.5 * rng.random(), TERRE, c, .8, 7, 5, .3)
    return sc

# ---------- rendu ----------
def trace(tris, proj, W, H, attr=True, sol=False):
    """tampon de profondeur ; proj : sommet -> (x, y, profondeur vers l'œil)"""
    Z = np.full((H, W), -1e9, np.float32); A = np.zeros((H, W, 7), np.float32); ID = np.zeros((H, W, 3), np.int32)
    for V, N, S, T, m, o, c in tris:
        q = proj(V); x0, y0 = np.floor(q[:, :2].min(0)).astype(int); x1, y1 = np.ceil(q[:, :2].max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x0 >= x1 or y0 >= y1: continue
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = q; D = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(D) < 1e-6: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        a = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / D; b = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / D; g = 1 - a - b
        z = a * az + b * bz + g * cz; ok = (a >= -1e-4) & (b >= -1e-4) & (g >= -1e-4) & (z > Z[y0:y1, x0:x1])
        if sol: ok &= (a * V[0, 1] + b * V[1, 1] + g * V[2, 1]) > -.2      # rien sous la terre
        if not ok.any(): continue
        Z[y0:y1, x0:x1][ok] = z[ok]
        if attr:
            w = np.stack([a[ok], b[ok], g[ok]], 1); A[y0:y1, x0:x1][ok] = np.concatenate([w @ N, (w @ S)[:, None], (w @ T)[:, None], np.zeros((len(w), 2))], 1); ID[y0:y1, x0:x1][ok] = (m, o, c)
    return Z, A, ID

GR = np.random.default_rng(5).random((256, 256)).astype(np.float32)
def bruit(x, y):
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    g = lambda i, j: GR[(yi + j) & 255, (xi + i) & 255]
    return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
def pas(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
C = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

def rendu(sc, W, H, ox, oy):
    """rend [derrière objets, derrière terre, devant objets, devant terre] en RGBA"""
    w, h = W * K, H * K
    vue = lambda V: np.stack([(V @ R_ + ox) * K, (oy - V @ UP) * K, V @ F_], 1)
    l1, l2 = base(LUM)[1:]; kl = 4; wl = 1500
    lum = lambda V: np.stack([(V @ l1) * kl + wl / 2, (V @ l2) * kl + wl / 2, V @ LUM], 1)
    ZL = trace(sc.t, lum, wl, wl, False, True)[0]
    def ombre(Pw, biais):
        q = lum(Pw.reshape(-1, 3)); s = 0
        for i in (-2.2, -.7, .7, 2.2):
            for j in (-2.2, -.7, .7, 2.2):
                a = np.clip(q[:, 0] + i, 0, wl - 1).astype(int); b = np.clip(q[:, 1] + j, 0, wl - 1).astype(int); s = s + (ZL[b, a] > q[:, 2] + biais)
        return (s / 16).reshape(Pw.shape[:-1])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); a = (xx + .5) / K - ox; b = oy - (yy + .5) / K
    # ombre au sol : le point du sol vu à travers chaque pixel
    k = -(b * UP[1]) / F_[1]; Sol = a[..., None] * R_ + b[..., None] * UP + k[..., None] * F_
    om = cv2.GaussianBlur(ombre(Sol, 1.0).astype(np.float32), (0, 0), K * .7)
    sortie = []
    for couche in (0, 1):
        tris = [t for t in sc.t if t[6] == couche]
        Z, A, ID = trace(tris, vue, w, h, True, True); plein = Z > -1e8; m, o = ID[..., 0], ID[..., 1]
        N = A[..., :3]; N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6); s, t = A[..., 3], A[..., 4]
        N = np.where(((N @ F_) < 0)[..., None], -N, N)
        Pw = a[..., None] * R_ + b[..., None] * UP + np.where(plein, Z, 0)[..., None] * F_
        omb = ombre(Pw, 1.6) * plein
        nl = N @ LUM; dif = np.clip(nl * .5 + .5, 0, 1) ** 1.5 * (1 - .62 * omb * pas(-.2, .4, nl))
        Hv = LUM + F_; Hv /= np.linalg.norm(Hv); spec = np.clip(N @ Hv, 0, 1) * (1 - omb); rim = np.clip(N @ CONTRE, 0, 1) ** 2.2
        pied = .55 + .45 * pas(0, 16, Pw[..., 1])                       # plus sombre près du sol
        col = np.zeros((h, w, 3), np.float32); var = (o * 37 % 11) / 11.
        fibre = bruit(t * 5.5 + o * 7.3, s * .07 + o * 3.1) * .6 + bruit(t * 13 + o * 3.7, s * .16) * .4
        tache = bruit(s * .22 + o * 5.1, t * 1.6 + o); cran = pas(.60, .72, bruit(s * .5 + o * 9, t * 3))
        noeud = pas(.80, .88, bruit(s * .13 + o * 4.4, t * 1.3 + o * 2.2))
        def mat(k, c): col[m == k] = c[m == k]
        lerp = lambda c0, c1, f: c0 + (c1 - c0) * f[..., None]
        bout = s > 890
        bois = lerp(C('4e2c17'), C('b57a43'), np.clip(fibre * 1.25 - .1 + (var - .5) * .22, 0, 1)) * (1 - .5 * noeud[..., None])
        mat(BOIS, bois * (.34 + 1.0 * dif[..., None]) + C('ffb066') * (rim * .32)[..., None])
        anneaux = .5 + .5 * np.sin((s - 900) * 3.4 + fibre * 3)
        cou = lerp(C('c98f50'), C('f3cf92'), np.clip(np.where(bout, anneaux, fibre * 1.1), 0, 1)); mat(COUPE, cou * (.42 + .86 * dif[..., None]) + C('ffcf8a') * (rim * .25)[..., None])
        for k, (c0, c1, rouille, br) in {ACIER: ('4b5361', 'a9b4c2', .16, 1.0), NOIR: ('2a2d36', '737c8c', .10, .9), FER: ('3b3a40', '85848c', .55, .55)}.items():
            me = lerp(C(c0), C(c1), np.clip(dif * 1.15 - .08 + (tache - .5) * .22, 0, 1)); me = lerp(me, C('8a4a22') * (.4 + .8 * dif[..., None]), rouille * pas(.56, .74, tache))
            me = me * (1 - .10 * cran[..., None]) + (br * np.minimum(.26, .55 * spec ** 26 + .16 * spec ** 6))[..., None] * C('fff6e6') + C('9fb4d8') * (rim * .20)[..., None]; mat(k, me)
        brin = .5 + .5 * np.sin(s * 2.6 + t * 2); mat(CORDE, lerp(C('7d5a30'), C('e0bd80'), brin) * (.34 + .92 * dif[..., None]))
        mat(FIL, lerp(C('43464e'), C('b9c0ca'), dif) + (.8 * spec ** 14)[..., None])
        mat(POISON, lerp(C('2f8f16'), C('b6ff3a'), np.clip(dif * 1.1 + .1, 0, 1)) + np.minimum(.22, .5 * spec ** 22)[..., None] + C('4dff2a') * (.35 * (1 - np.clip(N @ F_, 0, 1)) ** 2)[..., None])
        niveau = pas(-.12, .02, N[..., 1] - .18)                         # liquide sous la surface, verre au-dessus
        mat(VERRE, lerp(C('43d61c') * (.55 + .75 * dif[..., None]), C('c9f2dc') * (.5 + .6 * dif[..., None]), niveau) + (1.2 * spec ** 40)[..., None] + (.5 * (1 - np.clip(N @ F_, 0, 1)) ** 3)[..., None])
        mat(LIEGE, C('b98652') * (.45 + .8 * dif[..., None]) * np.ones_like(col))
        gr = .60 + .28 * bruit(Pw[..., 0] * .5, Pw[..., 2] * .5) + .16 * bruit(Pw[..., 0] * 1.7, Pw[..., 2] * 1.7)
        mat(TERRE, (gr * (.42 + .80 * dif))[..., None] * np.ones(3)); mat(PIERRE, ((.80 + .3 * var) * (.40 + .82 * dif))[..., None] * np.ones(3))
        gris = (m == TERRE) | (m == PIERRE)
        col = np.where(gris[..., None], col, col * pied[..., None])
        # contour : entre deux objets, aux sauts de profondeur, et tout autour
        ob = np.where(gris, 0, o); trait = np.zeros((h, w), np.uint8)
        for dy, dx in ((0, 1), (1, 0)):
            z2 = np.roll(Z, (-dy, -dx), (0, 1)); o2 = np.roll(ob, (-dy, -dx), (0, 1)); p2 = np.roll(plein, (-dy, -dx), (0, 1))
            trait |= ((o2 != ob) & plein & p2 & (np.abs(z2 - Z) > .8) | (plein & p2 & (np.abs(z2 - Z) > 5))).astype(np.uint8)
        trait = cv2.GaussianBlur(cv2.dilate(trait, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(np.float32), (0, 0), 1)
        col = np.clip(col, 0, 1) * (1 - .86 * trait[..., None]) + C('1d110b') * (.86 * trait)[..., None]
        for sorte in (False, True):
            ma = (plein & (gris == sorte)).astype(np.uint8)
            if not sorte:
                gros = cv2.dilate(ma, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))); gros[(gris & plein) & (ma == 0)] = 0
                rgb = np.where(ma[..., None] > 0, col, C('1d110b')); al = gros.astype(np.float32)
                if couche == 0:                                           # l'ombre portée passe sous tout le reste
                    so = om * .50 * (1 - al); al2 = al + so; rgb = (rgb * al[..., None] + C('150a1c') * so[..., None]) / np.maximum(al2, 1e-4)[..., None]; al = al2
            else: rgb = col; al = ma.astype(np.float32)
            pm = np.dstack([rgb * al[..., None], al]); pm = cv2.resize(pm, (W * P, H * P), interpolation=cv2.INTER_AREA); q = pm[..., 3:]
            pm[..., :3] = np.where(q > .004, pm[..., :3] / np.maximum(q, .004), 0); sortie.append(Image.fromarray((np.clip(pm, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'))
    return sortie

W, H, OX, OY = 220, 190, 98, 142                                          # case en unités d'écran, centre au sol
WH, HH, OXH, OYH = 230, 230, 106, 180
if __name__ == '__main__':
    quoi = sys.argv[1:] or ['1', '2', '3', '4', '5', 'herse']
    for q in quoi:
        if q == 'herse':
            f = Image.new('RGBA', (WH * P * 4, HH * P * 4))
            for k, haut in enumerate((.22, .5, .8, 1)):
                for j, i in enumerate(rendu(scene_herse(haut), WH, HH, OXH, OYH)): f.paste(i, (k * WH * P, j * HH * P))
            f.save(RES / 'herse.webp', quality=84, method=6)
        else:
            rng = np.random.default_rng(3 + int(q)); a = rendu(scene(int(q)), W, H, OX, OY); f = Image.new('RGBA', (W * P * 2, H * P * 2))
            for j, i in enumerate(a): f.paste(i, (j % 2 * W * P, j // 2 * H * P))
            f.save(RES / f'pique{q}.webp', quality=88, method=6)
        print(q, f.size, flush=True)
