"""Liens entre panoramas : pièces voisines par une porte (linteau) ou par un espace ouvert, et
position des flèches dans chaque image équirectangulaire (u, v), d'après la caméra Blender du panorama
(hauteur 1,60 m, lacet vers le point visé de la pièce).
Usage : python pano_links.py <maquette-v2.json> <rooms-v2.json> <sortie pano.json>"""
import json, math, sys
from collections import deque
import numpy as np

M = json.load(open(sys.argv[1], encoding="utf-8")); R = json.load(open(sys.argv[2], encoding="utf-8"))
G, HALF = 0.05, 7.4
CFG = {"L": dict(src="in", fac="a:3", y0=13.32, D=13.9), "F4": dict(src="in4", fac="a:6", y0=23.58, D=13.8)}
SKIP_IDS = {"L": set(), "F4": {"l1-placard", "l1-dressing"}}   # F4 : placard et dressing occupés par les armoires
EXTRA = {"F4": [("l1-cuisine", "l1-balcon")]}   # porte-fenêtre de la cuisine sur le balcon
APTS = {"L1": ("L", 1, "F3 traversant (étages 1 à 5)"), "L2": ("L", 2, "F3 sur rue (étages 1 à 5)"), "F4": ("F4", 1, "F4 des 6e et 7e étages")}
EYE = 1.6


def uv_of(cam_p, yaw, q, qz=0.05):
    """Direction du point q (plan) vue depuis la caméra (plan, 1,60 m, lacet Blender `yaw`)."""
    dx, dy, dz = q[0] - cam_p[0], q[1] - cam_p[1], qz - EYE
    fwd = (-math.sin(yaw), math.cos(yaw)); right = (math.cos(yaw), math.sin(yaw))
    f = dx * fwd[0] + dy * fwd[1]; r = dx * right[0] + dy * right[1]
    lon = math.atan2(r, f); lat = math.atan2(dz, math.hypot(dx, dy))
    return round(.5 + lon / (2 * math.pi), 4), round(.5 + lat / math.pi, 4)


import os
POS = {}
for k_ in ("L", "F4"):
    f_ = os.path.join(sys.argv[4], f"positions_{k_}.json") if len(sys.argv) > 4 else ""
    if f_ and os.path.exists(f_): POS[k_] = json.load(open(f_))
out = {"logements": {}}
for key, C in CFG.items():
    rooms = R[key]["rooms"]
    nx, ny = int(14.8 / G) + 1, int(C["D"] / G) + 1
    block = np.zeros((nx, ny), bool); lintels = []
    def mark(x0, y0, x1, y1):
        block[max(0, int(x0 / G)):min(nx, int(math.ceil(x1 / G))), max(0, int(y0 / G)):min(ny, int(math.ceil(y1 / G)))] = True
    for b in M["boxes"]:
        t, x0, y0, x1, y1, h0, h1, k = b
        if t == C["src"]:
            full = h0 < .1 and h1 >= 2.5
            lin = h0 >= 2.0 and h1 >= 3.15 and (x1 - x0 < .35 or y1 - y0 < .35)
            if full or lin: mark(x0, y0, x1, y1)
            if lin: lintels.append((x0, y0, x1, y1))
        elif t == C["fac"] and h0 - C["y0"] < 2.4 and h1 - C["y0"] > .6:
            mark(x0, y0, x1, y1)
    owner = -np.ones((nx, ny), int)
    def room_at(px, py):
        x, z = px - HALF, -py
        for i, r in enumerate(rooms):
            for a, b_, c, d in r["rects"]:
                if a - .01 <= x <= c + .01 and b_ - .01 <= z <= d + .01: return i
        return None
    for i, r in enumerate(rooms):
        for a, b_, c, d in r["rects"]:
            owner[int(round((a + HALF) / G)):int(round((c + HALF) / G)), int(round(-d / G)):int(round(-b_ / G))] = i
    adj = {}
    def link(i, j, via):
        if i is None or j is None or i == j: return
        adj.setdefault(i, {}).setdefault(j, via); adj.setdefault(j, {}).setdefault(i, via)
    # espaces ouverts : cases voisines de pièces différentes, sans mur entre elles
    for a in range(nx - 1):
        for b_ in range(ny - 1):
            o = owner[a, b_]
            if o < 0: continue
            for c, d in ((a + 1, b_), (a, b_ + 1)):
                o2 = owner[c, d]
                if o2 >= 0 and o2 != o and not block[a, b_] and not block[c, d]:
                    link(o, o2, None)
    # portes : de part et d'autre de chaque linteau
    for (x0, y0, x1, y1) in lintels:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if (x1 - x0) > (y1 - y0): a, b_ = room_at(cx, y0 - .35), room_at(cx, y1 + .35)
        else: a, b_ = room_at(x0 - .35, cy), room_at(x1 + .35, cy)
        link(a, b_, (cx, cy))
    for apt, (k2, lg, titre) in APTS.items():
        if k2 != key: continue
        idx = [i for i, r in enumerate(rooms) if r["lg"] == lg and r["id"] not in SKIP_IDS[key]]
        for a_, b2 in EXTRA.get(key, []):
            ia = next(i for i in idx if rooms[i]["id"] == a_); ib = next(i for i in idx if rooms[i]["id"] == b2); link(ia, ib, None)
        pieces = []
        for i in idx:
            r = rooms[i]
            p = (r["view"]["p"][0] + HALF, -r["view"]["p"][1]); t = (r["view"]["t"][0] + HALF, -r["view"]["t"][1])
            yaw = math.atan2(-(t[0] - p[0]), t[1] - p[1])
            if r["id"] in POS.get(key, {}):          # position réellement retenue par render_panos.py
                p = tuple(POS[key][r["id"]]["p"]); yaw = POS[key][r["id"]]["yaw"]
            liens = []
            for j, via in adj.get(i, {}).items():
                if j not in idx: continue
                rj = rooms[j]
                q = via if via else (rj["view"]["p"][0] + HALF, -rj["view"]["p"][1])
                # flèche posée au sol, à mi-chemin vers la porte ou la pièce voisine (au plus 2,5 m)
                dx, dy = q[0] - p[0], q[1] - p[1]; dist = math.hypot(dx, dy) or 1
                k = min(1.0, 2.5 / dist) * (.75 if via else .6)
                u, v = uv_of(p, yaw, (p[0] + dx * k, p[1] + dy * k))
                liens.append({"to": rj["id"], "nom": rj["name"], "u": u, "v": v})
            far = max(((a0 + HALF, -b0), (c0 + HALF, -b0), (a0 + HALF, -d0), (c0 + HALF, -d0)) for a0, b0, c0, d0 in r["rects"])
            corners = [pt for a0, b0, c0, d0 in r["rects"] for pt in ((a0 + HALF, -b0), (c0 + HALF, -b0), (a0 + HALF, -d0), (c0 + HALF, -d0))]
            q = max(corners, key=lambda pt: math.hypot(pt[0] - p[0], pt[1] - p[1]))
            regard = uv_of(p, yaw, q, EYE)[0]
            pieces.append({"id": r["id"], "nom": r["name"], "img": f"{key.lower()}_{r['id']}.webp", "regard": regard,
                           "pos": [round(p[0], 2), round(p[1], 2)], "liens": liens})
        out["logements"][apt] = {"titre": titre, "pieces": pieces}
        print(apt, len(pieces), "pièces,", sum(len(p["liens"]) for p in pieces), "liens")
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
