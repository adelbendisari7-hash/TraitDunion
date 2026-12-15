"""Ressources CC0 (Poly Haven) pour les intérieurs détaillés : matières 2K complètes et modèles glTF 2K.
Usage : python fetch_v3.py <dossier de destination>     Licence : CC0 – https://polyhaven.com/license"""
import json, os, sys, urllib.request

DST = sys.argv[1]
UA = {"User-Agent": "residence-interieurs/1.0"}
TEXTURES = ["white_oak_veneer", "oak_veneer_01", "ash_veneer", "hinoki_planks", "rough_linen", "fabric_pattern_07",
            "clay_plaster", "plastered_wall", "terrazzo_tiles", "smooth_concrete_floor", "marble_tiles", "wood_floor",
            "black_oak_veneer", "white_plaster_rough_01", "long_white_tiles", "granite_tile"]
MODELS = ["modern_ceiling_lamp_01", "ceramic_vase_02", "ceramic_vase_03", "ceramic_vase_04", "wicker_basket_01",
          "wooden_bowl_01", "potted_plant_02", "potted_plant_04", "planter_pot_clay", "wooden_display_shelves_01",
          "side_table_01", "modern_wooden_cabinet", "standing_picture_frame_01", "decorative_book_set_01",
          "pachira_aquatica_01", "anthurium_botany_01", "calathea_orbifolia_01", "tea_set_01"]
HDRI = {"jour_oran": "kloofendal_48d_partly_cloudy_puresky"}

def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        return json.load(r)

def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return 0
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dest, "wb") as f:
        data = r.read(); f.write(data)
    return len(data)

total = 0
for tid in TEXTURES:
    f = get_json(f"https://api.polyhaven.com/files/{tid}")
    for src, name in (("Diffuse", "diff"), ("nor_gl", "nor_gl"), ("Rough", "rough"), ("AO", "ao"), ("Displacement", "disp")):
        if src in f and "2k" in f[src]:
            fmt = "png" if name in ("nor_gl", "disp") and "png" in f[src]["2k"] else "jpg"
            total += download(f[src]["2k"][fmt]["url"], os.path.join(DST, "textures", tid, f"{tid}_{name}_2k.{fmt}"))
    print("texture", tid, flush=True)
for mid in MODELS:
    f = get_json(f"https://api.polyhaven.com/files/{mid}")
    if "gltf" not in f:
        print("modèle sans glTF, ignoré :", mid, sorted(f)); continue
    g = f["gltf"]["2k"]["gltf"]
    base = os.path.join(DST, "models", mid)
    total += download(g["url"], os.path.join(base, os.path.basename(g["url"])))
    for rel, inc in g.get("include", {}).items():
        total += download(inc["url"], os.path.join(base, rel))
    print("modèle", mid, flush=True)
for key, hid in HDRI.items():
    f = get_json(f"https://api.polyhaven.com/files/{hid}")
    total += download(f["hdri"]["2k"]["hdr"]["url"], os.path.join(DST, "hdri", f"{key}.hdr"))
print("téléchargé", round(total / 1e6, 1), "Mo")
