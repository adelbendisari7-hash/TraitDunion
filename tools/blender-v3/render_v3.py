"""Rendus Cycles des intérieurs (carte Intel oneAPI, débruitage OIDN).
Args : --cams CAM_a CAM_b --out DIR --w 1600 --h 1067 --samples 256 --ev 0.0 [--pano]"""
import bpy, sys, os, json, time, argparse, math
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--cams", nargs="+"); ap.add_argument("--out")
ap.add_argument("--w", type=int, default=1600); ap.add_argument("--h", type=int, default=1067)
ap.add_argument("--samples", type=int, default=256); ap.add_argument("--ev", type=float, default=0.0)
ap.add_argument("--pano", action="store_true")
A = ap.parse_args(argv)
sc = bpy.context.scene; cy = sc.cycles
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
dev = "CPU"
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type != "CPU"
    if any(d.type != "CPU" for d in prefs.devices): cy.device = "GPU"; dev = "ONEAPI"
except TypeError:
    pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 12; cy.diffuse_bounces = 6; cy.glossy_bounces = 6; cy.transmission_bounces = 10; cy.transparent_max_bounces = 12
cy.sample_clamp_indirect = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.light_sampling_threshold = .005
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Base Contrast"
except TypeError: pass
sc.view_settings.exposure = A.ev
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_percentage = 100
os.makedirs(A.out, exist_ok=True)
out = []
for cam in A.cams:
    ob = bpy.data.objects[cam]; sc.camera = ob
    if A.pano:
        ob.data.type = "PANO"; ob.data.panorama_type = "EQUIRECTANGULAR"
        ob.rotation_euler = (math.pi / 2, 0, ob.rotation_euler[2])
        sc.render.resolution_x, sc.render.resolution_y = A.w, A.w // 2
    else:
        sc.render.resolution_x, sc.render.resolution_y = A.w, A.h
    fp = os.path.join(A.out, cam[4:] + ".png"); sc.render.filepath = fp
    t = time.time(); bpy.ops.render.render(write_still=True)
    out.append({"file": fp, "s": round(time.time() - t, 1)})
print("@@JSON@@" + json.dumps({"device": dev, "renders": out}))
