"""Harmonise l'exposition d'images rendues (espace linéaire) puis écrit des .webp.
Usage : python expo.py <sortie_dir> <cible_srgb_moyenne> <fichiers...>  (une version -s.webp de 640 px en plus si --small)"""
import sys, numpy as np
from PIL import Image
out, target, *files = sys.argv[1:]
small = '--small' in files; files = [f for f in files if f != '--small']
target = float(target) / 255
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - .055)
for f in files:
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    L = lin(a)
    lum = (L * [.2126, .7152, .0722]).sum(-1)
    # gain pour amener la luminance médiane (perçue) vers la cible
    med = np.median(srgb(lum))
    k = (lin(np.array(target)) / max(lin(np.array(med)), 1e-4))
    k = float(np.clip(k, .45, 2.6))
    X = L * k
    W = 2.2  # blanc : au-delà, saturé ; épaule douce (Reinhard étendu) pour garder les lampes
    X = X * (1 + X / (W * W)) / (1 + X)
    o = np.clip(srgb(np.clip(X, 0, 1)), 0, 1)
    im = Image.fromarray((o * 255 + .5).astype(np.uint8))
    name = f.replace('\\', '/').split('/')[-1].rsplit('.', 1)[0]
    im.save(f'{out}/{name}.webp', quality=84, method=6)
    if small:
        s = im.copy(); s.thumbnail((640, 640), Image.LANCZOS); s.save(f'{out}/{name}-s.webp', quality=80, method=6)
    print(name, f'médiane {med*255:.0f} -> gain {k:.2f}')
