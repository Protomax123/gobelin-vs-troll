#!/usr/bin/env python3
"""Relief des planches de trolls et du chef : ressources/trolls/<planche>_r.webp.
Trois bandes grises l'une sous l'autre, à mi-taille : normale x, normale y, creux. Le jeu s'en sert pour éclairer chaque image."""
import sys, cv2, numpy as np
from pathlib import Path
from PIL import Image
from generer_gobelins import dome
R = Path(__file__).resolve().parent.parent / 'ressources'; D = R / 'trolls'
P = {'marche': ('troll_rasta_marche.webp', 20), **{f'{n}_m': (f'troll_{n}_marche.webp', 16 if n == 'mont' else 20) for n in ('punk', 'chev', 'rat', 'moto', 'mont')},
     'punk_a': ('trolls/punk_a.png', 8), 'chev_a': ('trolls/chev_a.png', 8), 'rat_a': ('trolls/rat_a.png', 8), 'moto_a': ('trolls/moto_a.png', 7), 'mont_a': ('trolls/mont_a.png', 8),
     'pose': ('trolls/pose.png', 1), **{f'chef{k}': (f'trolls/chef{k}.png', 1) for k in range(4)}}

def normales(c, s):
    """s : taille du personnage par rapport aux gobelins (420 pixels)"""
    G = lambda x, r: cv2.GaussianBlur(x.astype(np.float32), (0, 0), max(.5, r * s))
    a = c[..., 3] > 110; rgb = c[..., :3].astype(np.float32); L = rgb @ np.float32([.3, .59, .11])
    dt = lambda m: cv2.distanceTransform(np.pad(m.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    gros = G(dome(dt(a), 62 * s), 4); encre = L < 50; seg = a & ~encre; moyen = G(dome(dt(seg), 15 * s), 1.6)
    flou = G(np.where(a, L, 0), 7) / np.maximum(G(a, 7), .05); fin = G(np.where(a, L - flou, 0), 1.1) * .045 * s
    h = gros * .85 + moyen * 1.05 + fin
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, gy, np.full_like(gx, .85)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    creux = np.clip((G(h, 9) - h) / (13 * s), 0, 1) * a
    return n[..., 0] * 127.5 + 127.5, n[..., 1] * 127.5 + 127.5, 255 * (1 - creux)

if __name__ == '__main__':
    for nom in sys.argv[1:] or P:
        f, nb = P[nom]; im = np.array(Image.open(R / f).convert('RGBA')); w = im.shape[1] // nb; h = im.shape[0]; bandes = [[], [], []]
        for k in range(nb):
            for b, x in zip(bandes, normales(im[:, k * w:k * w + w], h / 420)): b.append(x)
        o = np.vstack([cv2.resize(np.hstack(b).astype(np.float32), (w * nb // 2, h // 2), interpolation=cv2.INTER_AREA) for b in bandes])
        Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(D / f'{nom}_r.webp', quality=80, method=6); print(nom, im.shape[1], h, nb)
