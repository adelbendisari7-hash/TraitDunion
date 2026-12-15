"""Photos d'accueil du site (façade A) : caméra en hauteur depuis le boulevard, rendu Cycles,
et contours cliquables des étages projetés dans l'image.
Args: --moment jour|soir|nuit --out DIR --samples N --percent P --polys FICHIER.json"""
import bpy, sys, os, json, math, time, argparse, random
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("--moment", default="jour"); ap.add_argument("--out"); ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--percent", type=int, default=100); ap.add_argument("--polys", default="")
A = ap.parse_args(argv)
sc = bpy.context.scene; cy = sc.cycles
W, H = 2720, 1536

# variante A seule
for c in bpy.data.collections:
    if c.name.startswith("VAR_"): c.hide_render = c.name != "VAR_a"

# caméra : en hauteur, de l'autre côté du boulevard, à gauche (comme les anciennes photos)
cd = bpy.data.cameras.new("CAM_hero"); cd.lens = 24; cd.sensor_width = 36; cd.clip_end = 3000
cam = bpy.data.objects.new("CAM_hero", cd); sc.collection.objects.link(cam)
cam.location = (-30.0, -46.0, 15.5)
look = Vector((0.6, 7.0, 13.0))
d = look - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cd.shift_y = 0.05
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = A.percent

# nuit / soir : fenêtres allumées (environ deux pièces sur cinq), vitrines et lampadaires
if A.moment in ("soir", "nuit"):
    k = 0
    warm = (1.0, 0.72, 0.45, 1.0)
    for m in bpy.data.materials:
        if m.name.startswith("M_room_"):
            k += 1
            if k % 5 in (1, 3):
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                b.inputs["Emission Color"].default_value = warm
                b.inputs["Emission Strength"].default_value = 3.5 if A.moment == "nuit" else 1.2
                b.inputs["Base Color"].default_value = (0.9, 0.75, 0.6, 1)
        if m.name.startswith("M_curtain_"):
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b and "Transmission Weight" in b.inputs: b.inputs["Transmission Weight"].default_value = 0.35

# nuit : fenêtres des voisins allumées au hasard (brique : une case sur six environ)
if A.moment == "nuit":
    for m in bpy.data.materials:
        if not (m.name.startswith("M_osm_") and m.name[6:].isdigit()): continue
        nt = m.node_tree; br = next(n for n in nt.nodes if n.type == "TEX_BRICK"); bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        # seconde grille identique, joints noirs : seules les fenêtres émettent
        b2 = nt.nodes.new("ShaderNodeTexBrick"); b2.offset = br.offset; b2.squash = br.squash
        for k in ("Scale", "Mortar Size", "Brick Width", "Row Height"): b2.inputs[k].default_value = br.inputs[k].default_value
        b2.inputs["Mortar Smooth"].default_value = 0.0
        nt.links.new(br.inputs["Vector"].links[0].from_socket, b2.inputs["Vector"])
        b2.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1); b2.inputs["Color2"].default_value = (1.0, 0.62, 0.32, 1)
        b2.inputs["Mortar"].default_value = (0, 0, 0, 1); b2.inputs["Bias"].default_value = -0.72
        nt.links.new(b2.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 1.6
    for o in bpy.data.objects:
        if o.type == "LIGHT" and "Moon" in o.name: o.data.energy *= 0.45
    w = sc.world
    if w and w.node_tree:
        for n in w.node_tree.nodes:
            if n.type == "BACKGROUND": n.inputs["Strength"].default_value *= 0.6

# rendu
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for dv in prefs.devices: dv.use = dv.type != "CPU"
    cy.device = "GPU"
except TypeError:
    pass
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 8
try: sc.view_settings.look = "AgX - Base Contrast"
except TypeError: pass
sc.view_settings.exposure += {"jour": .25, "soir": .35, "nuit": .6}.get(A.moment, .25)
sc.render.image_settings.file_format = "PNG"
os.makedirs(A.out, exist_ok=True)
fp = os.path.join(A.out, f"hero-{A.moment}.png"); sc.render.filepath = fp
t = time.time(); bpy.ops.render.render(write_still=True); dt = round(time.time() - t, 1)

# contours des étages (face sur rue), en pixels de l'image pleine résolution
res = {}
if A.polys:
    def px(x, y, z):
        v = world_to_camera_view(sc, cam, Vector((x, y, z)))
        return [round(v.x * W, 1), round((1 - v.y) * H, 1)]
    LYS = [0, 6.12, 9.72, 13.32, 16.74, 20.16, 23.58, 27.00, 30.80]
    XL, XR, XS = -7.4, 7.4, 4.85 - 7.4   # XS : limite logement 1 (chambre sur rue) / logement 2
    for li in range(1, 8):
        y = 0.1 if li >= 6 else 0.0
        z0, z1 = LYS[li], LYS[li + 1]
        if li >= 6:
            res[f"A{li}"] = [px(XL, y, z0), px(XR, y, z0), px(XR, y, z1), px(XL, y, z1)]
        else:
            res[f"{li}-1"] = [px(XL, y, z0), px(XS, y, z0), px(XS, y, z1), px(XL, y, z1)]
            res[f"{li}-2"] = [px(XS, y, z0), px(XR, y, z0), px(XR, y, z1), px(XS, y, z1)]
    # commerces sur rue (RDC + mezzanine), vitrines en retrait de 1,30 m sous l'encorbellement
    for lid, (a, b) in {"C1": (-7.4, -2.73), "C2": (-2.73, 1.97)}.items():
        res[lid] = [px(a, 1.3, 0), px(b, 1.3, 0), px(b, 1.3, 6.12), px(a, 1.3, 6.12)]
    with open(A.polys, "w") as f: json.dump(res, f)
print("@@JSON@@" + json.dumps({"file": fp, "s": dt, "polys": len(res)}))
