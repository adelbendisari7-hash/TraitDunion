"""Pièces des logements v2 par remplissage depuis les étiquettes, sur une grille de 5 cm :
murs, poteaux, cloisons et linteaux des intérieurs (in / in4) + façade de l'étage (a:3 / a:6).
Sortie : rooms-v2.json (rectangles de sol, emprise, point de vue de visite, fenêtres).
Usage : python rooms_flood.py maquette-v2.json rooms-v2.json"""
import json, sys, re, unicodedata
from collections import deque
import numpy as np

M = json.load(open(sys.argv[1], encoding="utf-8"))
G = 0.05
HALF = 7.4
CFG = {
    "L": dict(src="in", fac="a:3", y0=13.32, H=3.42, D=13.9, rooms=M["rooms"]),
    "F4": dict(src="in4", fac="a:6", y0=23.58, H=3.42, D=13.8, rooms=M["f4rooms"]),
}
TYPE = [("Ch.", "chambre"), ("Séjour", "salon"), ("Salon", "salon"), ("Repas", "sejour"), ("Cuisine", "cuisine"),
        ("SdB", "sdb"), ("Salle de bain", "sdb"), ("WC", "wc"), ("Balcon", "exterieur"), ("Dressing", "rangement"),
        ("Rangement", "rangement"), ("Placard", "rangement")]
def rtype(n):
    for k, t in TYPE:
        if n.startswith(k): return t
    return "circ"
def slug(n, lg):
    s = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
    return f"l{lg}-" + re.sub(r"[^a-z0-9]+", "-", s).strip("-")

out = {}
for key, C in CFG.items():
    nx, ny = int(14.8 / G) + 1, int(C["D"] / G) + 1
    block = np.zeros((nx, ny), bool)
    top = C["H"] - 0.2
    def mark(x0, y0, x1, y1, pad=0.0):
        i0, i1 = max(0, int((x0 - pad) / G)), min(nx, int(np.ceil((x1 + pad) / G)))
        j0, j1 = max(0, int((y0 - pad) / G)), min(ny, int(np.ceil((y1 + pad) / G)))
        block[i0:i1, j0:j1] = True
    walls = []
    for b in M["boxes"]:
        t, x0, y0, x1, y1, h0, h1, k = b
        if t == C["src"]:
            full = h0 < 0.1 and h1 >= 2.5
            lintel = h0 >= 2.0 and h1 >= top - 0.05 and (x1 - x0 < 0.35 or y1 - y0 < 0.35)
            if full or lintel: mark(x0, y0, x1, y1); walls.append(b)
        elif t == C["fac"]:
            r0, r1 = h0 - C["y0"], h1 - C["y0"]
            if r0 < 2.4 and r1 > 0.6: mark(x0, y0, x1, y1)
    # bord du plateau
    block[0, :] = block[-1, :] = True; block[:, 0] = block[:, -1] = True
    rooms = []
    owner = -np.ones((nx, ny), int)
    for idx, (name, area, lx, ly, lg) in enumerate(C["rooms"]):
        si, sj = int(lx / G), int(ly / G)
        if block[si, sj]:  # étiquette sur un mur : case libre la plus proche
            best = None
            for r in range(1, 30):
                for di in range(-r, r + 1):
                    for dj in (-r, r):
                        for a, c in ((si + di, sj + dj), (si + dj, sj + di)):
                            if 0 <= a < nx and 0 <= c < ny and not block[a, c]: best = (a, c); break
                        if best: break
                    if best: break
                if best: break
            si, sj = best
        if owner[si, sj] >= 0: continue
        owner[si, sj] = idx
        rooms.append([idx, name, area, lx, ly, lg, (si, sj)])
    # croissance simultanée depuis toutes les étiquettes : un espace ouvert se partage entre ses pièces
    q = deque(r[6] for r in rooms)
    while q:
        i, j = q.popleft(); o = owner[i, j]
        for a, c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= c < ny and not block[a, c] and owner[a, c] < 0:
                owner[a, c] = o; q.append((a, c))
    res = []
    for idx, name, area, lx, ly, lg, _ in rooms:
        if not lg: continue
        mask = owner == idx
        # rectangles de sol (décomposition gloutonne par bandes)
        rects, used = [], np.zeros_like(mask)
        for i in range(nx):
            j = 0
            while j < ny:
                if mask[i, j] and not used[i, j]:
                    j2 = j
                    while j2 < ny and mask[i, j2] and not used[i, j2]: j2 += 1
                    i2 = i + 1
                    while i2 < nx and mask[i2, j:j2].all() and not used[i2, j:j2].any(): i2 += 1
                    used[i:i2, j:j2] = True
                    rects.append([round(i * G - HALF, 3), round(-j2 * G, 3), round(i2 * G - HALF, 3), round(-j * G, 3)])
                    j = j2
                else: j += 1
        ii, jj = np.nonzero(mask)
        bbox = [ii.min() * G - HALF, -(jj.max() + 1) * G, (ii.max() + 1) * G - HALF, -jj.min() * G]
        # point de vue : dans la pièce érodée de 40 cm, coin qui voit le plus loin
        er = mask.copy()
        for _ in range(8):
            e2 = er.copy()
            e2[1:, :] &= er[:-1, :]; e2[:-1, :] &= er[1:, :]; e2[:, 1:] &= er[:, :-1]; e2[:, :-1] &= er[:, 1:]
            er = e2
        if not er.any(): er = mask
        ei, ej = np.nonzero(er)
        cx, cy = ii.mean(), jj.mean()
        best = None
        for (ci, cj) in ((ii.min(), jj.min()), (ii.max(), jj.min()), (ii.min(), jj.max()), (ii.max(), jj.max())):
            k = np.argmin((ei - ci) ** 2 + (ej - cj) ** 2)
            pi, pj = ei[k], ej[k]
            dist = np.sqrt(((ii - pi) ** 2 + (jj - pj) ** 2).max())
            if best is None or dist > best[0]: best = (dist, pi, pj)
        _, pi, pj = best
        ti, tj = cx + (cx - pi) * 0.8, cy + (cy - pj) * 0.8
        res.append(dict(id=slug(name, lg), name=name, area=area, lg=lg, type=rtype(name),
                        cx=round(lx - HALF, 3), cz=round(-ly, 3), rects=rects,
                        x0=round(bbox[0], 3), z0=round(bbox[1], 3), x1=round(bbox[2], 3), z1=round(bbox[3], 3),
                        m2=round(mask.sum() * G * G, 2),
                        view=dict(p=[round(pi * G - HALF, 3), round(-pj * G, 3)], t=[round(ti * G - HALF, 3), round(-tj * G, 3)])))
    # fenêtres (vitrages de la façade de l'étage), en coordonnées monde, hauteurs relatives au plancher
    wins = []
    for b in M["boxes"]:
        t, x0, y0, x1, y1, h0, h1, k = b
        if t == C["fac"] and k.startswith("#7f9bab"):
            front = y1 < C["D"] / 2
            wins.append(dict(dir="x", at=round(-(y1 if front else y0), 3), front=front, inward=-1 if front else 1,
                             from_=round(x0 - HALF, 3), to=round(x1 - HALF, 3), sill=round(h0 - C["y0"], 3), top=round(h1 - C["y0"], 3)))
    out[key] = dict(rooms=res, windows=wins, H=C["H"], y0=C["y0"])
    print(key, len(res), "pièces :", ", ".join(f"{r['name']} {r['m2']} m² (plan {r['area']})" for r in res))
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
