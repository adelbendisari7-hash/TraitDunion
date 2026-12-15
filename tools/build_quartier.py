"""Construit le quartier réel (OpenStreetMap) dans le repère de la maquette.

Repère maquette : façade sur rue en z = 0, face au boulevard (z positif), boulevard le long de x.
La parcelle est placée au n° 11 bd Wahrani Boumediene, immédiatement au sud-sud-est
du restaurant Arabesque (n° 9), côté est du boulevard.

Usage : python -I tools/build_quartier.py [osm.json]
  (sans fichier, interroge l'API Overpass ; données © contributeurs OpenStreetMap, licence ODbL)
Sortie : public/assets/context/quartier.json
"""
import json, math, os, sys, urllib.parse, urllib.request

LAT0, LON0 = 35.7108, -0.6112
QUERY = ('[out:json][timeout:90];(way["building"](around:450,{a},{o});way["highway"](around:550,{a},{o});'
         'nwr["name"]["amenity"](around:400,{a},{o});nwr["name"]["tourism"](around:400,{a},{o}););out geom tags;').format(a=LAT0, o=LON0)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'context', 'quartier.json')

def load():
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1], encoding='utf-8'))
    data = urllib.parse.urlencode({'data': QUERY}).encode()
    req = urllib.request.Request('https://overpass-api.de/api/interpreter', data=data, headers={'User-Agent': 'residence-site-builder/1.0'})
    return json.load(urllib.request.urlopen(req, timeout=180))

d = load()
els = d['elements']
kx = 111320 * math.cos(math.radians(LAT0)); ky = 110540
EN = lambda la, lo: ((lo - LON0) * kx, (la - LAT0) * ky)  # est, nord (m)

# --- boulevard Wahrani Boumediene : axe et orientation ---
bd = [e for e in els if e.get('tags', {}).get('highway') and 'Wahrani' in e['tags'].get('name', '')]
bd_pts = [EN(g['lat'], g['lon']) for e in bd for g in e['geometry']]
bd_pts.sort(key=lambda p: p[1])
(ax, ay), (bx, by) = bd_pts[0], bd_pts[-1]
L = math.hypot(bx - ax, by - ay)
ux, uy = (bx - ax) / L, (by - ay) / L            # direction du boulevard (vers le nord)
nx, ny = uy, -ux                                 # normale vers l'est (côté de la parcelle)
bearing = math.degrees(math.atan2(ux, uy))

# --- restaurant Arabesque (OSM) et parcelle ---
ara = next(e for e in els if 'Arabesque' in e.get('tags', {}).get('name', '') or 'ارابيسك' in e.get('tags', {}).get('name', ''))
px, py = EN(ara.get('lat', ara.get('center', {}).get('lat')), ara.get('lon', ara.get('center', {}).get('lon')))
s = (px - ax) * ux + (py - ay) * uy             # abscisse d'Arabesque le long du boulevard
HALF_STREET = 12.5                               # axe du boulevard → façade (27 m de façade à façade)
s_site = s - 15.0                                # parcelle voisine au sud-sud-est
fx = ax + ux * s_site + nx * HALF_STREET
fy = ay + uy * s_site + ny * HALF_STREET

# --- repère maquette : x le long du boulevard (sens sud→nord = -x), z vers le boulevard ---
# la façade regarde vers -n (ouest) ; z+ = -n ; x+ = z+ tourné : x = cross(up, z) → x+ = -u
def M(e, n):
    dx, dy = e - fx, n - fy
    return round(-(dx * ux + dy * uy), 2), round(-(dx * nx + dy * ny), 2)

def poly_area(p):
    return abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2

# zone déjà occupée par le voisinage proche modélisé (mitoyens, rue)
def in_near(cx, cz):
    return -36 < cx < 35 and -40 < cz < 28

buildings, roads, pois = [], [], []
for e in els:
    t = e.get('tags', {})
    if 'building' in t and e.get('geometry'):
        pts = [M(*EN(g['lat'], g['lon'])) for g in e['geometry']]
        if pts[0] == pts[-1]: pts = pts[:-1]
        cx = sum(p[0] for p in pts) / len(pts); cz = sum(p[1] for p in pts) / len(pts)
        if in_near(cx, cz) or len(pts) < 3: continue
        a = poly_area(pts)
        if 'building:levels' in t:
            try: lv = int(float(t['building:levels']))
            except ValueError: lv = 3
        else:
            lv = max(2, min(6, round(2 + a / 140 + ((e['id'] % 7) - 3) * 0.35)))
        buildings.append({'p': pts, 'h': round(lv * 3.1 + 0.6, 1)})
    elif 'highway' in t and e.get('geometry'):
        hw = t['highway']
        if hw in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'construction', 'proposed'): continue
        w = {'primary': 14, 'secondary': 12, 'tertiary': 10, 'residential': 7, 'unclassified': 8, 'living_street': 6, 'service': 4.5}.get(hw, 6)
        name = t.get('name:fr') or t.get('name') or ''
        if 'Wahrani' in name: w = 17
        pts = [M(*EN(g['lat'], g['lon'])) for g in e['geometry']]
        roads.append({'p': pts, 'w': w, 'n': name.split(',')[0]})
    elif 'name' in t and ('amenity' in t or 'tourism' in t):
        la = e.get('lat') or e.get('center', {}).get('lat'); lo = e.get('lon') or e.get('center', {}).get('lon')
        if la is None: continue
        x, z = M(*EN(la, lo))
        kind = t.get('amenity') or t.get('tourism')
        nm = t['name']
        # nom latin seulement (les noms OSM mêlent souvent français et arabe)
        latin = ' '.join(w for w in nm.split() if all(ord(c) < 0x0600 for c in w)).strip() or nm
        pois.append({'n': latin, 'k': kind, 'x': x, 'z': z, 'd': round(math.hypot(x, z + 8))})

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({'source': '© contributeurs OpenStreetMap (ODbL)', 'bearing': round(bearing, 2),
           'buildings': buildings, 'roads': roads, 'pois': sorted(pois, key=lambda p: p['d'])},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'boulevard {bearing:.1f}°, {len(buildings)} bâtiments, {len(roads)} voies, {len(pois)} lieux -> {OUT}')
