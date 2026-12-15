"""Complète s2.tif avec la tuile Sentinel-2 voisine (même passage si possible) là où l'image est vide."""
import sys, json, requests, numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds
OUT = sys.argv[1]
meta = json.load(open(f'{OUT}/meta.json'))
BBOX = tuple(meta['bbox'])
env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES'); env.__enter__()
with rasterio.open(f'{OUT}/s2.tif') as s:
    img = s.read(); prof = s.profile; tr = s.transform
date = meta['s2_date'][:10]
cands = []
for period in [f'{date}T00:00:00Z/{date}T23:59:59Z', '2026-06-01T00:00:00Z/2026-09-30T23:59:59Z']:
    r = requests.post('https://earth-search.aws.element84.com/v1/search', json={
        'collections': ['sentinel-2-l2a'], 'intersects': {'type': 'Point', 'coordinates': [-0.92, 35.7]},
        'datetime': period, 'limit': 50, 'query': {'eo:cloud_cover': {'lt': 5}}}, timeout=60).json()
    cands = sorted([f for f in r['features'] if f['id'] != meta['s2_id']], key=lambda f: f['properties']['eo:cloud_cover'])
    if cands: break
f = cands[0]
print('complément', f['id'], f['properties']['datetime'], f['properties']['eo:cloud_cover'])
H, W = img.shape[1:]
add = np.zeros_like(img)
with rasterio.open('/vsicurl/' + f['assets']['visual']['href']) as src:
    b = transform_bounds('EPSG:4326', src.crs, *BBOX)
    win = from_bounds(*b, src.transform).round_offsets().round_lengths()
    data = src.read(window=win, boundless=True, fill_value=0)
    reproject(data, add, src_transform=src.window_transform(win), src_crs=src.crs, dst_transform=tr, dst_crs='EPSG:4326', resampling=Resampling.cubic)
empty = img.sum(0) == 0
both = (~empty) & (add.sum(0) > 0)
# égalisation des couleurs sur la zone commune (gain par canal)
if both.sum() > 1000:
    for c in range(3):
        g = np.median(img[c][both].astype(float)) / max(1, np.median(add[c][both].astype(float)))
        add[c] = np.clip(add[c] * g, 0, 255).astype(np.uint8)
for c in range(3):
    img[c][empty] = add[c][empty]
with rasterio.open(f'{OUT}/s2.tif', 'w', **prof) as d: d.write(img)
cover = float((img.sum(0) > 0).mean())
meta.update(s2_fill_id=f['id'], s2_cover=cover); json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1)
print('couverture', round(cover, 4))
