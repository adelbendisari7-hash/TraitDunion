"""Télécharge les données réelles d'Oran pour le vol de drone (léger : lecture par fenêtres, réseau seulement).
- Relief : Copernicus DEM GLO-30 (AWS open data)
- Satellite : Sentinel-2 L2A « visual » (couleurs vraies, 10 m), image d'été la moins nuageuse (Earth Search STAC)
Sorties dans blender-assets/oran/ : dem.tif, s2.tif, meta.json
"""
import json, sys, requests, numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.crs import CRS

OUT = sys.argv[1]
BBOX = (-1.0, 35.45, -0.25, 35.98)  # lon_min, lat_min, lon_max, lat_max : baie d'Oran, Murdjadjo, mer
env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', AWS_NO_SIGN_REQUEST='YES')
env.__enter__()

# --- Relief
dem_url = '/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N35_00_W001_00_DEM/Copernicus_DSM_COG_10_N35_00_W001_00_DEM.tif'
with rasterio.open(dem_url) as src:
    win = from_bounds(*BBOX, src.transform)
    dem = src.read(1, window=win)
    prof = src.profile | {'height': dem.shape[0], 'width': dem.shape[1], 'transform': src.window_transform(win), 'driver': 'GTiff', 'compress': 'deflate'}
    prof.pop('blockxsize', None); prof.pop('blockysize', None); prof['tiled'] = False
with rasterio.open(f'{OUT}/dem.tif', 'w', **prof) as dst:
    dst.write(dem, 1)
print('DEM', dem.shape, 'alt min/max', float(dem.min()), float(dem.max()))

# --- Sentinel-2 : recherche
best = None
for period in ['2026-06-01T00:00:00Z/2026-09-30T23:59:59Z', '2025-06-01T00:00:00Z/2025-09-30T23:59:59Z']:
    r = requests.post('https://earth-search.aws.element84.com/v1/search', json={
        'collections': ['sentinel-2-l2a'], 'intersects': {'type': 'Point', 'coordinates': [-0.63, 35.71]},
        'datetime': period, 'limit': 100, 'query': {'eo:cloud_cover': {'lt': 5}}}, timeout=60)
    r.raise_for_status()
    feats = r.json().get('features', [])
    print(period[:4], len(feats), 'images candidates')
    feats.sort(key=lambda f: (f['properties'].get('eo:cloud_cover', 99), -f['properties'].get('s2:data_coverage', 0) if 's2:data_coverage' in f['properties'] else 0))
    for f in feats:
        if 'visual' in f['assets']:
            best = f; break
    if best: break
p = best['properties']
print('retenue', best['id'], p.get('datetime'), 'nuages', p.get('eo:cloud_cover'), 'tuile', p.get('mgrs:utm_zone'), p.get('mgrs:latitude_band'), p.get('mgrs:grid_square'))

# --- Sentinel-2 : fenêtre reprojetée en lon/lat sur la même emprise que le relief (pas ~10 m)
url = '/vsicurl/' + best['assets']['visual']['href']
W, H = 7000, 5900  # ≈ 10,7 m par pixel en x, 10 m en y
dst_tr = rasterio.transform.from_bounds(*BBOX, W, H)
img = np.zeros((3, H, W), np.uint8)
with rasterio.open(url) as src:
    b = transform_bounds('EPSG:4326', src.crs, *BBOX)
    win = from_bounds(*b, src.transform).round_offsets().round_lengths()
    data = src.read(window=win, boundless=True, fill_value=0)
    reproject(data, img, src_transform=src.window_transform(win), src_crs=src.crs, dst_transform=dst_tr, dst_crs='EPSG:4326', resampling=Resampling.cubic)
with rasterio.open(f'{OUT}/s2.tif', 'w', driver='GTiff', height=H, width=W, count=3, dtype='uint8', crs='EPSG:4326', transform=dst_tr, compress='deflate') as dst:
    dst.write(img)
cover = float((img.sum(0) > 0).mean())
print('S2', img.shape, 'couverture', round(cover, 3))
json.dump({'bbox': BBOX, 's2_id': best['id'], 's2_date': p.get('datetime'), 's2_cloud': p.get('eo:cloud_cover'), 's2_cover': cover,
           'dem_shape': list(dem.shape)}, open(f'{OUT}/meta.json', 'w'), indent=1)
