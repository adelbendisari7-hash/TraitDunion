"""Photo d'accueil avec les voisins réels : applique voisins_reels.py à drone.blend puis rend la dernière image du vol.
Usage : run_in_blender.py --blend drone.blend rendu_voisins.py -- --moment dore|soir|nuit --out F.png [--samples N] [--percent P] [--cpu]
  dore : lumière d'origine de la scène (fin d'après-midi dorée) ; soir et nuit : hero_moment.py."""
import bpy, sys, os, json, argparse
HERE = "C:/Users/Adel/Desktop/immobillier/site/tools/drone/"
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--moment", default="dore"); ap.add_argument("--out"); ap.add_argument("--samples", type=int, default=160)
ap.add_argument("--percent", type=int, default=100); ap.add_argument("--cpu", action="store_true")
ap.add_argument("--cam", default="hero", help="hero (cadrage des photos du site) ou rue (point de vue de la photo IMG_4694)")
A, _ = ap.parse_known_args(argv)
exec(compile(open(HERE + "voisins_reels.py", encoding="utf-8").read(), "voisins_reels.py", "exec"), {"__name__": "voisins"})
if A.cam == "detail":   # contrôle rapproché : balcons du 1er étage de l'Arabesque
    from mathutils import Vector
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("CAM_detail"); cd.lens = 35; cd.sensor_width = 36; cd.clip_end = 5000
    cam = bpy.data.objects.new("CAM_detail", cd); sc.collection.objects.link(cam)
    cam.location = (-12.0, -9.0, 12.5); cam.rotation_euler = (Vector((-16.0, 0.0, 12.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    bpy.app.handlers.frame_change_post.append(lambda scene, *a: setattr(scene, "camera", cam))
if A.cam == "rue":   # contrôle : piéton sur le trottoir d'en face, grand-angle comme l'iPhone (0,5x)
    import math
    from mathutils import Vector
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("CAM_rue"); cd.lens = 15; cd.sensor_width = 36; cd.shift_y = .18; cd.clip_end = 5000
    cam = bpy.data.objects.new("CAM_rue", cd); sc.collection.objects.link(cam)
    cam.location = (-5.0, -19.0, 1.6)
    d = Vector((-5.0, 10.0, 1.6)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    def _keep_cam(scene, *a):   # les marqueurs du vol ne doivent pas reprendre la caméra
        scene.camera = cam
    bpy.app.handlers.frame_change_post.append(_keep_cam)
if A.moment != "dore":
    exec(compile(open(HERE + "hero_moment.py", encoding="utf-8").read(), "hero_moment.py", "exec"), {"__name__": "hero"})
else:
    sc = bpy.context.scene; sc.frame_set(sc.frame_end)
    sc.render.resolution_x, sc.render.resolution_y = 2720, 1536; sc.render.resolution_percentage = A.percent
    cy = sc.cycles; cy.samples = A.samples; cy.adaptive_threshold = .015
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if A.cpu: cy.device = "CPU"
    else:
        try:
            prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
            for dv in prefs.devices: dv.use = dv.type != "CPU"
            cy.device = "GPU"
        except TypeError: pass
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = A.out
    bpy.ops.render.render(write_still=True)
    print("@@JSON@@" + json.dumps({"out": A.out}))
