"""Extrait une photo en perspective (cadrage appareil photo) d'un panorama équirectangulaire.
Usage : python pano_to_photo.py <pano.webp> <sortie.webp> <u_regard> [fov_h=78] [pitch=-4] [w=1800] [h=1200]"""
import sys, math
import numpy as np
from PIL import Image

def extract(src, u0, fov=78, pitch=-4, W=1800, H=1200):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    ph, pw = im.shape[:2]
    f = (W / 2) / math.tan(math.radians(fov) / 2)
    xs, ys = np.meshgrid(np.arange(W) - W / 2 + .5, np.arange(H) - H / 2 + .5)
    d = np.stack([xs, -ys, np.full_like(xs, f)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    p = math.radians(pitch)  # tangage (négatif = vers le bas)
    y2 = d[..., 1] * math.cos(p) + d[..., 2] * math.sin(p)
    z2 = -d[..., 1] * math.sin(p) + d[..., 2] * math.cos(p)
    lon = np.arctan2(d[..., 0], z2)
    lat = np.arcsin(np.clip(y2, -1, 1))
    u = (u0 + lon / (2 * math.pi)) % 1.0
    v = 0.5 - lat / math.pi
    x = u * pw - .5; y = np.clip(v * ph - .5, 0, ph - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    x0 %= pw; x1 = (x0 + 1) % pw; y1 = np.clip(y0 + 1, 0, ph - 1)
    out = (im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x1] * fx * (1 - fy) + im[y1, x0] * (1 - fx) * fy + im[y1, x1] * fx * fy)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

if __name__ == '__main__':
    a = sys.argv
    img = extract(a[1], float(a[3]), *(float(x) for x in a[5:7]) if len(a) > 5 else ()) if False else extract(a[1], float(a[3]), float(a[4]) if len(a) > 4 else 78, float(a[5]) if len(a) > 5 else -4)
    img.save(a[2], quality=86, method=6)
