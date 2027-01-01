#!/usr/bin/env python3
"""Effets du Lance-Pierre, dans ressources/lance_pierre/ :
graine1..3.webp (graines en 3D, 12 images d'un tour complet), ronces.webp (5 temps de pousse, derrière / devant, puis la terre),
crane.webp (le crâne dessiné de la v1, crane_dessin.png, changé en fumée toxique : 16 images, il gonfle, hurle et se dissipe).
Usage : python3 outils/generer_lance_pierre.py [graines] [ronces] [racine] [crane]"""
import sys, cv2, numpy as np
from PIL import Image
import generer_piques as G
D = G.RES / 'lance_pierre'
N3 = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
liss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
C = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

# ---------- graines : surfaces définies par une distance, éclairées pixel par pixel ----------
VOL = np.random.default_rng(4).random((32, 32, 32)).astype(np.float32)
def bruit(p, f):
    q = p * f + 40; i = np.floor(q).astype(int); w = q - i; w = w * w * (3 - 2 * w); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + VOL[(i[..., 0] + a) & 31, (i[..., 1] + b) & 31, (i[..., 2] + c) & 31] * np.abs(1 - a - w[..., 0]) * np.abs(1 - b - w[..., 1]) * np.abs(1 - c - w[..., 2])
    return r
L = lambda p: np.linalg.norm(p, axis=-1)
umin = lambda a, b, k: (lambda h: b + (a - b) * h - k * h * (1 - h))(np.clip(.5 + .5 * (b - a) / k, 0, 1))
umax = lambda a, b, k: -umin(-a, -b, k)
def fibo(n, d=0):
    y = 1 - 2 * (np.arange(n) + .5) / n; r = np.sqrt(1 - y * y); a = np.arange(n) * 2.39996 + d; return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1).astype(np.float32)
def cone(p, o, d, h, r):
    """épine : de o vers d, longueur h, rayon r à la base"""
    q = p - o; t = np.clip(q @ d, 0, h); return L(q - t[..., None] * d) - r * (1 - t / h) - .006
def capsule(p, a, b, r): u = b - a; t = np.clip((p - a) @ u / (u @ u), 0, 1); return L(p - a - t[..., None] * u) - r

EP1 = fibo(30, .3)
def graine1(p):
    """bogue épineuse : corps cabossé, grosses épines aux pointes claires"""
    c = L(p * [1, 1.08, 1]) - .56 - .07 * bruit(p, 4) - .03 * bruit(p, 11); m = np.zeros(c.shape); t = np.zeros(c.shape); d = c
    for e in EP1:
        h = .40; q = cone(p, e * .52, e, h, .105); a = np.clip((p @ e - .52) / h, 0, 1); n = umin(d, q, .05); t = np.where(q < d, a, t); m = np.where(q < d, 1, m); d = n
    return d, m, t
def col1(p, m, t, n):
    b = bruit(p, 7); base = C('3d5a1a') + (C('86a838') - C('3d5a1a')) * b[..., None]; base = base + (C('5a3a1c') - base) * (.75 * liss(.50, .68, bruit(p, 3.2)))[..., None]
    ep = C('4d6420') + (C('f0e2a8') - C('4d6420')) * liss(.25, .95, t)[..., None]; return np.where((m > 0)[..., None], ep, base), np.zeros(m.shape), .35
FEN = 5
def graine2(p):
    """noix toxique : coque sombre fendue, du jus vert brille dans les fentes"""
    y = p[..., 1]; a = np.arctan2(p[..., 2], p[..., 0]) + .55 * np.sin(y * 4) + (bruit(p, 3) - .5) * .9; r = np.hypot(p[..., 0], p[..., 2]) + 1e-4
    f = np.abs(np.sin(a * FEN / 2)) * r; corps = L(p * [1, .86, 1]) - .66 - .05 * bruit(p, 5) - .025 * bruit(p, 13); fente = .115 * np.exp(-(f / .105) ** 2) * liss(.66, .30, np.abs(y))
    d = corps + fente; m = np.where(fente > .046, 2, 0); tige = capsule(p, np.array([0, .60, 0]), np.array([.17, .93, .05]), .075); m = np.where(tige < d, 1, m); d = umin(d, tige, .07)
    for e in fibo(9, 1.1):
        q = cone(p, e * .62, e, .27, .085); m = np.where(q < d, 1, m); d = umin(d, q, .04)
    return d, m, fente
def col2(p, m, t, n):
    b = bruit(p, 6); base = C('38231a') + (C('8a5a34') - C('38231a')) * np.clip(b * 1.1 + .25 * bruit(p, 15) - .1, 0, 1)[..., None]
    c = np.where((m == 1)[..., None], C('4a3420') + (C('a88a52') - C('4a3420')) * b[..., None], base); return np.where((m == 2)[..., None], C('9dff2e'), c), (m == 2) * 1.0 + .55 * liss(.004, .04, t) * (m != 2), .5
def graine3(p):
    """tête de mort végétale, entourée d'une ronce : elle annonce l'explosion"""
    q = p - [0, .10, 0]; cr = L(q * [1, 1.02, .92]) - .58; pom = np.minimum(L(p - [.27, -.22, .36]), L(p - [-.27, -.22, .36])) - .20; d = umin(cr, pom, .14)
    k = np.abs(p - [0, -.46, .20]) - [.24, .17, .24]; mach = L(np.maximum(k, 0)) + np.minimum(k.max(-1), 0) - .07; d = umin(d, mach, .10) - .018 * bruit(p, 9)
    m = np.zeros(d.shape); yeux = np.minimum(L((p - [.235, .03, .53]) * [1, .92, .8]), L((p - [-.235, .03, .53]) * [1, .92, .8])) - .185
    nez = np.minimum(L((p - [.045, -.19, .60]) * [1.5, .8, 1]), L((p - [-.045, -.19, .60]) * [1.5, .8, 1])) - .075; creux = np.minimum(yeux, nez); m = np.where(-creux > d - .03, 2, m); d = umax(d, -creux, .03)
    dents = np.abs(((p[..., 0] + 5) % .125) - .0625); fd = np.maximum(dents - .011, np.abs(p[..., 1] + .47) - .11); fd = np.where(p[..., 2] > .3, fd, 9); m = np.where(-fd + .02 > d, 3, m); d = np.where(fd < 0, d + .035, d)
    a = np.linspace(0, 2 * np.pi, 26); V = np.stack([np.cos(a) * .66, .30 + .24 * np.sin(a + .6), np.sin(a) * .61], 1)
    for i in range(25):
        w = capsule(p, V[i], V[i + 1], .062); m = np.where(w < d, 1, m); d = umin(d, w, .02)
        if i % 4 == 1: e = N3(V[i] * [1, .6, 1]); w = cone(p, V[i], e.astype(np.float32), .21, .055); m = np.where(w < d, 1, m); d = np.minimum(d, w)
    return d, m, yeux
def col3(p, m, t, n):
    b = bruit(p, 6); os_ = C('9aa25a') + (C('eee6b4') - C('9aa25a')) * np.clip(b * 1.3, 0, 1)[..., None]; ron = C('2f4f16') + (C('7fae35') - C('2f4f16')) * b[..., None]
    c = np.where((m == 1)[..., None], ron, np.where((m == 2)[..., None], C('16260a'), np.where((m == 3)[..., None], C('4a4a22'), os_)))
    fond = np.minimum(L(p - [.235, .03, .36]), L(p - [-.235, .03, .36])); return np.where(((m == 2) & (fond < .125))[..., None], C('a6ff38'), c), ((m == 2) & (fond < .125)) * 1.0, .3

LUM = N3(np.array([.55, .70, .62])); CONTRE = N3(np.array([-.8, .1, .15]))
def tourne(ax, a): ax = N3(np.array(ax, float)); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def rendre(sdf, col, M, T=96, ss=3, E=1.06):
    n = T * ss; v = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(v * E, -v * E); O = np.stack([X, Y, np.full_like(X, 1.3)], -1).reshape(-1, 3).astype(np.float32); M = M.astype(np.float32)
    z = np.zeros(len(O), np.float32); viv = L(O[:, :2]) < 1.06; f = lambda q: sdf(q @ M)            # @ M : tourne le point dans le repère de la graine
    for _ in range(64):
        i = np.where(viv)[0]
        if not len(i): break
        d = f(O[i] - z[i, None] * np.float32([0, 0, 1]))[0]; z[i] += np.maximum(d, .002) * .75; viv[i] = (d > .004) & (z[i] < 2.6)
    P = O - z[:, None] * np.float32([0, 0, 1]); d, m, t = f(P); ok = (d < .02) & (z < 2.5); e = .012; g = np.stack([f(P + e * np.eye(3, dtype=np.float32)[k])[0] - f(P - e * np.eye(3, dtype=np.float32)[k])[0] for k in range(3)], -1); N = N3(g)
    ao = np.clip(sum(f(P + N * h)[0] / h for h in (.08, .18, .32)) / 3, 0, 1); omb = np.ones(len(P))
    for h in (.08, .16, .28, .42, .6): omb = np.minimum(omb, np.clip(.5 + 7 * f(P + N * .03 + LUM * h)[0] / h, 0, 1))
    c, em, br = col(P @ M, m, t, N); dif = np.clip(N @ LUM, 0, 1) * (.35 + .65 * omb); ciel = N[:, 1] * .5 + .5; H = N3(LUM + [0, 0, 1])
    o = c * ((.24 + .34 * ciel)[:, None] * C('c8d2ff') * (.35 + .65 * ao)[:, None] + (1.12 * dif)[:, None] * C('fff0cc')); o += (br * np.clip(N @ H, 0, 1) ** 28 * omb)[:, None] + c * (.55 * np.clip(N @ CONTRE, 0, 1) ** 2)[:, None] * C('ffc88a') + .12 * (np.clip(1 - N[:, 2], 0, 1) ** 3)[:, None] * c
    o = o * (1 - em)[:, None] + (c * 1.15) * em[:, None]; o = np.clip(o, 0, 1).reshape(n, n, 3); a = ok.reshape(n, n).astype(np.uint8)
    gros = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32); rgb = np.where(a[..., None] > 0, o, C('1a1408')); pm = cv2.resize(np.dstack([rgb * gros[..., None], gros]).astype(np.float32), (T, T), interpolation=cv2.INTER_AREA); q = pm[..., 3:]
    pm[..., :3] = np.where(q > .004, pm[..., :3] / np.maximum(q, .004), 0); return Image.fromarray((np.clip(pm, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
MODELES = [(graine1, col1, (.45, .25, 1)), (graine2, col2, (.5, .35, 1)), (graine3, col3, (.18, .35, 1))]
def graines():
    for k, (s, c, ax) in enumerate(MODELES):
        f = Image.new('RGBA', (96 * 6, 96 * 2)); pose = tourne((1, 0, 0), .12) @ tourne((0, 1, 0), .35 if k == 2 else 0)
        for i in range(12): f.paste(rendre(s, c, tourne(ax, -i * 2 * np.pi / 12) @ pose), (i % 6 * 96, i // 6 * 96))
        f.save(D / f'graine{k + 1}.webp', quality=90, method=6); rendre(s, c, pose, 420, 2).save(f'/tmp/graine{k + 1}_grand.png'); print('graine', k + 1, flush=True)

# ---------- ronces : tiges épineuses modelées avec le moteur des piques ----------
def ronce(sc, pts, r0, couche, rng, pousse):
    pts = np.asarray(pts, float); m = max(3, int(len(pts) * pousse)); pts = pts[:m]; n = 9; d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = G.base(d[0])[1]; V, N, S, T, I = [], [], [], [], []
    for k in range(m):
        e = e - d[k] * (e @ d[k]); e /= np.linalg.norm(e); f = np.cross(d[k], e); r = r0 * (1 - .92 * (k / (m - 1)) ** 1.5) * (.55 + .45 * pousse) + .25
        for i in range(n): a = i * 2 * np.pi / n; q = np.cos(a) * e + np.sin(a) * f; V.append(pts[k] + q * r); N.append(q); S.append(k * 2.); T.append(a)
        if k % 4 == 2 and k < m - 3:
            a = rng.random() * 6.3; q = np.cos(a) * e + np.sin(a) * f; G.tour(sc, pts[k] + q * r * .6, q + d[k] * .45, [(0, r * .62, 16), (r * 1.1 + 1.8, r * .30, 16), (r * 1.7 + 4.2, .05, 16)], couche, 6, bouts=(0, 0))
    for k in range(m - 1):
        for i in range(n): j = (i + 1) % n; a, b, c, g = k * n + i, k * n + j, k * n + n + j, k * n + n + i; I += [(a, b, c), (a, c, g)]
    sc.ajoute(np.array(V), np.array(N), np.array(S), np.array(T), I, 15, couche)
R2 = np.array([.612, 0, .791]); D2 = np.array([.791, 0, -.612]); pos = lambda a, y, b: a * R2 + y * np.array([0, 1., 0]) + b * D2      # a = largeur de l'écran, b = vers le fond
def scene_ronces(p):
    G.rng = np.random.default_rng(8); rng = np.random.default_rng(5); sc = G.Scene(); t = np.linspace(0, 1, 34)
    # tentacules qui rampent puis se dressent et se recourbent ; (direction, longueur, hauteur, rayon)
    for k, (an, lo, ha, r) in enumerate([(.10, 56, 40, 4.4), (.75, 40, 74, 4.6), (1.45, 30, 58, 4.0), (2.30, 44, 78, 4.8), (3.05, 58, 36, 4.3), (3.70, 42, 66, 4.5), (4.60, 26, 50, 4.0), (5.45, 40, 74, 4.6)]):
        c, s = np.cos(an), np.sin(an); q = lo * (1 - (1 - t) ** 1.5); h = ha * np.sin(np.minimum(t * 1.25, 1) * np.pi * .5) ** 1.6 * (t ** .8); en = liss(.62, 1, t); tor = 5 * np.sin(t * 7 + k)
        pts = [pos(c * (q[i] - 17 * en[i]) - s * tor[i], h[i] - 12 * en[i] ** 2 + 1, s * (q[i] - 17 * en[i]) + c * tor[i]) for i in range(len(t))]; ronce(sc, pts, r, 0 if s > -.02 else 1, rng, p)
    for k in range(9):                                             # terre soulevée
        an = k * 2 * np.pi / 9 + .3; q = 13 + rng.random() * 12; G.boule(sc, pos(np.cos(an) * q * 1.3, -1.5, np.sin(an) * q), 5 + rng.random() * 4.5, G.TERRE, 0 if np.sin(an) > 0 else 1, .55, 12, 8, .18)
    # le bulbe gonflé de poison, au milieu
    b = 5 + 9 * p; G.tour(sc, pos(0, 0, -2), (0, 1, 0), [(0, b * .55, 15), (b * .35, b * .98, 17), (b * .9, b * 1.05, 17), (b * 1.45, b * .72, 17), (b * 1.8, b * .25, 17), (b * 1.95, .1, 17)], 0, 20)
    for k in range(6):
        an = k * np.pi / 3; o = pos(np.cos(an) * b * .55, 0, np.sin(an) * b * .55 - 2); d = pos(np.cos(an) * .62, 1, np.sin(an) * .62); G.tour(sc, o, d, [(0, b * .36, 15), (b * .7, b * .42, 15), (b * 1.35, b * .2, 15), (b * 1.7, .1, 15)], 0 if np.sin(an) > -.3 else 1, 8, plat=.45)
    return sc
W, H, OX, OY = 150, 112, 75, 88
def ronces():
    G.UNIS.update({15: ('2c4714', '86b53c'), 16: ('7a5a30', 'f0dca0'), 17: ('4f9a18', 'd6ff62')}); P = G.P; f = Image.new('RGBA', (W * P * 6, H * P * 2))
    for i, p in enumerate((.2, .45, .7, .88, 1)):
        a = G.rendu(scene_ronces(p), W, H, OX, OY); f.paste(a[0], (i * W * P, 0)); f.paste(a[2], (i * W * P, H * P))
        if i == 4: f.paste(a[1], (5 * W * P, 0)); f.paste(a[3], (5 * W * P, H * P))
    f.save(D / 'ronces.webp', quality=88, method=6); print('ronces', f.size, flush=True)

# ---------- racines rampantes (niveau 6) : un tronçon qui se répète sans raccord, et la pointe qui avance ----------
LR, HR, OYR = 150, 48, 34
def tige(sc, pts, r0, mat, tours, pointe=0):
    """tige d'épaisseur constante le long de l'écran ; épines au même endroit à chaque répétition"""
    pts = np.asarray(pts, float); m = len(pts); n = 10; d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = G.base(d[0])[1]; V, N, S, T, I = [], [], [], [], []
    for k in range(m):
        e = e - d[k] * (e @ d[k]); e /= np.linalg.norm(e); f = np.cross(d[k], e); r = r0 * (1 + .13 * np.sin(k * 2 * np.pi * 5 / tours)) * (1 - pointe * .93 * (k / (m - 1)) ** 1.8) + .2
        for i in range(n): a = i * 2 * np.pi / n; q = np.cos(a) * e + np.sin(a) * f; V.append(pts[k] + q * r); N.append(q); S.append(k * 2.); T.append(a)
        j = k % tours
        if j % 7 == 3 and k < m - 3:
            a = (j * 2.4) % 2.6 - 1.3; up = np.array([0, 1., 0]) * np.cos(a) + D2 * -np.sin(a) * .9; q = up - d[k] * (up @ d[k]); q /= np.linalg.norm(q); G.tour(sc, pts[k] + q * r * .6, q + d[k] * .4, [(0, r * .66, 16), (r * 1.1 + 1.6, r * .3, 16), (r * 1.6 + 3.6, .05, 16)], 0, 6, bouts=(0, 0))
    for k in range(m - 1):
        for i in range(n): j = (i + 1) % n; a, b, c, g = k * n + i, k * n + j, k * n + n + j, k * n + n + i; I += [(a, b, c), (a, c, g)]
    sc.ajoute(np.array(V), np.array(N), np.array(S), np.array(T), I, mat, 0)
def racine():
    G.UNIS.update({15: ('2c4714', '86b53c'), 16: ('7a5a30', 'f0dca0'), 18: ('3a2412', '9a6c38')}); P = G.P; f = Image.new('RGBA', (LR * P, HR * P * 2)); w = 2 * np.pi / LR
    brins = [(5.2, 18, lambda a: 4 + 3.2 * np.sin(w * a * 2 + .4), lambda a: 7 * np.sin(w * a * 2 + 1.7)), (3.6, 15, lambda a: 6 + 5.5 * np.sin(w * a * 3 + 2.2), lambda a: 9 * np.sin(w * a * 3 + .5) - 3), (2.5, 15, lambda a: 4 + 5 * np.sin(w * a * 4 + 4.), lambda a: -11 * np.sin(w * a * 2 + .2))]
    for i in (0, 1):
        G.rng = np.random.default_rng(8); sc = G.Scene(); pas = 2.5; n = int(LR / pas)
        for r0, mat, y, b in brins:
            A = np.arange(-75 - LR, 75 + LR + 1e-6, pas) if not i else np.arange(-75 - LR, 52 - 9 * (5.2 - r0), pas)
            lever = (lambda a: 0) if not i else (lambda a: 15 * np.clip((a + 5) / 55, 0, 1) ** 2)
            tige(sc, [pos(a, max(r0 * .55, y(a)) + lever(a), b(a)) for a in A], r0, mat, n, i)
        a = G.rendu(sc, LR, HR, 75, OYR); f.paste(a[0], (0, i * HR * P))
    f.save(D / 'racine.webp', quality=88, method=6); print('racine', f.size, flush=True)

# ---------- le crâne d'origine, changé en fumée ----------
def fumee(h, w, ech, graine):
    r = np.random.default_rng(graine); o = np.zeros((h, w), np.float32); a = 1.; s = 0
    for k in range(5):
        n = max(2, int(w / ech * 2 ** k)); g = cv2.resize(r.random((n * h // w + 3, n + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); o += (1 - np.abs(g * 2 - 1)) * a; s += a; a *= .55
    return o / s
def crane():
    im = np.array(Image.open(D / 'crane_dessin.png').convert('RGBA')).astype(np.float32); im = cv2.resize(im[:352], None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC); h, w = im.shape[:2]; rgb = np.clip(im[..., :3], 0, 255); a = im[..., 3] > 128
    lu = rgb @ np.float32([.3, .59, .11]); lu[~a] = 0
    # sans le trait noir : on ferme les traits fins, on garde les orbites, le nez et la bouche
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)); ferme = cv2.morphologyEx(lu, cv2.MORPH_CLOSE, k); trous = cv2.GaussianBlur((cv2.morphologyEx((lu < 62).astype(np.uint8) * a.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))).astype(np.float32), (0, 0), 3)
    lu = np.where(trous > .3, lu, ferme * .72 + lu * .28); lu = cv2.GaussianBlur(lu, (0, 0), 1.6) / 255
    # silhouette : la tête et la mâchoire, sans la poussière ni les pointes
    m = np.zeros((h, w), np.uint8); e = lambda x, y, rx, ry: cv2.ellipse(m, (int(x * 1.5), int(y * 1.5)), (int(rx * 1.5), int(ry * 1.5)), 0, 0, 360, 1, -1); e(154, 118, 132, 104); e(154, 260, 78, 82); e(66, 165, 44, 50); e(244, 165, 44, 50); m &= a.astype(np.uint8)
    mas = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 7); lu = cv2.inpaint((np.clip(lu, 0, 1) * 255).astype(np.uint8), (1 - a.astype(np.uint8)), 5, cv2.INPAINT_TELEA).astype(np.float32) / 255
    S, NB = 176, 16; f = Image.new('RGBA', (S * 4, S * 4)); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); ym = 196 * 1.5; pal = [C(c) for c in ('04120a', '0f3216', '236324', '459a32', '84cc48', 'd2f28a')]
    n1, n2, n3 = fumee(S * 2, S * 2, 60, 1), fumee(S * 2, S * 2, 42, 2), fumee(S * 2, S * 2, 34, 3); lire = lambda n, x, y: cv2.remap(n, np.mod(x, S * 2 - 2).astype(np.float32), np.mod(y, S * 2 - 2).astype(np.float32), cv2.INTER_LINEAR)
    for i in range(NB):
        t = i / (NB - 1); gr = .42 + .58 * (1 - (1 - min(1, t * 3.2)) ** 3) + .10 * t; ouv = liss(.12, .36, t); fin = liss(.42, 1, t); tremble = 1.5 + 9 * fin
        dx = (lire(n1, xx + 7 * i, yy + 5 * i) - .5) * 2 * tremble; dy = (lire(n2, xx - 3 * i + 50, yy + 9 * i) - .5) * 2 * tremble + 10 * fin * lire(n1, xx, yy + 90)
        X = (xx - S / 2) / gr + dx; Y = (yy - S * .52) / gr + dy; k = h / (S * .94); sx = X * k + 154 * 1.5; sy = Y * k + h * .5                       # vers le dessin
        q = .30 + .70 * ouv; dec = (h - ym) * (1 - q) * .5; sy = sy - dec; sy = np.where(sy < ym, sy, ym + (sy - ym) / q)           # la mâchoire s'ouvre
        v = cv2.remap(lu, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0); al = cv2.remap(mas, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
        nu = lire(n2, xx * 1.1 + 20, yy * 1.1 + 6 * i) * .6 + lire(n3, xx * 1.7 - 4 * i, yy * 1.7 + 8 * i) * .4                     # volutes
        rel = cv2.GaussianBlur(nu, (0, 0), 1.2); gx, gy = cv2.Sobel(rel, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(rel, cv2.CV_32F, 0, 1, ksize=5); omb = np.clip(1 + (gx * .55 - gy * .75) * .55, .55, 1.45)
        c = np.clip((v * 1.16 - .10) * (.58 + .42 * omb) * (.66 + .62 * nu), 0, 1) * (5 - .001); j = np.floor(c).astype(int); u = (c - j)[..., None]; P = np.array(pal); o = P[j] * (1 - u) + P[np.minimum(j + 1, 5)] * u
        al = np.clip(liss(.12, .92, al + (nu - .52) * .95 * liss(.02, .2, al)), 0, 1) * .94; al *= liss(fin * 1.12 - .22, fin * 1.12 + .10, nu * .62 + .38 * (1 - np.hypot(xx - S / 2, yy - S * .45) / S)) * min(1, .55 + t * 6) * (1 - liss(.86, 1.0, t) * .9)
        f.paste(Image.fromarray((np.clip(np.dstack([o, al]), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'), (i % 4 * S, i // 4 * S))
    f.save(D / 'crane.webp', quality=84, method=6); print('crane', f.size, flush=True)

if __name__ == '__main__':
    for q in sys.argv[1:] or ('graines', 'ronces', 'racine', 'crane'): {'graines': graines, 'ronces': ronces, 'racine': racine, 'crane': crane}[q]()
