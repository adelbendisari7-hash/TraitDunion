"""Render variants x cameras with Cycles on the Intel GPU (oneAPI). Args: --variants a b c --cams CAM_34 --out DIR --samples N --percent P"""
import bpy, sys, os, json, time, argparse
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--variants", nargs="+"); ap.add_argument("--cams", nargs="+"); ap.add_argument("--out")
ap.add_argument("--samples", type=int, default=160); ap.add_argument("--percent", type=int, default=100)
A = ap.parse_args(argv)
sc = bpy.context.scene; cy = sc.cycles
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
dev = "CPU"
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    gpus = [d for d in prefs.devices if d.type != "CPU"]
    for d in prefs.devices: d.use = d.type != "CPU"
    if gpus: cy.device = "GPU"; dev = "ONEAPI:" + gpus[0].name
except TypeError:
    pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.render.film_transparent = False
try:
    sc.view_settings.look = "AgX - Base Contrast"
except TypeError:
    pass
cy.light_sampling_threshold = .01
sc.view_settings.exposure = sc.view_settings.exposure + .25
SIZES = {"CAM_34": (2400, 1600), "CAM_front": (1400, 1820), "CAM_back": (2000, 1600), "CAM_rdc": (2000, 1333)}
sc.render.resolution_percentage = A.percent
sc.render.image_settings.file_format = "PNG"
os.makedirs(A.out, exist_ok=True)
out = []
for v in A.variants:
    for c in bpy.data.collections:
        if c.name.startswith("VAR_"): c.hide_render = c.name != "VAR_" + v
    for cam in A.cams:
        sc.camera = bpy.data.objects[cam]
        sc.render.resolution_x, sc.render.resolution_y = SIZES[cam]
        fp = os.path.join(A.out, f"{v}-{cam[4:]}.png"); sc.render.filepath = fp
        t = time.time(); bpy.ops.render.render(write_still=True)
        out.append({"file": fp, "s": round(time.time() - t, 1), "bytes": os.path.getsize(fp)})
print("@@JSON@@" + json.dumps({"device": dev, "renders": out}))
