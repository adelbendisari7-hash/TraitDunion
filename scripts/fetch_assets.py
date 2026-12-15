"""Télécharge les ressources CC0 de Poly Haven (HDRI, textures, modèles 3D).

Usage : python -I scripts/fetch_assets.py   (depuis le dossier site/)
Licence : CC0 – https://polyhaven.com/license
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "assets")
UA = {"User-Agent": "residence-site-builder/1.0"}

HDRIS = {
    "day": "kloofendal_48d_partly_cloudy_puresky",
    "dusk": "qwantani_dusk_2_puresky",
    "night": "qwantani_night_puresky",
    "overcast": "kloofendal_overcast_puresky",
}
TEXTURES = [
    "white_plaster_rough_01", "beige_wall_001", "exterior_wall_cladding",
    "dark_wooden_planks", "patterned_paving", "asphalt_02", "patio_tiles",
    "wood_floor", "marble_01", "long_white_tiles", "floor_tiles_06",
    "granite_tile", "fabric_pattern_07", "painted_metal_shutter",
]
MODELS = [
    "sofa_03", "modern_arm_chair_01", "modern_coffee_table_01", "side_table_01",
    "round_wooden_table_01", "dining_chair_02", "modern_wooden_cabinet",
    "modern_ceiling_lamp_01", "potted_plant_04", "pachira_aquatica_01",
    "throw_pillows_01", "outdoor_table_chair_set_01", "hanging_picture_frame_02",
    "ceramic_vase_01", "street_lamp_02", "planter_box_01", "Ottoman_01",
    "mid_century_lounge_chair",
]


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        return json.load(r)


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dest, "wb") as f:
        f.write(r.read())
    print("  ", os.path.relpath(dest, ROOT))


def main():
    for key, hid in HDRIS.items():
        f = get_json(f"https://api.polyhaven.com/files/{hid}")
        download(f["hdri"]["2k"]["hdr"]["url"], os.path.join(ROOT, "hdri", f"{key}.hdr"))

    for tid in TEXTURES:
        f = get_json(f"https://api.polyhaven.com/files/{tid}")
        for src, name in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
            if src in f:
                download(f[src]["1k"]["jpg"]["url"], os.path.join(ROOT, "textures", tid, f"{name}.jpg"))

    for mid in MODELS:
        f = get_json(f"https://api.polyhaven.com/files/{mid}")
        g = f["gltf"]["1k"]["gltf"]
        base = os.path.join(ROOT, "models", mid)
        download(g["url"], os.path.join(base, f"{mid}.gltf"))
        for rel, info in g.get("include", {}).items():
            download(info["url"], os.path.join(base, rel))
    print("OK")


if __name__ == "__main__":
    sys.exit(main())
