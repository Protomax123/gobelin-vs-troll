#!/usr/bin/env python3
"""Mondes 5 (mines gobelines) et 6 (plantations de Babylone), à partir des images de Robin (ressources/mondes/*_dessin.jpg).
Sorties dans ressources/mondes/ : carte5/6.webp (recalées sur la carte de la forêt, lue dans le jeu : mêmes places d'étapes),
fond5/6.webp (décor de combat), lv_monde4/5.webp (boutons du livre, faits avec les boutons existants et un bout de décor)."""
import re, io, base64, cv2, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = Path(__file__).resolve().parent.parent; D = R / 'ressources/mondes'; S = (R / 'jeu/gobelins-contre-trolls.html').read_text()
def jeu(n): return Image.open(io.BytesIO(base64.b64decode(re.search(r"['\"]?\b" + n + r"['\"]?:\s*['\"]data:image/\w+;base64,([^'\"]+)", S)[1]))).convert('RGBA')
def cartes():
    ref = jeu('carte4'); a = np.array(ref); o = cv2.SIFT_create(8000); k4, d4 = o.detectAndCompute(cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR), None)
    for n in (5, 6):
        m = cv2.imread(str(D / f'carte{n}_dessin.jpg')); k, d = o.detectAndCompute(m, None)
        g = [p for p, q in cv2.BFMatcher().knnMatch(d4, d, k=2) if p.distance < .7 * q.distance]
        M, _ = cv2.estimateAffine2D(np.float32([k4[p.queryIdx].pt for p in g]), np.float32([k[p.trainIdx].pt for p in g]), ransacReprojThreshold=3)
        m = cv2.GaussianBlur(m, (0, 0), .55); c = cv2.warpAffine(m, M, ref.size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        im = np.dstack([c[..., ::-1], a[..., 3]]); Image.fromarray(im).save(D / f'carte{n}.webp', quality=86, method=6)
def fonds():
    for n in (5, 6):
        f = Image.open(D / f'fond{n}_dessin.jpg').convert('RGB'); f.resize((1920, 1080), Image.LANCZOS).save(D / f'fond{n}.webp', quality=80, method=6)
def bouton(nom, modele, teinte, sat, val, texte, source, cx, cy, r, taille):
    b = np.array(jeu(modele)).astype(np.float32); h, w = b.shape[:2]; rgb = b[..., :3]
    # plaque : texte effacé ligne par ligne, entre des colonnes propres
    X0, X1 = 72, 182; g, d_ = np.median(rgb[:, X0 - 4:X0], 1), np.median(rgb[:, X1:X1 + 4], 1); u = np.linspace(0, 1, X1 - X0)[None, :, None]
    y0, y1 = 13, h - 12; rgb[y0:y1, X0:X1] = (g[y0:y1, None] * (1 - u) + d_[y0:y1, None] * u)
    hsv = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 0] = teinte / 2; hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255); hsv[..., 2] = np.clip(hsv[..., 2] * val, 0, 255)
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB); im = Image.fromarray(np.dstack([rgb, b[..., 3].astype(np.uint8)]))
    # médaillon : un rond découpé dans le décor
    q = 4; src = Image.open(D / source).convert('RGB').crop((cx - r, cy - r, cx + r, cy + r)); C = (34.5, 35.5); ray = 25
    ron = src.resize((ray * 2 * q,) * 2, Image.LANCZOS); ma = Image.new('L', ron.size); ImageDraw.Draw(ma).ellipse((0, 0, ron.width - 1, ron.height - 1), fill=255)
    om = Image.new('L', ron.size); ImageDraw.Draw(om).ellipse((6, 6, ron.width - 7, ron.height - 7), fill=255); om = np.array(om.filter(ImageFilter.GaussianBlur(8))).astype(np.float32)[..., None] / 255
    ron = Image.fromarray((np.array(ron) * (.45 + .55 * om)).astype(np.uint8)); p = (round(C[0] - ray), round(C[1] - ray))
    im.paste(ron.resize((ray * 2,) * 2, Image.LANCZOS), p, ma.resize((ray * 2,) * 2, Image.LANCZOS))
    # texte clair, contour sombre
    t = Image.new('L', (w * q, h * q)); f = ImageFont.truetype('/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf', taille * q); xy = (78 * q, 35 * q)
    ImageDraw.Draw(t).text((xy[0], xy[1] + 5), texte, font=f, fill=255, anchor='lm', stroke_width=5); o = Image.new('L', t.size); ImageDraw.Draw(o).text(xy, texte, font=f, fill=255, anchor='lm')
    for m, c in ((t, (40, 24, 14)), (o, (246, 232, 200))): im.paste(Image.new('RGB', im.size, c), (0, 0), m.resize((w, h), Image.LANCZOS))
    im.save(D / f'{nom}.webp', quality=92, method=6)
if __name__ == '__main__':
    cartes(); fonds()
    bouton('lv_monde4', 'lv_monde1', 42, .92, 1.0, 'Mines', 'fond5_dessin.jpg', 1092, 888, 78, 29)
    bouton('lv_monde5', 'lv_monde3', 172, .95, 1.02, 'Champs', 'fond6_dessin.jpg', 858, 828, 84, 29)
