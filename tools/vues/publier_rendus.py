"""Publie les rendus Blender sur le site :
- vues depuis les étages : blender-assets/scenes/vues/vue_eN-rue.png -> public/img/360/ (+ -s.webp) et une photo
  cadrée vers le boulevard dans public/img/photos/ (affiche du bloc et brochures) ;
- panoramas d'ambiance : blender-assets/scenes/panos_amb/*_<ambiance>.png -> public/img/360/ et champ « amb » de pano.json.
Usage : python tools/vues/publier_rendus.py [--vues]   (--vues : publie aussi les vues d'étage calculées)"""
import glob, json, os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from pano_to_photo import extract
ROOT = 'C:/Users/Adel/Desktop/immobillier'
SITE = f'{ROOT}/site/public/img'

import numpy as np
def _lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def _srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - .055)
def match_expo(im, ref):
    """Ramène la luminance médiane de im à celle de ref (gain linéaire borné, épaule douce)."""
    a = np.asarray(im).astype(np.float32) / 255; r = np.asarray(ref.resize(im.size)).astype(np.float32) / 255
    la, lr = _lin(a), _lin(r)
    k = float(np.clip(np.median((lr * [.2126, .7152, .0722]).sum(-1)) / max(np.median((la * [.2126, .7152, .0722]).sum(-1)), 1e-4), .8, 1.8))
    X = la * k; W = 2.2; X = X * (1 + X / (W * W)) / (1 + X) * (1 + 1 / W) if k > 1 else X
    return Image.fromarray((np.clip(_srgb(np.clip(X, 0, 1)), 0, 1) * 255 + .5).astype(np.uint8)), k

def pano_webp(png, name, ref=None):
    im = Image.open(png).convert('RGB')
    if ref is not None:
        im, k = match_expo(im, ref); print('   gain', round(k, 2))
    if im.width != 2560: im = im.resize((2560, 1280), Image.LANCZOS)
    im.save(f'{SITE}/360/{name}.webp', quality=82, method=6)
    im.resize((1024, 512), Image.LANCZOS).save(f'{SITE}/360/{name}-s.webp', quality=74, method=6)

for png in (sorted(glob.glob(f'{ROOT}/blender-assets/scenes/vues/vue_e*-rue.png')) if '--vues' in sys.argv else []):
    name = os.path.basename(png)[:-4]
    pano_webp(png, name)
    extract(png, 0.5, 84, -6, 1500, 1000).save(f'{SITE}/photos/{name}.webp', quality=84, method=6)
    print('vue', name)

data = json.load(open(f'{SITE}/360/pano.json', encoding='utf-8'))
found = {}
for png in sorted(glob.glob(f'{ROOT}/blender-assets/scenes/panos_amb/*_*.png')):
    base = os.path.basename(png)[:-4]
    m = re.match(r'^(l|f4)_(.+)_(contemporain|mediterraneen)$', base)
    if not m: continue
    ref = Image.open(f'{SITE}/360/{m.group(1)}_{m.group(2)}.webp').convert('RGB')
    pano_webp(png, base, ref)
    found.setdefault((m.group(1), m.group(2)), []).append(m.group(3))
    print('ambiance', base)
for apt, A in data['logements'].items():
    kind = 'f4' if apt == 'F4' else 'l'
    for p in A['pieces']:
        amb = found.get((kind, p['id']))
        if amb: p['amb'] = sorted(set(amb))
json.dump(data, open(f'{SITE}/360/pano.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('pano.json mis à jour :', sum(len(v) for v in found.values()), 'variantes')
