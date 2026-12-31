#!/usr/bin/env python3
"""Pièges à mâchoires en 3D, avec le moteur de generer_piques.py : ressources/machoire1..4.webp (simple, acier, ressorts, explosif).
Planche : 5 colonnes de mouvement (ouvert -> refermé) puis 1 colonne de terre (en gris) ; lignes = [derrière la jambe, devant]."""
import sys, numpy as np
from PIL import Image
import generer_piques as G
from generer_piques import Scene, tour, tube, boule, BOIS, ACIER, NOIR, CORDE, FIL, FER, TERRE, PIERRE, RES, P
FROMAGE, BRAISE, ROUGE = 12, 13, 14
# repère du piège : a = axe des charnières (presque la largeur de l'écran), b = vers le fond, y = vers le haut
R2 = np.array([.612, 0, .791]); D2 = np.array([.791, 0, -.612]); Y = np.array([0, 1., 0]); T = np.radians(13)
A = np.cos(T) * R2 + np.sin(T) * D2; B = -np.sin(T) * R2 + np.cos(T) * D2
pos = lambda a, y, b: a * A + y * Y + b * B
ANGLES = [9, 34, 58, 77, 69]            # ouvert, il claque, il rebondit un peu sur la jambe
R = 27.

def machoire(sc, sens, th, niv):
    """demi-cercle denté qui tourne autour des charnières ; sens 1 = au fond, -1 = devant"""
    co = 0 if sens > 0 else 1; th = np.radians(th); met = {1: FER, 2: NOIR, 3: ACIER, 4: NOIR}[niv]; dent = {1: ACIER, 2: ACIER, 3: ACIER, 4: ROUGE}[niv]
    n = np.cos(th) * sens * B + np.sin(th) * Y; ferme = -np.sin(th) * sens * B + np.cos(th) * Y      # dans le plan ; vers l'autre mâchoire
    o = 5 * Y; ph = np.linspace(0, np.pi, 30); pts = [o + R * np.cos(f) * A + R * 1.02 * np.sin(f) * n for f in ph]; e = {1: 2.2, 2: 2.8, 3: 2.8, 4: 3.0}[niv]
    tube(sc, pts, e, met, co, 8)
    tube(sc, [p + ferme * e * .8 for p in pts], e * .8, met, co, 8)
    k = {1: 7, 2: 8, 3: 8, 4: 8}[niv]; H = {1: 9.5, 2: 12.5, 3: 12.5, 4: 13}[niv]
    for f in np.linspace(.30, np.pi - .30, k) + (0 if sens > 0 else .16):
        q = o + R * np.cos(f) * A + R * 1.02 * np.sin(f) * n; rad = np.cos(f) * A + np.sin(f) * n; d = rad * .50 + ferme * .86
        tour(sc, q, d, [(0, 4.0, dent), (H * .3, 3.3, dent), (H, .1, dent)], co, 4, plat=.6, facettes=True, phase=.3)

def ressort(sc, a, serre):
    """ressort à boudin, écrasé quand le piège est tendu"""
    L = 10 + 5 * serre; t = np.linspace(0, 2 * np.pi * 5, 90)
    for b in (-7, 7):
        co = 0 if b > 0 else 1; o = pos(a, 5.5, b); x = np.sign(a) * A
        tour(sc, o - x * 2, x, [(0, 1.3, FER), (L + 5, 1.3, FER)], co, 8)
        tube(sc, [o + x * (L * k / t[-1]) + 4.3 * (np.cos(k) * Y + np.sin(k) * B) for k in t], 1.25, ACIER, co, 6)
        tour(sc, o + x * L, x, [(0, 5, NOIR), (2.4, 5, NOIR)], co, 12)

def baril(sc, c):
    ax = A * .9 + B * .25; r = 9.5; L = 22; o = c - ax * L / 2
    tour(sc, o, ax, [(0, r * .78, BOIS), (L * .25, r * .97, BOIS), (L * .5, r * 1.04, BOIS), (L * .75, r * .97, BOIS), (L, r * .78, BOIS)], 1, 18, bouts=(1, 1))
    for q, k in ((.12, .92), (.36, 1.06), (.64, 1.06), (.88, .92)): tour(sc, o + ax * L * q, ax, [(-1.3, r * k, FER), (-1, r * k + .9, FER), (1, r * k + .9, FER), (1.3, r * k, FER)], 1, 18)
    f = o + ax * L; m = [f, f + ax * 4 + Y * 5, f + ax * 9 + Y * 9, f + ax * 13 + Y * 8]
    m = np.array([[np.interp(t, range(4), [p[i] for p in m]) for i in range(3)] for t in np.linspace(0, 3, 12)])
    tube(sc, m, 1.1, CORDE, 1, 6); boule(sc, m[-1], 2.2, BRAISE, 1)

def scene(niv, i):
    G.rng = np.random.default_rng(20 + niv); rng = G.rng; sc = Scene(); th = ANGLES[i]; ferme = i / 4; met = NOIR if niv > 1 else FER
    # terre retournée autour du piège
    for k in range(13):
        an = k * 2 * np.pi / 13 + rng.random() * .3; q = R + 5 + rng.random() * 5; r = 5 + rng.random() * 3.5; b = np.sin(an) * q
        boule(sc, pos(np.cos(an) * q * 1.08, -r * .25, b), r, TERRE, 0 if b > -4 else 1, .55, 12, 8, .16)
        if k % 3 == 0: boule(sc, pos(np.cos(an) * (q + 5), .6, b * 1.15), 1.6 + rng.random() * 1.6, PIERRE, 0 if b > -4 else 1, .7, 7, 5, .25)
    # châssis en croix et charnières
    tour(sc, pos(-R - 5, 2.2, 0), A, [(0, 2.8, met), (2 * R + 10, 2.8, met)], 0, 8, plat=1)
    tour(sc, pos(0, 1.6, -R * .9), B, [(0, 2.4, met), (2 * R * .9, 2.4, met)], 0, 8)
    for a in (-R, R):
        tour(sc, pos(a, 0, 0), Y, [(0, 4.6, met), (4, 4.6, met), (8, 3.6, met), (9.5, 2.2, met)], 1 if niv < 3 else 0, 10)
        tour(sc, pos(a, 5, -5.5), B, [(0, 2.1, ACIER), (11, 2.1, ACIER)], 1, 10)
    # plateau et appât : il disparaît quand ça claque
    y = 5.5 - 3 * ferme
    tour(sc, pos(0, y, 0), Y, [(0, 9.5, met), (1, 10.2, ACIER), (2.2, 10.2, ACIER), (2.6, 9.6, ACIER)], 0, 20)
    if i < 2 and niv < 4:
        c = pos(0, y + 2.6, 0); V = [c + a * A + h * Y + b * B for h in (0, 8) for a, b in ((-8, -1), (6, -6), (6, 5))]
        F = [(3, 4, 5), (0, 2, 1), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]; ce = np.mean(V, 0); VV, NN, I = [], [], []
        for f in F:
            t = np.array([V[q] for q in f]); n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); n = n if n @ (t.mean(0) - ce) > 0 else -n
            I.append((len(VV), len(VV) + 1, len(VV) + 2)); VV += list(t); NN += [n] * 3
        sc.ajoute(np.array(VV), np.array(NN), np.zeros(len(VV)), np.zeros(len(VV)), I, FROMAGE, 0)
        for a, h, b, r in ((0, 4.5, -4, 1.7), (3.6, 2.6, -5.3, 1.3), (2, 8, 0, 1.8), (-3, 8, -.6, 1.1)): boule(sc, c + a * A + h * Y + b * B, r, FER, 0, .55, 10, 6)
    if niv in (3, 4):
        for a in (-R - 5, R + 5): ressort(sc, a, ferme)
    # chaîne et son piquet
    p0, p1 = pos(-R - 4, 1.5, -6), pos(-R + 4, 1.5, -R - 6)
    if niv < 3:
        for k in range(7):
            c = p0 + (p1 - p0) * (k + .5) / 7; u = (p1 - p0) / np.linalg.norm(p1 - p0); w = np.cross(u, Y) if k % 2 else Y * .6 + np.cross(u, Y) * .5; an = np.linspace(0, 2 * np.pi, 14)
            tube(sc, [c + u * 3.1 * np.cos(t) + w * 1.9 * np.sin(t) + Y * .8 for t in an], .75, ACIER, 1, 6)
        tour(sc, p1, Y + A * .2, [(-3, 1.8, FER), (7, 1.8, FER), (7.2, 3.2, FER), (9, 3, FER)], 1, 10)
    if niv == 4 and i < 2: baril(sc, pos(-13, 8, -R - 3))
    for s in (1, -1): machoire(sc, s, th, niv)
    return sc

W, H, OX, OY = 108, 78, 54, 52          # case en unités d'écran, centre du piège au sol
if __name__ == '__main__':
    for niv in map(int, sys.argv[1:] or (1, 2, 3, 4)):
        f = Image.new('RGBA', (W * P * 6, H * P * 2))
        for i in range(5):
            a = G.rendu(scene(niv, i), W, H, OX, OY)
            f.paste(a[0], (i * W * P, 0)); f.paste(a[2], (i * W * P, H * P))
            if i == 0: f.paste(a[1], (5 * W * P, 0)); f.paste(a[3], (5 * W * P, H * P))
        f.save(RES / f'machoire{niv}.webp', quality=88, method=6); print(niv, f.size, flush=True)
