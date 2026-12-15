"""Prépare le relief et l'image satellite d'Oran dans le repère de la scène Blender (sans Blender, quelques secondes).

Repère de la maquette (build_quartier.py / context_osm.py) : origine au milieu de la façade sur rue,
+X = vers le sud-sud-est le long du boulevard (azimut 171,4°), +Y = vers l'est-nord-est (azimut 81,4°),
-Y = vers le boulevard (la façade regarde à l'ouest). Z = altitude au-dessus du trottoir de la parcelle.

Entrées : blender-assets/oran/dem.tif, s2.tif, landmarks_osm.json, city_buildings_osm.json
Sorties  : blender-assets/oran/terrain_z.npy (float32, m), sat_local.jpg, scene_geo.json
"""
import json, math, os, sys
import numpy as np, rasterio
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates, gaussian_filter

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', '..', 'blender-assets', 'oran')
LAT0, LON0 = 35.710879, -0.611401       # milieu de la façade (config.js)
BEARING = -8.64                          # axe du boulevard (quartier.json)
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
b = math.radians(BEARING)
UX, UY = math.sin(b), math.cos(b)        # le long du boulevard, vers le nord
NX, NY = UY, -UX                         # vers l'est

def geo_to_local(lat, lon):
    e, n = (lon - LON0) * KX, (lat - LAT0) * KY
    return -(e * UX + n * UY), (e * NX + n * NY)

def local_to_geo(X, Y):
    e = -X * UX + Y * NX; n = -X * UY + Y * NY
    return LAT0 + n / KY, LON0 + e / KX

# --- emprise du terrain (m, repère local) : mer au nord (-X), Murdjadjo à l'ouest (-Y)
X0, X1, Y0, Y1 = -30000.0, 26000.0, -30000.0, 28000.0
NXG, NYG = 1401, 1451                     # 40 m entre deux points
SAT_W, SAT_H = 8192, 8486                 # ≈ 6,8 m par pixel (image source : 10 m)

def sampler(path, band_count):
    src = rasterio.open(path); data = src.read(); inv = ~src.transform
    def at(lat, lon, order=1):
        col, row = inv * (lon, lat)
        return np.stack([map_coordinates(data[k].astype(np.float32), [row - .5, col - .5], order=order, mode='nearest') for k in range(band_count)])
    return at

# --- relief
dem_at = sampler(f'{D}/dem.tif', 1)
xs = np.linspace(X0, X1, NXG); ys = np.linspace(Y0, Y1, NYG)
GX, GY = np.meshgrid(xs, ys, indexing='xy')          # lignes = Y, colonnes = X
lat, lon = local_to_geo(GX, GY)
z = dem_at(lat, lon)[0]
site_alt = float(dem_at(np.array([LAT0]), np.array([LON0]))[0][0])
# altitude du trottoir : médiane du relief dans 150 m (le MNS contient les toits)
r = np.hypot(GX, GY)
ground = float(np.percentile(z[r < 250], 15))
z = z - ground
# zone détaillée : sol plat autour de la parcelle (les vrais immeubles y sont modélisés), raccord doux
# seulement le plateau : la falaise du port et la mer gardent leur relief réel
flat = np.clip((r - 1450) / 550, 0, 1); flat = flat * flat * (3 - 2 * flat)
plateau = np.clip(1 - (np.abs(z) - 30) / 18, 0, 1)
wf = (1 - flat) * plateau
z = z * (1 - wf) + (-0.08) * wf
# mer : sous le niveau de l'eau
sea_level = -ground
z = np.where(z <= sea_level + 0.6, sea_level - 12.0, z)
z = gaussian_filter(z, 0.6)
# le flou rehausse légèrement les bords du plateau : on recale à la cote des rues (jamais de sol au-dessus des chaussées)
z = np.where((r < 1450) & (z > -1.5) & (z < 6.0), -0.08, z)
np.save(f'{D}/terrain_z.npy', z.astype(np.float32))

# --- image satellite dans le même repère (Y vers le haut de l'image = +X ? non : image lignes = -Y.. voir UV)
sat_at = sampler(f'{D}/s2.tif', 3)
sx = np.linspace(X0, X1, SAT_W); sy = np.linspace(Y1, Y0, SAT_H)   # ligne 0 = Y max (UV v=1)
SX, SY = np.meshgrid(sx, sy, indexing='xy')
la, lo = local_to_geo(SX, SY)
rgb = sat_at(la, lo, order=3)
rgb = np.clip(np.transpose(rgb, (1, 2, 0)), 0, 255).astype(np.uint8)
im = Image.fromarray(rgb).filter(ImageFilter.UnsharpMask(radius=2.0, percent=60, threshold=2))
im.save(f'{D}/sat_local.jpg', quality=93)

# --- repères (Santa Cruz) et bâtiments OSM proches des repères
lm = json.load(open(f'{D}/landmarks_osm.json', encoding='utf-8'))
def named(sub):
    for e in lm['elements']:
        if sub.lower() in e.get('tags', {}).get('name', '').lower() and 'lat' in e: return e['lat'], e['lon']
pts = {'fort_santa_cruz': named('Fort Santa Cruz'), 'chapelle_santa_cruz': named('Notre Dame de Santa Cruz'),
       'fort_lamoune': named('Fort Lamoune')}
geo = {'lat0': LAT0, 'lon0': LON0, 'bearing': BEARING, 'ground_alt': ground, 'site_dsm_alt': site_alt, 'sea_level_local': sea_level,
       'terrain': {'x0': X0, 'x1': X1, 'y0': Y0, 'y1': Y1, 'nx': NXG, 'ny': NYG}, 'sat': {'w': SAT_W, 'h': SAT_H},
       'landmarks': {}}
for k, v in pts.items():
    if v:
        X, Y = geo_to_local(*v)
        geo['landmarks'][k] = {'lat': v[0], 'lon': v[1], 'x': round(float(X), 1), 'y': round(float(Y), 1),
                               'z': round(float(dem_at(np.array([v[0]]), np.array([v[1]]))[0][0] - ground), 1)}
# empreintes OSM autour de Santa Cruz (fort, chapelle) pour les extruder en pierre
cb = json.load(open(f'{D}/city_buildings_osm.json', encoding='utf-8'))
sc = pts['fort_santa_cruz']; feats = []
for e in cb['elements']:
    g = e.get('geometry') or []
    if not g: continue
    cl = sum(p['lat'] for p in g) / len(g); co = sum(p['lon'] for p in g) / len(g)
    if math.hypot((cl - sc[0]) * KY, (co - sc[1]) * KX) < 330:
        poly = [[round(float(c), 2) for c in geo_to_local(p['lat'], p['lon'])] for p in g]
        feats.append({'p': poly, 'tags': {k: v for k, v in e.get('tags', {}).items() if k in ('name', 'building', 'building:levels', 'height', 'historic', 'amenity')}})
geo['landmark_buildings'] = feats
# --- pinèdes (Murdjadjo, Planteurs) : pixels verts de l'image satellite, pente et altitude du relief
gx = np.linspace(-9000, 2500, 1150); gy = np.linspace(-9500, -2500, 700)
PX, PY = np.meshgrid(gx, gy, indexing='xy'); pla, plo = local_to_geo(PX, PY)
c = sat_at(pla, plo, order=1); R_, G_, B_ = c[0], c[1], c[2]
pz = dem_at(pla, plo)[0] - ground
green = (G_ > R_ * 1.02) & (G_ > B_ * 1.1) & (G_ < 140) & (pz > -60)
dzdy, dzdx = np.gradient(pz, gy[1] - gy[0], gx[1] - gx[0]); slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
ok = green & (slope < 38)
rng = np.random.default_rng(3); jitter = rng.uniform(-4.5, 4.5, (2,) + PX.shape)
pts = np.stack([PX + jitter[0], PY + jitter[1], pz], -1)[ok]
if len(pts) > 18000: pts = pts[rng.choice(len(pts), 18000, replace=False)]
np.save(f'{D}/pines.npy', pts.astype(np.float32))
geo['pines'] = int(len(pts))
json.dump(geo, open(f'{D}/scene_geo.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(json.dumps({k: geo[k] for k in ('ground_alt', 'site_dsm_alt', 'sea_level_local', 'landmarks')}, indent=1), 'batiments repères', len(feats),
      'z min/max', float(z.min()), float(z.max()))
