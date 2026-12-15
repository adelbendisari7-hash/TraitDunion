"""Photos d'intérieur en perspective (cadrage architectural : caméra de niveau, décentrement vertical),
prises depuis les points de vue validés des panoramas. L'angle est donné en coordonnée u du panorama.
Args : --kind L|F4 --pos positions_<kind>.json --out DIR --shots id:u[:fill] ... [--w 1800 --samples 96 --ev 2.1 --lens 19]"""
import bpy, sys, os, json, math, time, argparse
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("--kind"); ap.add_argument("--pos"); ap.add_argument("--out"); ap.add_argument("--shots", nargs="+")
ap.add_argument("--w", type=int, default=1800); ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--ev", type=float, default=2.1); ap.add_argument("--lens", type=float, default=19)
ap.add_argument("--ambiance", default="japandi")
A = ap.parse_args(argv)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambiances
AMB = ambiances.apply(A.ambiance)
SUF = "" if A.ambiance == "japandi" else "_" + A.ambiance
HALF, EYE = 7.4, 1.5
sc = bpy.context.scene; cy = sc.cycles
pos = json.load(open(A.pos, encoding="utf-8"))
dg = bpy.context.evaluated_depsgraph_get()
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type != "CPU"
    cy.device = "GPU"
except TypeError:
    pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 12; cy.diffuse_bounces = 6; cy.glossy_bounces = 6; cy.transmission_bounces = 10
cy.sample_clamp_indirect = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Base Contrast"
except TypeError: pass
sc.view_settings.exposure = A.ev
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = A.w, A.w * 2 // 3, 100
cd = bpy.data.cameras.new("PHOTO"); cd.lens = A.lens; cd.sensor_width = 36; cd.clip_start = .05; cd.shift_y = -.06
cam = bpy.data.objects.new("PHOTO", cd); sc.collection.objects.link(cam); sc.camera = cam
ld = bpy.data.lights.new("Plafonnier", "AREA"); ld.shape = "DISK"; ld.size = .45; ld.color = (1, .86, .7)
lamp = bpy.data.objects.new("Plafonnier", ld); sc.collection.objects.link(lamp); lamp.visible_camera = False
done = []
for s in A.shots:
    parts = s.split(":"); pid, u = parts[0], float(parts[1]); fill = float(parts[2]) if len(parts) > 2 else 0
    p = pos[pid]; x, y = p["p"][0] - HALF, p["p"][1]
    yaw = p["yaw"] - 2 * math.pi * (u - .5)
    fwd = Vector((-math.sin(yaw), math.cos(yaw), 0))
    # recul : jusqu'à 70 cm en arrière si l'espace est libre (cadrage plus large)
    back = 0.0
    for z in (EYE, .6):
        h = sc.ray_cast(dg, Vector((x, y, z)), -fwd, distance=1.2)
        d = (h[1] - Vector((x, y, z))).length if h[0] else 1.2
        back = min(back if back else 9, d)
    back = max(0.0, min(.7, back - .3))
    cam.location = (x - fwd.x * back, y - fwd.y * back, EYE)
    cam.rotation_euler = (math.pi / 2, 0, yaw)
    ld.energy = fill; lamp.hide_render = fill <= 0; lamp.location = (x, y, 3.17)
    fp = os.path.join(A.out, f"{A.kind.lower()}_{pid}{SUF}.png"); sc.render.filepath = fp
    t = time.time(); bpy.ops.render.render(write_still=True)
    done.append({"id": pid, "back": round(back, 2), "s": round(time.time() - t, 1)})
    print("PHOTO", done[-1], flush=True)
print("@@JSON@@" + json.dumps(done))
