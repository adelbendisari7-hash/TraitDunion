"""Recale la luminosité des panoramas HD des pièces sans fenêtre sur celle des panoramas du site.
Gain appliqué en lumière linéaire (gamma 2,2), calculé sur la moyenne de l'image entière.
Usage : python match_hd.py  (traite les fichiers présents dans panos_hd, écrit <nom>.png en place, garde l'original en _brut)"""
import os, cv2, numpy as np

B = "C:/Users/Adel/Desktop/immobillier/blender-assets/scenes"
FILL = ["l_l2-entree", "l_l1-degagement", "l_l1-dressing", "l_l1-rangement", "f4_l1-couloir"]  # WC : nouveau cadrage, pas de recalage
for n in FILL:
    hd, old, raw = f"{B}/panos_hd/{n}.png", f"{B}/panos/{n}.png", f"{B}/panos_hd/{n}_brut.png"
    if not os.path.exists(raw):
        if not os.path.exists(hd): continue
        os.replace(hd, raw)
    a = cv2.imread(raw).astype(np.float32) / 255
    o = cv2.imread(old).astype(np.float32) / 255
    la, lo = a ** 2.2, o ** 2.2
    small = cv2.resize(la, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_AREA)
    g = lo.mean() / max(small.mean(), 1e-6)
    out = np.clip(la * g, 0, 1) ** (1 / 2.2)
    cv2.imwrite(hd, (out * 255 + .5).astype(np.uint8))
    print(f"{n}: gain {g:.2f}")
