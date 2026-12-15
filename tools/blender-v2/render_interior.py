import bpy, sys, os, json, time, argparse
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--cams", nargs="+"); ap.add_argument("--out"); ap.add_argument("--samples", type=int, default=384)
ap.add_argument("--percent", type=int, default=100); ap.add_argument("--ev", type=float, default=1.8)
A = ap.parse_args(argv)
sc = bpy.context.scene; cy = sc.cycles; sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences; dev = "CPU"
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type != "CPU"
    if any(d.type != "CPU" for d in prefs.devices): cy.device = "GPU"; dev = "ONEAPI"
except TypeError: pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 10; cy.diffuse_bounces = 6
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = 1.0
try: sc.view_settings.look = "AgX - Base Contrast"
except TypeError: pass
sc.view_settings.exposure = A.ev
sc.render.resolution_x, sc.render.resolution_y = 1800, 1200; sc.render.resolution_percentage = A.percent
os.makedirs(A.out, exist_ok=True); out = []
for cam in A.cams:
    sc.camera = bpy.data.objects[cam]; fp = os.path.join(A.out, "int-" + cam[4:].lower() + ".png"); sc.render.filepath = fp
    t = time.time(); bpy.ops.render.render(write_still=True); out.append({"file": fp, "s": round(time.time() - t, 1)})
print("@@JSON@@" + json.dumps({"device": dev, "renders": out}))
