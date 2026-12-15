"""Après le rendu : complète les images manquantes (fondu entre voisines rendues), produit
- site/public/film/vol/d/####.webp (ordinateur, 1920 px) et m/####.webp (téléphone, recadrage vertical 9:16, 1080 px de haut) ;
- site/public/film/vol/manifest.json ;
- une vidéo de contrôle du vol (MP4, 30 i/s, interpolation de mouvement) pour l'utilisateur.

Usage : python -I post_drone.py RENDUS_DIR SITE_DIR VIDEO_MP4 [--frames 150] [--focus-x 0.5]
"""
import sys, os, json, glob, subprocess, shutil, argparse
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("site"); ap.add_argument("video"); ap.add_argument("--frames", type=int, default=150)
ap.add_argument("--focus-x", type=float, default=.5)
A = ap.parse_args()
have = {int(os.path.basename(p)[1:5]): p for p in glob.glob(os.path.join(A.src, "f*.png"))}
assert have, "aucune image rendue"
keys = sorted(have)
out = os.path.join(A.site, "public", "film", "vol"); od, om = os.path.join(out, "d"), os.path.join(out, "m")
for d in (od, om): os.makedirs(d, exist_ok=True)
tmp = os.path.join(A.src, "_seq"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
def frame(f):
    if f in have: return Image.open(have[f]).convert("RGB")
    lo = max([k for k in keys if k < f], default=keys[0]); hi = min([k for k in keys if k > f], default=keys[-1])
    a, b = Image.open(have[lo]).convert("RGB"), Image.open(have[hi]).convert("RGB")
    return a if lo == hi else Image.blend(a, b, (f - lo) / (hi - lo))
for f in range(1, A.frames + 1):
    im = frame(f); w, h = im.size
    im.resize((1920, round(1920 * h / w)), Image.LANCZOS).save(os.path.join(od, f"{f:04d}.webp"), quality=80, method=5)
    cw = round(h * 9 / 16); x0 = max(0, min(w - cw, round(w * A.focus_x - cw / 2)))
    im.crop((x0, 0, x0 + cw, h)).resize((608, 1080), Image.LANCZOS).save(os.path.join(om, f"{f:04d}.webp"), quality=78, method=5)
    im.save(os.path.join(tmp, f"{f:04d}.png"))
size = lambda d: round(sum(os.path.getsize(p) for p in glob.glob(os.path.join(d, "*.webp"))) / 1e6, 1)
json.dump({"frames": A.frames, "rendered": len(keys), "desktop": "film/vol/d/", "mobile": "film/vol/m/", "ext": "webp",
           "mb_desktop": size(od), "mb_mobile": size(om)}, open(os.path.join(out, "manifest.json"), "w"))
# vidéo : uniquement les images calculées (aucune image inventée), 25 i/s
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "25", "-i", os.path.join(tmp, "%04d.png"),
                "-vf", "scale=1920:-2,format=yuv420p",
                "-c:v", "libx264", "-crf", "18", "-preset", "slow", A.video], check=True)
print(json.dumps({"rendered": len(keys), "interpolated": A.frames - len(keys), "mb_desktop": size(od), "mb_mobile": size(om), "video": A.video}))
