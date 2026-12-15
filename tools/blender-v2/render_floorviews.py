"""Vue depuis chaque étage : panorama 360° pris devant la façade (côté rue et côté arrière),
à hauteur d'œil, dans la scène du quartier (exterieur_jour.blend : façade A + bâtiments OpenStreetMap).
Écrit <out>/vue_<etage>-<cote>.png et <out>/vues.json.
Args : --out DIR [--w 3072 --samples 64 --only e3-rue ...]"""
import bpy, sys, os, json, math, time, argparse
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--w", type=int, default=3072)
ap.add_argument("--samples", type=int, default=64); ap.add_argument("--only", nargs="*")
ap.add_argument("--sides", nargs="+", default=["rue"])
A = ap.parse_args(argv)
sc = bpy.context.scene; cy = sc.cycles
for c in bpy.data.collections:
    if c.name.startswith("VAR_"): c.hide_render = c.name != "VAR_a"; c.hide_viewport = c.name != "VAR_a"
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
# niveaux (altitude du plancher) et profondeur de l'étage (façade arrière)
ETAGES = [("e1", "1er", 6.12, 17.13), ("e2", "2e", 9.72, 17.13), ("e3", "3e", 13.32, 17.13), ("e4", "4e", 16.74, 17.13),
          ("e5", "5e", 20.16, 17.13), ("e6", "6e", 23.58, 13.65), ("e7", "7e", 27.0, 13.65)]
EYE = 1.55

def face_y(z, side, depth):
    """Ordonnée de la façade (cadres compris) à la hauteur z, au milieu de la largeur."""
    ys = []
    for x in (-4.5, 0.0, 4.5):
        if side == "rue":
            h = sc.ray_cast(dg, Vector((x, -25, z)), Vector((0, 1, 0)), distance=40)
            if h[0]: ys.append(h[1].y)
        else:
            h = sc.ray_cast(dg, Vector((x, depth + 25, z)), Vector((0, -1, 0)), distance=40)
            if h[0] and h[1].y > depth - 2: ys.append(h[1].y)
    if not ys: return 0.0 if side == "rue" else depth
    return min(ys) if side == "rue" else max(ys)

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
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = A.w, A.w // 2, 100
cd = bpy.data.cameras.new("VUE"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"; cd.clip_start = .1; cd.clip_end = 5000
cam = bpy.data.objects.new("VUE", cd); sc.collection.objects.link(cam); sc.camera = cam
os.makedirs(A.out, exist_ok=True)
vues, done = [], []
for lv, nom, z0, depth in ETAGES:
    for side in A.sides:
        vid = f"{lv}-{side}"
        z = z0 + EYE
        fy = face_y(z, side, depth)
        y = fy - 0.7 if side == "rue" else fy + 0.7
        cam.location = (0.0, y, z)
        cam.rotation_euler = (math.pi / 2, 0, math.pi if side == "rue" else 0.0)
        vues.append({"id": vid, "etage": nom, "level": lv, "cote": side, "img": f"vue_{vid}.webp", "regard": 0.5, "z": round(z, 2), "y": round(y, 2)})
        if A.only and vid not in A.only: continue
        sc.render.filepath = os.path.join(A.out, f"vue_{vid}.png")
        t = time.time(); bpy.ops.render.render(write_still=True)
        done.append({"id": vid, "s": round(time.time() - t, 1)}); print("VUE", done[-1], flush=True)
json.dump({"vues": vues}, open(os.path.join(A.out, "vues.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("@@JSON@@" + json.dumps(done))
