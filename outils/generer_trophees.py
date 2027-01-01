#!/usr/bin/env python3
"""Statuettes en or, une par monde, coulées à partir des dessins de Robin ; et le fond de la page des trophées (celui du livre, retitré).
Sorties : ressources/trophees/st0..5.webp et tr_fond.webp."""
import sys, re, io, base64, cv2, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
from generer_reliefs import normales
from generer_trolls import lire
from generer_gobelins import detoure
R = Path(__file__).resolve().parent.parent; D = R / 'ressources/trophees'; GOB = R / 'ressources/gobelins'
W, H, SOL = 440, 552, 430                                   # image, et hauteur du dessus du socle
def gob(n, col=1): a = np.array(Image.open(GOB / f'{n}.webp').convert('RGBA')); return a[:, :a.shape[1] // col]
def bull():
    im = np.array(Image.open(GOB / 'planche_bulldozer.jpg').convert('RGB'))[735:1449, 1710:2576]; m = detoure(im); lab, n = nd.label(nd.binary_dilation(m, iterations=2)); t = np.bincount(lab.ravel()); t[0] = 0
    m = m & (lab == t.argmax()); return np.dstack([im, m * 255]).astype(np.uint8)
def troll(n, p): a = lire(n)[p]; al = a[..., 3:]; return np.dstack([np.where(al > 1, a[..., :3] * 255 / np.maximum(al, 1), 0), al]).clip(0, 255).astype(np.uint8)
# dessin, hauteur, décalage x, couleur de la pierre du socle
ST = [(lambda: troll('mont', 1), 372, 8, (70, 84, 96)), (lambda: gob('cracheur6'), 336, 18, (96, 40, 30)), (lambda: troll('chev', 1), 378, 0, (74, 98, 138)),
      (lambda: troll('rasta', 0), 330, 0, (44, 86, 52)), (bull, 282, 0, (84, 66, 46)), (lambda: gob('fronde6'), 346, -6, (112, 54, 84))]
OR = np.float32([[28, 12, 4], [92, 46, 8], [164, 98, 18], [222, 158, 40], [252, 208, 88], [255, 240, 176], [255, 254, 240]]); PAS = [0, .17, .36, .56, .74, .90, 1]
def dore(v): v = np.clip(v, 0, 1); return np.dstack([np.interp(v, PAS, OR[:, k]) for k in range(3)])
def couler(c):
    """le dessin devient du métal : on garde les traits et le modelé, plus les couleurs"""
    a = c[..., 3].astype(np.float32) / 255; f = c[..., :3].astype(np.float32); L = cv2.GaussianBlur(f @ np.float32([.33, .5, .17]), (0, 0), .8); s = c.shape[0] / 420
    G = lambda x, r: cv2.GaussianBlur(x.astype(np.float32), (0, 0), r * s); m = G(L * a, 13) / np.maximum(G(a, 13), .05); plat = np.clip((L - m) / 110, -.6, .6)      # détail sans la teinte d'origine
    nx, ny, cr = normales(c, s); nx, ny = nx / 127.5 - 1, ny / 127.5 - 1; nx, ny = G(nx, 1.5), G(ny, 1.5); nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, .02, 1))
    def l(x, y, z): q = np.sqrt(x * x + y * y + z * z); return (nx * x + ny * y + nz * z) / q
    dif = np.clip(l(-.55, .70, .62), 0, 1); rx, ry = 2 * nz * nx, 2 * nz * ny
    horizon = .5 + .5 * np.tanh((ry - .10) * 3.4)                                                                 # ciel clair, sol sombre, comme un vrai reflet de métal
    spec = np.clip(l(-.42, .62, .95), 0, 1) ** 26; contre = np.clip(l(.85, -.10, .35), 0, 1) ** 5
    v = .16 + .34 * dif + .22 * horizon + .46 * plat + .16 * contre; v *= .60 + .40 * (cr / 255); encre = np.clip((62 - L) / 46, 0, 1); v = v * (1 - .62 * encre) + .62 * spec * (1 - .5 * encre)
    o = dore(v); o += (contre[..., None] * np.float32([60, 26, 4]))                                               # reflet chaud à droite
    return np.dstack([np.clip(o, 0, 255), a * 255]).astype(np.uint8)
def socle(teinte, k):
    """deux marches de pierre polie, filets d'or, plaque"""
    q = 3; im = Image.new('RGBA', (W * q, H * q)); d = ImageDraw.Draw(im); cx = W / 2
    def cyl(y, h, r, e, coul, metal=False):
        x = np.linspace(-1, 1, int(2 * r * q)); s = np.sqrt(np.clip(1 - x ** 2, 0, 1)); li = .30 + .62 * np.exp(-((x + .42) / .30) ** 2) + .22 * np.exp(-((x - .74) / .13) ** 2) + .10 * s
        col = dore(.14 + .80 * li[None])[0] if metal else np.clip(np.float32(coul)[None] * (.45 + 1.15 * li[:, None]) + 46 * np.exp(-((x + .42) / .10) ** 2)[:, None], 0, 255)
        for i, c in enumerate(col):
            X = (cx - r) * q + i; b = e * s[i]; d.line([(X, (y + b) * q), (X, (y + h + b) * q)], fill=tuple(int(v) for v in c) + (255,))
    def dessus(y, r, e, c0, c1):
        g = Image.new('RGBA', im.size); n = ImageDraw.Draw(g)
        for i in range(24, 0, -1): t = i / 24; n.ellipse([(cx - r * t - 6 * (1 - t)) * q, (y - e * t) * q, (cx + r * t - 6 * (1 - t)) * q, (y + e * t) * q], fill=tuple(int(a * t + b * (1 - t)) for a, b in zip(c0, c1)) + (255,))
        im.alpha_composite(g)
    clair = tuple(min(255, int(c * 1.5 + 26)) for c in teinte); fonce = tuple(int(c * .9) for c in teinte)
    cyl(SOL + 54, 34, 192, 27, teinte); cyl(SOL + 46, 9, 196, 27, 0, True); dessus(SOL + 46, 196, 27, (120, 70, 12), (216, 150, 38)); dessus(SOL + 45, 187, 25, fonce, clair)
    cyl(SOL + 9, 36, 164, 23, teinte); cyl(SOL + 1, 9, 168, 23, 0, True); dessus(SOL + 1, 168, 23, (120, 70, 12), (222, 156, 40)); dessus(SOL, 159, 21, fonce, clair)
    # plaque d'or avec le numéro du monde
    d.rounded_rectangle([(cx - 62) * q, (SOL + 39) * q, (cx + 62) * q, (SOL + 69) * q], 8 * q, fill=(60, 30, 6, 255)); g = np.zeros((26 * q, 120 * q), np.float32); yy, xx = np.mgrid[0:26 * q, 0:120 * q]; g = .80 - .42 * yy / (26 * q) + .16 * np.exp(-((xx - yy * .6) / q / 120 - .22) ** 2 * 90)
    pl = Image.fromarray(dore(g).astype(np.uint8)); ma = Image.new('L', pl.size); ImageDraw.Draw(ma).rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], 7 * q, fill=255); im.paste(pl, (int((cx - 60) * q), (SOL + 41) * q), ma)
    f = ImageFont.truetype('/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf', 19 * q); t = 'MONDE ' + str(k + 1)
    d.text((cx * q, (SOL + 55) * q), t, font=f, fill=(255, 238, 170, 255), anchor='mm'); d.text((cx * q, (SOL + 54) * q), t, font=f, fill=(78, 38, 6, 255), anchor='mm')
    return im.resize((W, H), Image.LANCZOS)
def statue(k):
    src, haut, dx, teinte = ST[k]; c = src(); ys, xs = np.where(c[..., 3] > 90); c = c[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
    g = Image.fromarray(couler(c)); e = haut / g.height; e = min(e, 424 / g.width); g = g.resize((round(g.width * e), round(g.height * e)), Image.LANCZOS); x, y = round(W / 2 - g.width / 2 + dx), SOL + 9 - g.height
    x = max(2, min(W - g.width - 2, x)); o = socle(teinte, k)
    # ombre et reflet de la statue sur la pierre
    al = g.getchannel('A'); om = Image.new('L', (W, H)); om.paste(al.resize((g.width, max(1, g.height // 9))), (x + 10, SOL - g.height // 18 + 4)); om = om.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .62))
    zone = Image.new('L', (W, H)); ImageDraw.Draw(zone).ellipse([W / 2 - 159, SOL - 21, W / 2 + 159, SOL + 21], fill=255); om = Image.fromarray(np.minimum(np.array(om), np.array(zone))); o.paste(Image.new('RGB', (W, H), (10, 4, 2)), (0, 0), om)
    # cerne sombre, pour rester lisible sur le parchemin
    A = Image.new('L', (W, H)); A.paste(al, (x, y)); ce = Image.fromarray(cv2.GaussianBlur(cv2.dilate(np.array(A), np.ones((5, 5))), (0, 0), .9)); q = Image.new('RGBA', (W, H)); q.paste((44, 20, 5, 255), (0, 0, W, H), ce); q.paste(g, (x, y), g)
    o.alpha_composite(q); o.save(D / f'st{k}.webp', quality=88, method=6); print(k, g.size, (D / f'st{k}.webp').stat().st_size // 1024, 'ko')
def fond():
    """le cadre du livre, avec un autre titre, sans la ligne des éléments ; et la planche de l'étagère, prise dans le bois du cadre"""
    S = (R / 'jeu/gobelins-contre-trolls.html').read_text(); im = Image.open(io.BytesIO(base64.b64decode(re.search(r"['\"]?\blv_fond['\"]?:\s*['\"]data:image/\w+;base64,([^'\"]+)", S)[1]))).convert('RGBA'); a = np.array(im).astype(np.float32)
    rng = np.random.default_rng(3)
    for x0, x1, y0, y1, br in ((516, 986, 14, 72, 2.2), (340, 1160, 572, 646, 1.2)):
        g, d = a[y0:y1, x0 - 7:x0 - 1, :3].mean(1), a[y0:y1, x1 + 1:x1 + 7, :3].mean(1); g, d = (cv2.GaussianBlur(v[:, None], (0, 0), sigmaX=.01, sigmaY=1.2)[:, 0] for v in (g, d)); u = np.linspace(0, 1, x1 - x0)[None, :, None]
        n = cv2.GaussianBlur(rng.normal(size=(y1 - y0, x1 - x0)).astype(np.float32), (0, 0), sigmaX=22, sigmaY=.8); a[y0:y1, x0:x1, :3] = g[:, None] * (1 - u) + d[:, None] * u + (n / n.std() * br)[..., None]
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); q = 3; t = 'MES TROPHÉES'; f = ImageFont.truetype('/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf', 47 * q); w, h = 480, 76
    m = Image.new('L', (w * q, h * q)); ImageDraw.Draw(m).text((w * q / 2, h * q / 2 + 2 * q), t, font=f, fill=255, anchor='mm'); e = Image.new('L', m.size); ImageDraw.Draw(e).text((w * q / 2, h * q / 2 + 4 * q), t, font=f, fill=255, anchor='mm', stroke_width=3 * q)
    yy = np.linspace(0, 1, h * q)[:, None].repeat(w * q, 1); c = Image.fromarray(dore(.97 - .62 * np.clip((yy - .25) / .5, 0, 1)).astype(np.uint8)); pos = (751 - w // 2, 44 - h // 2)
    for c_, m_ in ((Image.new('RGB', m.size, (52, 26, 12)), e), (c, m)): im.paste(c_.resize((w, h), Image.LANCZOS), pos, m_.resize((w, h), Image.LANCZOS))
    im.save(D / 'tr_fond.webp', quality=86, method=6)
    b = np.array(im)[19:64, 172:418, :3]; b = np.hstack([b, b[:, ::-1]] * 3)[:, :1290]; bord = np.ones(b.shape[:2], np.uint8) * 255; p = Image.fromarray(np.dstack([b, bord])); d = ImageDraw.Draw(p); d.rectangle([0, 0, 1289, 44], outline=(40, 20, 10, 255), width=3)
    o = Image.new('RGBA', (1310, 84)); s_ = Image.new('L', o.size); ImageDraw.Draw(s_).rectangle([16, 40, 1294, 62], fill=150); o.paste((60, 30, 10, 255), (0, 0, 1310, 84), s_.filter(ImageFilter.GaussianBlur(7))); o.alpha_composite(p, (10, 4)); o.save(D / 'tr_planche.webp', quality=86, method=6)
if __name__ == '__main__':
    if not sys.argv[1:]: fond()
    for k in map(int, sys.argv[1:] or range(6)): statue(k)
