"""Copie le résultat du précalcul dans public/assets/baked (carte de lumière en WebP + métadonnées).
Usage : python -I tools/publish_bake.py <dossier sortie blender> [facteur d'exposition]
"""
import json, math, os, shutil, sys
from PIL import Image

src = sys.argv[1]
expo = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'baked')
os.makedirs(dst, exist_ok=True)
meta = json.load(open(os.path.join(src, 'bake.json')))
shutil.copy(os.path.join(src, 'f6-shell.glb'), os.path.join(dst, 'f6-shell.glb'))
Image.open(os.path.join(src, 'lightmap.png')).convert('RGB').save(os.path.join(dst, 'f6-lightmap.webp'), 'WEBP', quality=92, method=6)
# MeshBasicMaterial : sortie = albédo × texel × intensité / π ; texel = éclairement × échelle
intensity = math.pi * expo / meta['scale']
json.dump({'model': 'f6-shell.glb', 'lightmap': 'f6-lightmap.webp', 'intensity': round(intensity, 4), 'res': meta['res'], 'spp': meta['spp']},
          open(os.path.join(dst, 'f6.json'), 'w'), indent=1)
print('publié', meta, 'intensité', round(intensity, 3))
