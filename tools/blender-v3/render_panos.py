"""Panoramas 360° (équirectangulaires) des pièces d'un étage, à 1,60 m de hauteur.
Chaque point de vue est vérifié par lancer de rayons (pas dans un meuble, à 35 cm au moins de tout
obstacle) et déplacé au besoin vers le point libre le plus proche. Les positions retenues sont écrites
dans <out>/positions_<kind>.json (reprises par pano_links.py pour placer les flèches).
Args : --kind L|F4 --pano <pano.json> --out DIR --w 3072 --samples 96 --ev 1.9 [--only id1 id2] [--place-only]"""
import bpy, sys, os, json, math, time, argparse
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--kind"); ap.add_argument("--pano"); ap.add_argument("--out")
ap.add_argument("--w", type=int, default=3072); ap.add_argument("--samples", type=int, default=96); ap.add_argument("--ev", type=float, default=1.9)
ap.add_argument("--only", nargs="*"); ap.add_argument("--place-only", action="store_true")
ap.add_argument("--fill", type=float, default=0.0, help="plafonnier allumé au-dessus du point de vue (W) pour les pièces sans fenêtre")
ap.add_argument("--ambiance", default="japandi")
ap.add_argument("--at", nargs="*", default=[], help="position imposée : id=x,y,cible_x,cible_y (coordonnées du plan)")
A = ap.parse_args(argv)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiances
AMB = ambiances.apply(A.ambiance)
SUF = "" if A.ambiance == "japandi" else "_" + A.ambiance
HALF, EYE = 7.4, 1.6
sc = bpy.context.scene; cy = sc.cycles
data = json.load(open(A.pano, encoding="utf-8"))
apts = ["L1", "L2"] if A.kind == "L" else ["F4"]
rooms = [p for a in apts for p in data["logements"][a]["pieces"]]
rooms_json = json.load(open("C:/Users/Adel/Desktop/immobillier/site/src/three/rooms-v2.json", encoding="utf-8"))[A.kind]["rooms"]
byid = {r["id"]: r for r in rooms_json}
dg = bpy.context.evaluated_depsgraph_get()


def ok_at(x, y, clear=.35):
    """Libre : pas de meuble sous l'œil (sol à moins de 5 cm) et aucun obstacle à moins de 35 cm à hauteur d'œil et de genou."""
    o = Vector((x, y, EYE))
    hit, loc, n, i, ob, mm = sc.ray_cast(dg, o, Vector((0, 0, -1)))
    if not hit or loc.z > .05: return False
    for z in (EYE, .5):
        for k in range(12):
            a = 2 * math.pi * k / 12
            h = sc.ray_cast(dg, Vector((x, y, z)), Vector((math.cos(a), math.sin(a), 0)), distance=clear)
            if h[0]: return False
    up = sc.ray_cast(dg, o, Vector((0, 0, 1)), distance=.3)
    return not up[0]


positions = {}
for p in rooms:
    r = byid[p["id"]]
    px, py = r["cx"] + HALF, -r["cz"]          # centre de la pièce (point de l'étiquette)
    tx, ty = r["view"]["t"][0] + HALF, -r["view"]["t"][1]
    best = None
    for clear in (.35, .25, .18):          # petites pièces : marge réduite
        for rad in [0] + [k * .1 for k in range(1, 18)]:
            for k in range(1 if rad == 0 else 16):
                a = 2 * math.pi * k / 16
                x, y = px + math.cos(a) * rad, py + math.sin(a) * rad
                # rester dans la pièce
                inside = any(a0 + .05 <= x - HALF <= c0 - .05 and b0 + .05 <= -y <= d0 - .05 for a0, b0, c0, d0 in r["rects"])
                if inside and ok_at(x - HALF, y, clear): best = (x, y); break
            if best: break
        if best: break
    best = best or (px, py)
    yaw = math.atan2(-(tx - best[0]), ty - best[1])
    positions[p["id"]] = {"p": [round(best[0], 3), round(best[1], 3)], "yaw": round(yaw, 4), "moved": round(math.hypot(best[0] - px, best[1] - py), 2)}
_pf = os.path.join(A.out, f"positions_{A.kind}.json")
if os.path.exists(_pf):  # garder les points de vue imposés lors de passages précédents
    for k, v in json.load(open(_pf)).items():
        if v.get("moved") == -1 and k in positions: positions[k] = v
for spec in A.at:  # point de vue choisi à la main (ex. WC : depuis la porte, tourné vers la cuvette)
    pid, v = spec.split("="); x, y, tx, ty = map(float, v.split(","))
    positions[pid] = {"p": [x, y], "yaw": round(math.atan2(-(tx - x), ty - y), 4), "moved": -1}
os.makedirs(A.out, exist_ok=True)
json.dump(positions, open(os.path.join(A.out, f"positions_{A.kind}.json"), "w"), indent=1)
if A.place_only:
    print("@@JSON@@" + json.dumps({k: v["moved"] for k, v in positions.items()})); sys.exit(0)

# rendu
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type != "CPU"
    cy.device = "GPU"
except TypeError:
    pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 12; cy.diffuse_bounces = 6; cy.glossy_bounces = 6; cy.transmission_bounces = 10
cy.sample_clamp_indirect = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Base Contrast"
except TypeError: pass
sc.view_settings.exposure = A.ev
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = A.w, A.w // 2, 100
cd = bpy.data.cameras.new("PANO"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"; cd.clip_start = .05
cam = bpy.data.objects.new("PANO", cd); sc.collection.objects.link(cam); sc.camera = cam
done = []
lamp = None
if A.fill:
    ld = bpy.data.lights.new("Plafonnier", "AREA"); ld.shape = "DISK"; ld.size = .45; ld.energy = A.fill; ld.color = (1, .86, .7)
    lamp = bpy.data.objects.new("Plafonnier", ld); sc.collection.objects.link(lamp); lamp.visible_camera = False
for pid, pos in positions.items():
    if A.only and pid not in A.only: continue
    cam.location = (pos["p"][0] - HALF, pos["p"][1], EYE)
    cam.rotation_euler = (math.pi / 2, 0, pos["yaw"])
    if lamp: lamp.location = (pos["p"][0] - HALF, pos["p"][1], 3.17)
    fp = os.path.join(A.out, f"{A.kind.lower()}_{pid}{SUF}.png"); sc.render.filepath = fp
    t = time.time(); bpy.ops.render.render(write_still=True)
    done.append({"id": pid, "s": round(time.time() - t, 1)})
    print("PANO", pid, done[-1]["s"], flush=True)
print("@@JSON@@" + json.dumps(done))
