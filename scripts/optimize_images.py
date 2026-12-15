"""Convertit les rendus 4K en WebP (grand format + vignette) dans public/img/.
Usage : python -I scripts/optimize_images.py "<dossier des rendus>"
"""
import os, sys
from PIL import Image

src = sys.argv[1]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "img", "rendus")
os.makedirs(out, exist_ok=True)
files = sorted(f for f in os.listdir(src) if f.lower().endswith(".jpg"))
for i, f in enumerate(files, 1):
    im = Image.open(os.path.join(src, f)).convert("RGB")
    for w, suffix, q in ((2400, "", 80), (800, "-s", 72)):
        c = im.copy()
        c.thumbnail((w, w))
        c.save(os.path.join(out, f"rendu-{i:02d}{suffix}.webp"), "WEBP", quality=q, method=6)
    print(f, "->", f"rendu-{i:02d}")
