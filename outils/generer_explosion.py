#!/usr/bin/env python3
"""Fabrique ressources/explosion.webp : une explosion calculée en volume (6 x 6 images de 192 px).
Aucun dessin ni contour : une boule de gaz bosselée, qui brille là où elle est chaude et devient fumée."""
import numpy as np, sys
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from PIL import Image
from pathlib import Path

N, IMAGES, PROF, T = 192, 36, 72, 64
rng = np.random.default_rng(7)

def bruit3(echelle):
    g = rng.random((T // echelle,) * 3).astype(np.float32)
    v = zoom(g, echelle, order=3, mode='grid-wrap', grid_mode=True).astype(np.float32)
    return np.clip(.5 + (v - v.mean()) / v.std() * .22, 0, 1)
B = bruit3(8); C = bruit3(4); D = bruit3(2)

def lire(vol, x, y, z):
    return map_coordinates(vol, [np.mod(z, T), np.mod(y, T), np.mod(x, T)], order=1, mode='grid-wrap', prefilter=False)

def lisse(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

lin = np.linspace(-1.15, 1.15, N, dtype=np.float32)
X, Y = np.meshgrid(lin, lin)

# couleur de la flamme selon la température
TEMP = [0, .18, .34, .52, .70, .86, 1.0]
COUL = np.array([[0, 0, 0], [90, 14, 4], [190, 38, 6], [255, 100, 10], [255, 168, 28], [255, 226, 110], [255, 250, 222]], np.float32) / 255

# la boule est un bouquet de bulbes : un au centre, les autres projetés tout autour
def bulbes():
    L = [(np.array([0, 0, 0.]), .66, 0.0, .12)]
    n = 17
    for i in range(n):
        yy = 1 - 2 * (i + .5) / n; rr = np.sqrt(1 - yy * yy); a = i * 2.39996 + rng.random() * .5
        d = np.array([np.cos(a) * rr, yy, np.sin(a) * rr])
        L.append((d * (.46 + .2 * rng.random()), .30 + .17 * rng.random(), rng.random() * .10, rng.random() - .5))
    return L
BULBES = bulbes()

def image(k):
    t = k / (IMAGES - 1)
    R = .22 + .62 * (1 - (1 - min(1, t * 1.3)) ** 3)      # gonfle très vite puis ralentit
    cy = .10 - .26 * t                                       # monte
    chaud = 1.30 * (1 - lisse(.04, .66, t))
    mange = lisse(.40, 1.0, t)                               # la fumée se troue
    zs = np.linspace(-1.0, 1.0, PROF, dtype=np.float32)
    pas = zs[1] - zs[0]
    acc = np.zeros((N, N, 3), np.float32); al = np.zeros((N, N), np.float32)
    for z in zs:
        dx, dy, dz = X, Y - cy, np.full_like(X, z)
        d = np.sqrt(dx * dx + dy * dy + dz * dz)
        if d.min() > R * 1.25 + .1: continue
        # détails qui roulent vers l'extérieur
        ux, uy, uz = dx / (d + 1e-5), dy / (d + 1e-5), dz / (d + 1e-5)
        s_ = 22 / (R + .3); roule = t * 8
        n1 = lire(B, dx * s_ - ux * roule + 11, dy * s_ - uy * roule + 5, dz * s_ - uz * roule + 3)
        n2 = lire(C, dx * s_ * 2.1 - ux * roule * 2, dy * s_ * 2.1 - uy * roule * 2 + t * 6, dz * s_ * 2.1 - uz * roule * 2)
        n3 = lire(D, dx * s_ * 2.6, dy * s_ * 2.6 + t * 12, dz * s_ * 2.6)
        grain = (n1 - .5) * .9 + (n2 - .5) * .55 + (n3 - .5) * .18
        forme = np.full_like(X, -9.); nx = np.zeros_like(X); ny = np.zeros_like(X); nz = np.zeros_like(X); age = np.zeros_like(X)
        tord = R * .17
        wx = (n1 - .5) * tord * 1.3 + (n2 - .5) * tord * .8; wy = (n2 - .5) * tord * 1.0 + (n3 - .5) * tord * .7; wz = (n3 - .5) * tord * .6 + (n1 - .5) * tord * .6
        for centre, rayon, retard, chaleur in BULBES:
            g = lisse(retard * .5, retard * .5 + .22, t) * .55 + .45
            c = centre * R * g * (1 + .14 * t)
            ex, ey, ez = X + wx - c[0], Y + wy - cy - c[1] + .08 * t * (c[1] > 0), z + wz - c[2]
            e = np.sqrt(ex * ex + ey * ey + ez * ez)
            f = R * rayon * g * (1 + .62 * grain) - e
            m = f > forme
            forme = np.where(m, f, forme); age = np.where(m, chaleur, age)
            nx = np.where(m, ex / (e + 1e-5), nx); ny = np.where(m, ey / (e + 1e-5), ny); nz = np.where(m, ez / (e + 1e-5), nz)
        dens = lisse(-.008, .05, forme)
        trous = n2 * .45 + n1 * .3 + n3 * .25
        seuil = .16 + mange * .52
        dens *= lisse(seuil - .14, seuil + .10, trous + .10 * (1 - mange))
        if dens.max() <= 0: continue
        # température : le cœur et les creux entre les bulbes restent allumés le plus longtemps
        coeur = 1 - np.clip(d / (R * 1.05), 0, 1)
        dehors = np.clip((nx * ux + ny * uy + nz * uz), 0, 1)          # dessus du bulbe = refroidi en premier
        temp = chaud * (.55 + .75 * coeur + .55 * age + .9 * (n1 - .5) + .5 * (n2 - .5)) - .42 * lisse(.12, .5, t) * dehors
        temp = np.clip(temp, 0, 1)
        feu = np.stack([np.interp(temp, TEMP, COUL[:, i]) for i in range(3)], -1)
        # fumée éclairée d'en haut à gauche : chaque bulbe garde son relief
        # la normale est un peu chiffonnée par le bruit fin
        lum = np.clip(-.50 * (nx + (n2 - .5) * 1.1) - .70 * (ny + (n3 - .5) * .8) - .50 * nz, -1, 1) * .5 + .5
        fond_ = np.clip(forme / .16, 0, 1)                              # loin sous la surface = à l'ombre
        ombre = (.18 + .82 * lum ** 1.8) * (1 - .45 * fond_) * (.72 + .55 * n2)
        base = np.array([.66, .57, .52], np.float32) * (1 - t) + np.array([.80, .76, .74], np.float32) * t
        fumee = base * ombre[..., None]
        fumee += np.array([1.0, .40, .07], np.float32) * (chaud * .55 * np.clip(ny * .8 + .2, 0, 1))[..., None]  # reflet du feu en dessous
        f = lisse(.14, .50, temp)[..., None]
        couleur = fumee * (1 - f) + feu * f
        a = 1 - np.exp(-dens * pas * (17 - 9 * t))
        w = (1 - al) * a
        acc += couleur * w[..., None]; al += w
    # halo de lumière autour du feu
    lumiere = np.clip(acc - .45, 0, None) * min(1, chaud)
    halo = np.stack([gaussian_filter(lumiere[..., i], 7) for i in range(3)], -1) * 1.25
    halo_a = np.clip(halo.max(-1), 0, 1)
    acc = acc + halo * (1 - al)[..., None] + halo * .35 * al[..., None]
    al = al + halo_a * (1 - al) * .85
    al *= 1 - lisse(.72, 1.0, t)
    fondu = lisse(1.15, .98, np.maximum(np.abs(X), np.abs(Y)))     # rien ne touche le bord de la case
    al *= fondu
    rgb = np.clip(acc / np.maximum(acc.max(-1, keepdims=True), 1) , 0, None)
    coul = np.where(al[..., None] > .004, np.clip(acc * fondu[..., None] * (1 - lisse(.72, 1.0, t)) / np.maximum(al, .004)[..., None], 0, 1), 0)
    return Image.fromarray((np.dstack([coul, np.clip(al, 0, 1)]) * 255 + .5).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    racine = Path(__file__).resolve().parent.parent
    feuille = Image.new('RGBA', (N * 6, N * 6))
    for k in range(IMAGES):
        feuille.paste(image(k), (k % 6 * N, k // 6 * N))
    feuille.save(racine / 'ressources' / 'explosion.webp', quality=82, method=6, alpha_quality=90)
    if len(sys.argv) > 1: feuille.save(sys.argv[1])
