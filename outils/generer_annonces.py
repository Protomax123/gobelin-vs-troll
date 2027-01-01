#!/usr/bin/env python3
"""Noms des trolls en lettres de pierre (comme « TROLL » dans le logo), pour leur entrée en scène.
Sorties : ressources/annonces/an_<troll>.webp. Police Erica One (licence libre OFL, ressources/polices/)."""
import cv2, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
R = Path(__file__).resolve().parent.parent; D = R / 'ressources/annonces'; P = str(R / 'ressources/polices/EricaOne-Regular.ttf'); PN = str(R / 'ressources/polices/ArchivoBlack-Regular.ttf')     # le N d'Erica One se lit « H » en petit : on prend celui d'Archivo Black
E = 2.4                                                     # pixels par unité d'écran
W, H = 384, 150                                             # taille à l'écran
NOMS = {'punk': ('TROLL', 'PUNK'), 'rat': ('CHEVAUCHEUR', 'DE RAT'), 'chev': ('TROLL', 'CHEVALIER'), 'moto': ('MOTOCROSS', 'SANS MOTO'),
        'dres': ('DRESSEUR', 'DE GOBELIN'), 'phaco': ('CHEVAUCHEUR', 'DE PHACOCHÈRE'), 'rombo': ('TROLL', 'ROMBO')}
def bruit(rng, h, w, s): n = cv2.GaussianBlur(rng.normal(size=(h, w)).astype(np.float32), (0, 0), s); return (n - n.mean()) / n.std()
def ligne(txt, cy, large, haut, rng, pente=3.2, gigue=True):
    """masque d'une ligne : chaque lettre est un peu tournée et décalée ; la ligne tient dans large x haut"""
    S = 4; w, h = round(W * E), round(H * E); f = ImageFont.truetype(P, 200); esp = 13
    fn = ImageFont.truetype(PN, 200); hm = lambda q, c: q.getbbox(c, anchor='ms'); rN = -hm(f, 'H')[1] / -hm(fn, 'N')[1]; L = [(c, fn.getlength('N') * rN * 1.02 if c == 'N' else f.getlength(c)) for c in txt]; tot = sum(l for _, l in L) + esp * (len(L) - 1); k = min(large * E / tot, haut * E / 150); f = ImageFont.truetype(P, round(200 * k)); fN = ImageFont.truetype(PN, round(200 * k * rN)); bas = f.getbbox('H', anchor='mm')[3]; x = (w - tot * k) / 2
    m = np.zeros((h, w), np.float32)
    for i, (c, l) in enumerate(L):
        if c != ' ':
            g = Image.new('L', (w, h)); q = ImageDraw.Draw(g)
            if c == 'N': q.text((x + l * k / 2, cy * E + bas), c, font=fN, fill=255, anchor='ms', stroke_width=max(1, round(4 * k)))
            else: q.text((x + l * k / 2, cy * E), c, font=f, fill=255, anchor='mm')
            a = (rng.uniform(-pente, pente)) if gigue else 0; dy = rng.uniform(-2.0, 2.0) * E if gigue else 0
            M = cv2.getRotationMatrix2D((x + l * k / 2, cy * E), a, 1 + (rng.uniform(-.04, .05) if gigue else 0)); M[1, 2] += dy
            m = np.maximum(m, cv2.warpAffine(np.array(g).astype(np.float32) / 255, M, (w, h), flags=cv2.INTER_CUBIC))
        x += (l + esp) * k
    return np.clip(m, 0, 1)
def glisse(m, dx, dy): return nd.shift(m, (dy, dx), order=1, mode='constant')
def pose(o, c, a): a = a[..., None]; o[..., :3] = o[..., :3] * (1 - a) + c * a; o[..., 3] = np.maximum(o[..., 3], a[..., 0])
def relief(m, r):
    """bord biseauté : lumière d'en haut à gauche"""
    d = np.minimum(cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5), r) / r; z = cv2.GaussianBlur(np.sqrt(np.clip(1 - (1 - d) ** 2, 0, 1)).astype(np.float32) * r, (0, 0), 1.3)
    gy, gx = np.gradient(z); return (-gx * -.55 - gy * -.80 + .9) / np.sqrt(gx ** 2 + gy ** 2 + 1)
def fait(nom):
    rng = np.random.default_rng(sum(map(ord, nom))); w, h = round(W * E), round(H * E); o = np.zeros((h, w, 4), np.float32); a, b = NOMS[nom]
    haut = ligne('NOUVEAU TROLL !', 15, 210, 20, rng, 0, False); petit = a == 'TROLL'
    l1 = ligne(a, 52, 360, 30 if petit else 40, rng); l2 = ligne(b, 104, 372, 62 if petit else 48, rng); pierre = np.maximum(l1, l2)
    # lueur sombre derrière, pour rester lisible sur tous les décors
    tout = np.maximum(pierre, haut); fond = cv2.GaussianBlur(cv2.dilate(tout, np.ones((9, 9))), (0, 0), 9); pose(o, np.float32([22, 10, 20]), np.clip(fond * .55, 0, .55))
    def socle(m, ep, lar):
        ext = m.copy()
        for i in range(1, ep + 1): ext = np.maximum(ext, glisse(m, i * .45, i))
        el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * lar + 1,) * 2); pose(o, np.float32([26, 17, 20]), cv2.GaussianBlur(cv2.dilate(ext, el), (0, 0), .8)); return ext
    # « NOUVEAU TROLL ! » : braise, comme le « VS » du logo
    ext = socle(haut, 5, 5); pose(o, np.float32([130, 30, 12]), ext); yy = np.mgrid[0:h, 0:w][0] / E; u = np.clip((yy - 6) / 18, 0, 1)[..., None]
    pose(o, np.float32([255, 232, 110]) * (1 - u) + np.float32([255, 122, 26]) * u, haut)
    # pierre
    ext = socle(pierre, 10, 6); pose(o, np.float32([46, 49, 60]), ext)
    gr = bruit(rng, h, w, 14) * .05 + bruit(rng, h, w, 4) * .035 + bruit(rng, h, w, 1.1) * .03; lum = np.clip(relief(pierre, 6) * .86 + gr, .25, 1.15)
    c = np.float32([226, 229, 230])[None, None] * lum[..., None] * (1.06 - .22 * np.clip((yy - 35) / 95, 0, 1))[..., None]
    # fissures : lignes brisées dans chaque lettre
    fi = Image.new('L', (w, h)); d = ImageDraw.Draw(fi); dist = cv2.distanceTransform((pierre > .5).astype(np.uint8), cv2.DIST_L2, 5); lab, n = nd.label(pierre > .5)
    for i, z in enumerate(nd.find_objects(lab)):
        if (lab[z] == i + 1).sum() < 900: continue
        for _ in range(rng.integers(1, 3)):
            ys, xs = np.where((lab[z] == i + 1) & (dist[z] < 3)); q = rng.integers(len(ys)); x, y = xs[q] + z[1].start, ys[q] + z[0].start; cx, cy = (z[1].start + z[1].stop) / 2, (z[0].start + z[0].stop) / 2; an = np.arctan2(cy - y, cx - x) + rng.uniform(-.6, .6)
            for s in range(rng.integers(3, 6)):
                X, Y = x + np.cos(an) * rng.uniform(7, 14), y + np.sin(an) * rng.uniform(7, 14); d.line([(x, y), (X, Y)], fill=255, width=max(1, 4 - s)); x, y = X, Y; an += rng.uniform(-.9, .9)
    fi = cv2.GaussianBlur(np.array(fi).astype(np.float32) / 255, (0, 0), .6)
    c = c * (1 - .72 * fi[..., None]) + 38 * np.clip(glisse(fi, 1.4, 1.4) - fi, 0, 1)[..., None]
    # mousse accrochée au-dessus des lettres
    m = pierre > .5; bord = m & ~glisse(pierre, 0, 1.5 * E * 2.4).__gt__(.5); mo = cv2.GaussianBlur((bord & (bruit(rng, h, w, 9) > .45)).astype(np.float32), (0, 0), 1.5); mo = np.clip((mo + .22 * bruit(rng, h, w, 1.6) * (mo > .1) - .35) * 4, 0, 1)
    vert = np.float32([112, 150, 52])[None, None] * (1 + .22 * bruit(rng, h, w, 1.5)[..., None]) * np.clip(lum, .6, 1.1)[..., None]; c = c * (1 - mo[..., None]) + vert * mo[..., None]
    pose(o, np.clip(c, 0, 255), pierre)
    Image.fromarray(np.dstack([np.clip(o[..., :3], 0, 255), np.clip(o[..., 3], 0, 1) * 255]).astype(np.uint8)).save(D / f'an_{nom}.webp', quality=84, method=6)
def titre(nom, txt, large, haut):
    """une seule ligne, en lettres de braise"""
    rng = np.random.default_rng(5); w, h = round(W * E), round(H * E); o = np.zeros((h, w, 4), np.float32); m = ligne(txt, 40, large, haut, rng, 1.6)
    ext = m.copy()
    for i in range(1, 10): ext = np.maximum(ext, glisse(m, i * .4, i))
    pose(o, np.float32([26, 12, 14]), cv2.GaussianBlur(cv2.dilate(ext, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))), (0, 0), .8)); pose(o, np.float32([132, 34, 12]), ext)
    yy = np.mgrid[0:h, 0:w][0] / E; u = np.clip((yy - 22) / 36, 0, 1)[..., None]; c = (np.float32([255, 240, 140]) * (1 - u) + np.float32([255, 120, 20]) * u) * (.72 + .30 * relief(m, 6))[..., None]; pose(o, np.clip(c, 0, 255), m)
    Image.fromarray(np.dstack([np.clip(o[..., :3], 0, 255), np.clip(o[..., 3], 0, 1) * 255]).astype(np.uint8)[:round(78 * E)]).save(D / f'{nom}.webp', quality=86, method=6)
if __name__ == '__main__':
    titre('ti_trophee', 'NOUVEAU TROPHÉE !', 372, 46)
    titre('ti_ultime', 'NIVEAU ULTIME', 330, 50)
    for n in NOMS: fait(n)
