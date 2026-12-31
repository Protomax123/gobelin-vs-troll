#!/usr/bin/env python3
"""Fabrique ressources/troll_rasta_marche.webp : un cycle de marche de 20 images à partir d'un seul dessin.
Le troll est découpé en pantin (torse, jambe avant, jambe arrière) : les jambes pivotent aux hanches,
le bassin monte et descend pour que le pied d'appui reste au sol, tête, ventre et gourdin suivent avec du retard."""
import numpy as np, cv2, sys
from scipy import ndimage as nd
from PIL import Image
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
E, IMAGES, L_, H_ = 3, 20, 200, 303
AMPLI, LEVE = .44, 9.0            # ouverture des jambes (radians), hauteur du pied levé
RAPPROCHE = 17                    # les hanches sont rapprochées pour que les jambes se croisent vraiment

src = Image.open(RACINE / 'ressources' / 'troll_rasta_dessin.png').convert('RGBA').crop((0, 0, L_, H_))
im = np.array(src.resize((L_ * E, H_ * E), Image.LANCZOS)).astype(np.float32)
r, g, b, a = [im[..., i] for i in range(4)]
yy, xx = np.mgrid[0:H_ * E, 0:L_ * E]
plein = a > 40

# --- découpe : sous la ceinture, la peau bleue fait les jambes, le brun fait le pagne ---
bleu = plein & (b > r + 14) & (b > 70) & (yy > 212 * E)
brun = plein & (r > b + 6) & (r > 55)
graine = np.zeros(a.shape, np.uint8); graine[brun] = 1; graine[bleu] = 2
graine[plein & (yy < 212 * E)] = 1
_, (iy, ix) = nd.distance_transform_edt(graine == 0, return_indices=True)
etiq = graine[iy, ix] * plein
jambes = nd.binary_opening(etiq == 2, iterations=1)
lab, n = nd.label(jambes)
tailles = nd.sum(jambes, lab, range(1, n + 1))
gros = np.argsort(tailles)[::-1][:2] + 1
gros = sorted(gros, key=lambda k: xx[lab == k].mean())        # [avant (à gauche), arrière]
assert len(gros) == 2

def jambe(k):
    m = lab == k
    m = nd.binary_dilation(m, iterations=2) & plein & (etiq != 0) & (yy > 212 * E)
    couche = im.copy(); couche[..., 3] = np.where(m, a, 0)
    # on prolonge la cuisse vers le haut, elle reste cachée sous le pagne
    haut = 26 * E
    for col in np.where(m.any(0))[0]:
        ys = np.where(m[:, col])[0]; y0 = ys.min()
        if y0 > yy[m].min() + 14 * E: continue
        couleur = im[min(y0 + 4 * E, ys.max()), col]
        couche[max(0, y0 - haut):y0 + 2, col] = couleur
    ys, xs = np.where(m)
    hx = xs[ys < ys.min() + 8 * E].mean(); hy = ys.min() - 16 * E
    bas = ys > ys.max() - 12 * E
    fx, fy = xs[bas].mean(), ys[bas].mean()
    repos = np.arctan2(hx - fx, fy - hy)                      # positif : pied vers l'avant (la gauche)
    return couche, (hx, hy), repos, np.hypot(fx - hx, fy - hy), ys.max()

avant, arriere = jambe(gros[0]), jambe(gros[1])
torse = im.copy()
torse[..., 3] = np.where(plein & ~((lab == gros[0]) | (lab == gros[1])), a, 0)
# le trait noir entre pagne et peau reste avec le torse
SOL = max(avant[4], arriere[4])

def premultiplie(c):
    o = c.copy(); o[..., :3] *= o[..., 3:4] / 255; return o

def poser(dest, couche):
    dest *= 1 - couche[..., 3:4] / 255
    dest += couche

def pivoter(couche, centre, angle, dx, dy):
    # angle positif : sens des aiguilles d'une montre à l'écran
    c, s = np.cos(angle), np.sin(angle); cx, cy = centre
    M = np.float32([[c, -s, cx - c * cx + s * cy + dx], [s, c, cy - s * cx - c * cy + dy]])
    return cv2.warpAffine(couche, M, (L_ * E, H_ * E), flags=cv2.INTER_CUBIC)

def bosse(cx, cy, sx, sy):
    return np.exp(-(((xx - cx * E) / (sx * E)) ** 2 + ((yy - cy * E) / (sy * E)) ** 2)).astype(np.float32)
TETE = bosse(82, 70, 55, 52); GOURDIN = bosse(172, 65, 30, 55); VENTRE = bosse(84, 176, 34, 30)
MAIN = bosse(30, 92, 26, 34); PAGNE = bosse(95, 232, 70, 16)

def souple(couche, f):
    dx = np.zeros(xx.shape, np.float32); dy = np.zeros_like(dx)
    def pousse(zone, ax, ay):
        nonlocal dx, dy
        dx += zone * ax * E; dy += zone * ay * E
    pousse(TETE, 1.3 * np.sin(f - .9), 2.2 * np.sin(2 * f - 1.1))
    pousse(GOURDIN, 3.2 * np.sin(f - 1.2), 3.4 * np.sin(2 * f - 1.9))
    pousse(VENTRE, .9 * np.sin(f - 1.0), 2.4 * np.sin(2 * f - 2.2))
    pousse(MAIN, .8 * np.sin(f - 1.4), 2.0 * np.sin(2 * f - 1.7))
    pousse(PAGNE, 2.6 * np.sin(f - .5), 0)
    return cv2.remap(couche, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_CUBIC)

pa, pb, pt = premultiplie(avant[0]), premultiplie(arriere[0]), premultiplie(torse)
sombre = pb.copy(); sombre[..., :3] *= np.float32([.72, .72, .78])      # la jambe du fond est dans l'ombre

def image(k):
    f = 2 * np.pi * k / IMAGES
    angles = [AMPLI * np.sin(f), AMPLI * np.sin(f + np.pi)]
    leves = [max(0, np.cos(f)), max(0, np.cos(f + np.pi))]
    appui = angles[0] if np.cos(f) <= 0 else angles[1]
    longueur = (avant[3] + arriere[3]) / 2
    bassin = longueur * (1 - np.cos(appui)) - 1.6 * E * abs(np.cos(f))   # monte au passage, descend au contact
    toile = np.zeros((H_ * E, L_ * E, 4), np.float32)
    for (couche, (hx, hy), repos, long_, bas), dessin, ang, leve, cote in ((arriere, sombre, angles[1], leves[1], -1), (avant, pa, angles[0], leves[0], 1)):
        pied = SOL - LEVE * E * leve                                    # hauteur voulue pour le pied
        y_hanche_pied = hy + bassin + long_ * np.cos(ang) + (bas - (hy + long_ * np.cos(repos)))
        poser(toile, pivoter(dessin, (hx, hy), ang - repos, cote * RAPPROCHE * E, bassin + (pied - y_hanche_pied)))
    penche = -.012 + .022 * np.sin(f)
    centre = (((avant[1][0] + arriere[1][0]) / 2), (avant[1][1] + arriere[1][1]) / 2)
    poser(toile, pivoter(souple(pt, f), centre, penche, 0, bassin))
    al = toile[..., 3:4]
    rgb = np.where(al > .5, toile[..., :3] * 255 / np.maximum(al, .5), 0)
    o = Image.fromarray(np.clip(np.dstack([rgb, al[..., 0]]), 0, 255).astype(np.uint8), 'RGBA')
    return o.resize((L_, H_), Image.LANCZOS)

if __name__ == '__main__':
    feuille = Image.new('RGBA', (L_ * IMAGES, H_))
    for k in range(IMAGES):
        feuille.paste(image(k), (k * L_, 0))
    feuille.save(RACINE / 'ressources' / 'troll_rasta_marche.webp', quality=90, method=6)
    if len(sys.argv) > 1:
        feuille.save(sys.argv[1])
        dbg = np.zeros_like(im); dbg[...] = im
        dbg[lab == gros[0]] = (255, 0, 0, 255); dbg[lab == gros[1]] = (0, 255, 0, 255)
        Image.fromarray(dbg.astype(np.uint8), 'RGBA').save(sys.argv[2])
