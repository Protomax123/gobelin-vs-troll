#!/usr/bin/env python3
"""Trolls en haute définition, à partir des planches de Robin (ressources/trolls/planche_<nom>.jpg, 4 poses : marche, arme levée, frappe, touché).
Sorties dans ressources/trolls/ : <nom>_m.webp (cycle de marche, 16 images sur 2 lignes), <nom>_a.webp (levée, frappe, touché),
leurs reliefs <nom>_m_r.webp et <nom>_a_r.webp, et trolls.json (tailles, ancrages, foulée, pointe des armes).
Tout est rigide : buste d'un bloc, cuisse et mollet qui tournent autour de la hanche et du genou."""
import json, sys, cv2, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
from generer_gobelins import detoure
from generer_reliefs import normales
D = Path(__file__).resolve().parent.parent / 'ressources' / 'trolls'
N, COL, F = 16, 8, 1.5                    # images du cycle, colonnes, pixels par unité d'écran
# ech : unités d'écran par pixel de planche ; pos : x du milieu des pieds ; pied : x du pied arrière ; av/ar : contour des jambes ; h, g, c : hanche, genou, cheville
T = {
 'rasta': dict(ech=.196, x=(60, 700, 1190, 1888), pos=(330, 935, 1690, 2085), pied=(487, 1085, 1830, 2235), leve=(1240, 310), bas=(1215, 1140),
  av=[183,1006,201,996,214,992,225,1004,248,997,261,1030,269,1019,287,1043,300,1060,300,1180,80,1180,80,1010,175,1012], hav=(243,958), gav=(228,1036), cav=(235,1130),
  ar=[396,1037,414,1023,422,1036,439,1011,450,1025,457,1013,477,1023,481,1002,498,1011,518,1017,560,1020,570,1185,420,1185,396,1110], har=(462,955), gar=(462,1052), car=(505,1125)),
 'punk': dict(ech=.196, x=(30, 700, 1180, 1806), pos=(340, 940, 1705, 2090), pied=(520, 1090, 1845, 2240), leve=(1270, 310), bas=(1195, 1150),
  av=[203,990,220,982,246,978,251,1002,264,991,277,1025,292,1010,303,1031,310,1045,310,1175,90,1175,90,1000], hav=(255,935), gav=(238,1022), cav=(245,1125),
  ar=[412,1045,424,1043,442,1007,460,1023,471,998,496,1011,506,1004,526,1012,560,1015,590,1060,590,1200,430,1200,412,1080], har=(475,945), gar=(480,1045), car=(520,1125)),
 'chev': dict(ech=.196, x=(30, 700, 1155, 1840), pos=(365, 945, 1685, 2085), pied=(545, 1105, 1830, 2245), leve=(1285, 225), bas=(1170, 785),
  av=[224,1000,245,1004,262,1010,272,1018,284,1034,298,1038,309,1030,320,1026,331,1058,340,1075,340,1215,120,1215,120,1010,210,1000], hav=(272,965), gav=(250,1052), cav=(265,1155),
  ar=[428,1050,434,1054,445,1056,451,1046,475,1041,506,1033,524,1029,537,1027,549,1032,615,1090,615,1220,470,1220,440,1110,428,1075], har=(485,975), gar=(497,1080), car=(545,1155)),
 'moto': dict(ech=.196, x=(40, 710, 1192, 1815), pos=(370, 945, 1715, 2055), pied=(550, 1095, 1860, 2205), leve=(1275, 260), bas=(1210, 1190),
  av=[234,1007,258,998,272,994,285,1023,304,1015,315,1044,321,1040,330,1057,335,1070,335,1225,110,1225,110,1015], hav=(287,955), gav=(262,1060), cav=(265,1160),
  ar=[427,1050,438,1026,449,1043,470,998,489,1012,498,1028,510,1038,526,1041,543,1044,562,1041,585,1040,630,1080,630,1235,470,1235,440,1100], har=(490,955), gar=(495,1078), car=(550,1160)),
 'mont': dict(ech=.28, x=(35, 735, 1236, 1955), pos=(390, 985, 1750, 2100), pied=(610, 1140, 1900, 2255), leve=(1340, 290), bas=(1255, 1150),
  av=[231,967,246,956,283,949,288,985,305,968,312,1016,325,1001,340,1031,345,1045,345,1210,105,1210,105,1100,200,975], hav=(292,905), gav=(270,1022), cav=(285,1130),
  ar=[450,1030,456,1006,462,997,479,1017,495,962,524,1008,533,972,550,994,566,981,573,1007,577,978,599,996,640,1030,690,1060,690,1225,530,1225,470,1110,450,1060], har=(535,915), gar=(545,1062), car=(615,1130)),
 'rat': dict(ech=.205, x=(20, 672, 1172, 1945), pos=(390, 935, 1690, 2140), pied=(390, 1115, 1690, 2240), leve=(1185, 340), bas=(1185, 850))}
def poly(p, f, ad=0):
    m = np.zeros(f, np.uint8); cv2.fillPoly(m, [np.array(p, np.int32).reshape(-1, 2)], 255)
    return (cv2.GaussianBlur(m, (0, 0), ad) if ad else m).astype(np.float32) / 255
def poser(d, c): d *= 1 - c[..., 3:] / 255; d += c
def tourner(c, o, a, dx=0, dy=0):
    k, s = np.cos(a), np.sin(a); x, y = o
    return np.clip(cv2.warpAffine(c, np.float32([[k, -s, x - k * x + s * y + dx], [s, k, y - s * x - k * y + dy]]), c.shape[1::-1], flags=cv2.INTER_LINEAR), 0, 255)
def pt(p, o, a): k, s = np.cos(a), np.sin(a); x, y = p[0] - o[0], p[1] - o[1]; return np.array([o[0] + k * x - s * y, o[1] + s * x + k * y])
def ombrer(c, f): return c * np.float32([f, f, f + .04, 1])
def reduire(c, k):
    c = cv2.resize(c, (round(c.shape[1] * k), round(c.shape[0] * k)), interpolation=cv2.INTER_AREA); a = c[..., 3:]
    c = c.copy(); c[..., :3] = np.where(a > 1, c[..., :3] * 255 / np.maximum(a, 1), 0); return np.clip(c, 0, 255).astype(np.uint8)

def ebarber(c, m):
    """retire du corps les bouts de contour laissés au bord d'un membre découpé"""
    b = cv2.dilate((m > .02).astype(np.uint8), np.ones((29, 29), np.uint8)) > 0
    a = (c[..., 3] > 90).astype(np.uint8); o = cv2.dilate(cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))), np.ones((5, 5), np.uint8))
    return c * np.where(b & (o == 0), 0, 1)[..., None]

def lire(nom):
    """les 4 poses détourées, prémultipliées ; chacune ne garde que son plus gros morceau (cadre x) et les bouts voisins"""
    im = np.array(Image.open(D / f'planche_{nom}.jpg').convert('RGB')); m = detoure(im); lab, n = nd.label(nd.binary_dilation(m, iterations=2)); obj = nd.find_objects(lab); t = np.bincount(lab.ravel()); poses = []
    gros = sorted(sorted(range(1, n + 1), key=lambda i: -t[i])[:4], key=lambda i: obj[i - 1][1].start)
    for i in gros:
        a = m & (lab == i); poses.append(np.dstack([im * a[..., None], a * 255]).astype(np.float32))
    return poses
def bas(p, x, l=70): return int(np.where(p[:, max(0, x - l):x + l, 3].max(1) > 60)[0].max()) + 1

def jambe(im, contour, h, g, c):
    """cuisse et mollet, avec un recouvrement rond au genou ; la cuisse continue sous le pagne"""
    f = im.shape[:2]; m = poly(contour, f); j = im * m[..., None]; ys, xs = np.where((m > .5) & (im[..., 3] > 200)); y0 = ys.min()
    for x in np.unique(xs):
        y = ys[xs == x].min()
        if y < y0 + 62:
            s = min(y + 9, f[0] - 1)
            if j[s, x, 3] > 200: j[y - 75:s, x] = j[s, x]
    # pas de fente dans la cuisse prolongée : chaque ligne est pleine d'un bord à l'autre
    for y in range(max(0, y0 - 60), y0 + 75):
        q = np.where(j[y, :, 3] > 200)[0]
        if len(q) > 1:
            r = np.arange(q[0], q[-1] + 1); t = j[y, r, 3] < 200
            if t.any():
                for k in range(4): j[y, r[t], k] = np.interp(r[t], q, j[y, q, k])
    g, c = np.array(g, float), np.array(c, float); u = (c - g) / np.hypot(*(c - g)); yy, xx = np.mgrid[0:f[0], 0:f[1]]; d = (xx - g[0]) * u[0] + (yy - g[1]) * u[1]
    r = 46; rond = (np.hypot(xx - g[0], yy - g[1]) < r).astype(np.float32)
    haut = cv2.GaussianBlur(np.maximum((d < 0).astype(np.float32), rond * (d < 26)), (0, 0), 2); mol = cv2.GaussianBlur((d > -12).astype(np.float32), (0, 0), 4)
    return j * haut[..., None], j * mol[..., None], m

def marche(nom, im):
    t = T[nom]; f = im.shape[:2]; sol = bas(im, t['pied'][0]); torse = im.copy(); J = []
    for k in ('av', 'ar'):
        cu, mo, m = jambe(im, t[k], t['h' + k], t['g' + k], t['c' + k]); torse = ebarber(torse * (1 - m[..., None]), m)
        h, g, c = (np.array(t[q + k], float) for q in 'hgc'); pied = np.array([c[0], sol]); J.append((cu, mo, h, g, c, np.arctan2(h[0] - pied[0], pied[1] - h[1]), pied))
    # petits restes de contour des jambes
    a = torse[..., 3] > 60; lab, n = nd.label(a); s = np.bincount(lab.ravel()); s[0] = 0; torse *= (s[lab] > 400)[..., None]
    L = np.mean([sol - j[2][1] for j in J]); A = .40 if nom != 'mont' else .36; ims = []
    for i in range(N):
        ph = 2 * np.pi * i / N; o = np.zeros_like(im); bob = -.018 * L * np.cos(2 * ph) * 2.2
        for k, dec, cote in ((1, np.pi, -1), (0, 0, 1)):
            cu, mo, h, g, c, rep, pied = J[k]; q = ph + dec
            an = A * (np.sin(q) if np.cos(q) > 0 else np.arcsin(np.clip(np.sin(q), -1, 1)) * 2 / np.pi); vol = max(0, np.cos(q)); plie = -.95 * vol ** 1.3       # jambe en l'air quand elle passe vers l'avant (à gauche)
            a = an - rep; dx = cote * L * .10
            ge = pt(g, h, a); b = a + plie                                                              # le mollet part vers l'arrière
            cuisse = tourner(cu, h, a, dx, bob); mollet = tourner(mo, g, b, ge[0] - g[0] + dx, ge[1] - g[1] + bob)
            tout = np.zeros_like(im); poser(tout, mollet); poser(tout, cuisse)
            y = int(np.where(tout[..., 3].max(1) > 60)[0].max()) + 1; leve = vol * L * .10
            tout = tourner(tout, (0, 0), 0, 0, sol - leve - y); poser(o, ombrer(tout, .72) if k else tout)
        centre = ((J[0][2][0] + J[1][2][0]) / 2, J[0][2][1]); poser(o, tourner(torse, centre, .022 * np.sin(ph) - .01, 0, bob)); ims.append(o)
    return ims, sol, 4 * L * np.sin(A) * t['ech']

def galop(im):
    """le rat : quatre pattes, corps qui bondit, queue qui ondule"""
    f = im.shape[:2]; sol = 1135; yy, xx = np.mgrid[0:f[0], 0:f[1]].astype(np.float32)
    # contour retiré du corps, contour de la patte (épaule comprise), articulation, milieu, amplitude, phase, devant
    P = [([198,1003,222,1012,248,1036,240,1046,205,1052,170,1062,165,1130,105,1130,105,1070,150,1045,172,1030],)*2 + ((228,1008), -.05, .55, .5, 0),
         ([386,1057,400,1053,443,1037,456,1050,458,1075,420,1145,330,1145,330,1112,405,1080],)*2 + ((428,1012), -.15, .55, np.pi + .5, 0),
         ([262,1046,283,1034,330,1050,354,1054,337,1074,290,1087,262,1094,240,1150,175,1150,175,1095,225,1058], [262,1046,285,1022,292,985,322,962,358,980,374,1020,360,1050,337,1074,290,1087,262,1094,240,1150,175,1150,175,1095,225,1058], (332,1000), -.05, .58, 0, 1),
         ([592,983,625,983,680,1080,680,1118,596,1118,588,1040,560,1056,505,1048,500,1034,560,1040,588,1022], [480,910,535,880,575,925,592,983,625,983,680,1080,680,1118,596,1118,588,1040,560,1056,505,1048,478,1010], (535,955), .18, .46, np.pi, 1)]
    corps = im.copy(); pat = []
    for ote, garde, o, mi, am, ph, dev in P:
        mo = poly(ote, f); corps = ebarber(corps * (1 - mo[..., None]), mo); m = np.maximum(poly(garde, f, 7), mo) if dev else mo; j = im * m[..., None]
        if not dev:                                       # la patte du fond continue sous le ventre
            ys, xs = np.where((mo > .5) & (im[..., 3] > 200)); y0 = ys.min()
            for x in np.unique(xs):
                y = ys[xs == x].min()
                if y < y0 + 40 and j[y + 9, x, 3] > 200: j[y - 45:y + 9, x] = j[y + 9, x]
        pat.append((j, o, mi, am, ph, dev))
    a = corps[..., 3] > 60; lab, n = nd.label(a); s = np.bincount(lab.ravel()); s[0] = 0; corps *= (s[lab] > 300)[..., None]
    queue = np.clip((xx - 555) / 110, 0, 1) * (yy < 925); troll = 1 / (1 + np.exp((yy - 800 + np.abs(xx - 380) * .1) / 14)) * (xx < 560); ims = []
    for i in range(N):
        ph = 2 * np.pi * i / N; o = np.zeros_like(im); saut = -26 * max(0, np.sin(ph + .5)) + 6; tang = .06 * np.sin(ph - .4); C = (390, 1000)
        def patte(p, somb):
            j, oo, mi, am, q, _ = p; r = tourner(j, oo, mi + am * np.sin(ph + q)); r = tourner(r, C, tang, 0, saut); poser(o, ombrer(r, .72) if somb else r)
        for p in pat[:2]: patte(p, True)
        dy = troll * 9 * np.sin(ph - 1.1) + queue * 22 * np.sin(ph - 1 - queue * 1.8); dx = queue * 8 * np.sin(ph - .4)
        c = np.clip(cv2.remap(corps, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR), 0, 255)
        poser(o, tourner(c, C, tang, 0, saut))
        for p in pat[2:]: patte(p, False)
        ims.append(o)
    return ims, sol, 104

def cadre(ims, dec):
    """boîte commune, autour du point des pieds"""
    b = []
    for o, (px, py) in zip(ims, dec):
        ys, xs = np.where(o[..., 3] > 40); b.append((xs.min() - px, ys.min() - py, xs.max() - px, ys.max() - py))
    b = np.array(b); return int(b[:, 0].min()) - 12, int(b[:, 1].min()) - 12, int(b[:, 2].max()) + 12, int(b[:, 3].max()) + 12
def planche(nom, ims, dec, ech, col, s):
    x0, y0, x1, y1 = cadre(ims, dec); k = ech * F; cel = []
    for o, (px, py) in zip(ims, dec):
        g = cv2.copyMakeBorder(o, 400, 400, 400, 400, cv2.BORDER_CONSTANT, value=0); px += 400; py += 400; cel.append(reduire(g[py + y0:py + y1, px + x0:px + x1], k))
    h, w = cel[0].shape[:2]; w -= w % 2; h -= h % 2; lig = -(-len(cel) // col); G = np.zeros((h * lig, w * col, 4), np.uint8); B = [np.zeros((h * lig // 2, w * col // 2), np.float32) for _ in 'xyc']; B[0] += 127.5; B[1] += 127.5; B[2] += 255
    for i, c in enumerate(cel):
        c = c[:h, :w]; X, Y = i % col * w, i // col * h; G[Y:Y + h, X:X + w] = c
        for q, n in zip(B, normales(c, s)): q[Y // 2:Y // 2 + h // 2, X // 2:X // 2 + w // 2] = cv2.resize(n.astype(np.float32), (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    Image.fromarray(G).save(D / f'{nom}.webp', quality=86, method=6); Image.fromarray(np.clip(np.vstack(B), 0, 255).astype(np.uint8)).save(D / f'{nom}_r.webp', quality=80, method=6)
    return [w, h, round(w / F, 1), round(h / F, 1), round(-x0 * ech, 1), round(-y0 * ech, 1), len(cel), col]

if __name__ == '__main__':
    J = D / 'trolls.json'; res = json.loads(J.read_text()) if J.exists() else {}
    for nom in sys.argv[1:] or T:
        t = T[nom]; P = lire(nom); e = t['ech']; s = .55 if nom != 'mont' else .75
        ims, sol, foulee = galop(P[0][:, :800]) if nom == 'rat' else marche(nom, P[0][:, :800])
        r = dict(m=planche(nom + '_m', ims, [(t['pos'][0], sol)] * N, e, COL, s), foulee=round(foulee))
        so = [bas(P[k], t['pied'][k]) if nom != 'rat' else (0, 1168, 1135, 1165)[k] for k in range(4)]
        r['a'] = planche(nom + '_a', P[1:], [(t['pos'][k], so[k]) for k in (1, 2, 3)], e, 3, s)
        r['leve'] = [round((t['leve'][0] - t['pos'][1]) * e), round((t['leve'][1] - so[1]) * e)]; r['bas'] = [round((t['bas'][0] - t['pos'][2]) * e), round((t['bas'][1] - so[2]) * e)]
        res[nom] = r; print(nom, r, flush=True)
    J.write_text(json.dumps(res, separators=(',', ':')))
