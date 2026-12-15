"""Photo de façade du soir ou de nuit dans la scène du vol (même caméra que la dernière image : cadrage identique).
Usage : run_in_blender.py --blend drone.blend hero_moment.py -- --moment jour|soir|nuit --out FICHIER.png [--samples 160]"""
import bpy, sys, os, json, argparse, math
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--moment", default="soir"); ap.add_argument("--out"); ap.add_argument("--samples", type=int, default=160)
ap.add_argument("--percent", type=int, default=100); ap.add_argument("--cpu", action="store_true")
A = ap.parse_args(argv)
SK = "C:/Users/Adel/.claude/skills/"
sys.path.insert(0, SK + "blender-time-of-day/scripts")
import scene_mood
sc = bpy.context.scene
sc.frame_set(sc.frame_end)
sun = next((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
heading = 163.64
nuit = A.moment == "nuit"
jour = A.moment == "jour"
if jour: mood = scene_mood.run(time="afternoon", heading=heading)   # mi-journée : ciel bleu, lumière blanche (photos du 15/12)
else: mood = scene_mood.run(time="sunset", elevation=2.5, heading=heading)   # pilote Intel : soleil sous l horizon = plantage

if nuit:   # crépuscule avancé : soleil éteint, ciel assombri (le pilote Intel plante avec un soleil sous l'horizon)
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type == "SUN": o.data.energy *= .03
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND": n.inputs["Strength"].default_value *= .35
# brume : le ciel copié dans chaque matériau suit la nouvelle heure
sky = next((n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY"), None)
bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
for m in bpy.data.materials:
    if not m.node_tree or "DR_haze" not in m.node_tree.nodes: continue
    for n in m.node_tree.nodes:
        if n.type == "TEX_SKY" and sky is not None:
            for p in ("sky_type", "sun_elevation", "sun_rotation", "altitude", "air_density", "aerosol_density", "ozone_density"):
                if hasattr(sky, p):
                    try: setattr(n, p, getattr(sky, p))
                    except Exception: pass
            if hasattr(n, "sun_elevation"): n.sun_elevation = max(n.sun_elevation, math.radians(.5))   # pilote Intel : pas de soleil sous l'horizon dans les matériaux
    m.node_tree.nodes["DR_haze"].inputs["Strength"].default_value = bg.inputs["Strength"].default_value if bg else .2

if not jour:   # fenêtres, lampadaires et feux allumés : soir et nuit seulement
    WARM = (1.0, .70, .42, 1.0)
    def principled(m): return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None
    # notre immeuble : environ deux pièces sur cinq allumées (comme les anciennes photos)
    k = 0
    for m in bpy.data.materials:
        if m.name.startswith("M_room_"):
            k += 1
            if k % 5 in (1, 3) or (nuit and k % 5 == 4):
                b = principled(m)
                b.inputs["Emission Color"].default_value = WARM
                b.inputs["Emission Strength"].default_value = 4.5 if nuit else 2.0
                b.inputs["Base Color"].default_value = (.9, .75, .6, 1)
        if m.name.startswith("M_curtain_"):
            b = principled(m)
            if b and "Transmission Weight" in b.inputs: b.inputs["Transmission Weight"].default_value = .35
    # voisins : une fenêtre sur cinq (soir) ou trois (nuit), tirée par instance
    thr = .66 if nuit else .8
    for nm in ("DR_glass", "DR_glass_alpha", "DR_curtain"):
        m = bpy.data.materials.get(nm); b = principled(m)
        if not b: continue
        nt = m.node_tree
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "INSTANCER"; at.attribute_name = "var"
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 7.31
        nt.links.new(at.outputs["Fac"], mu.inputs[0]); nt.links.new(mu.outputs[0], fr.inputs[0])
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = thr
        nt.links.new(fr.outputs[0], gt.inputs[0])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "MULTIPLY"; st.inputs[1].default_value = 5.0 if nuit else 2.2
        nt.links.new(gt.outputs[0], st.inputs[0])
        b.inputs["Emission Color"].default_value = WARM
        nt.links.new(st.outputs[0], b.inputs["Emission Strength"])
    # couronne lointaine : quelques fenêtres allumées
    m = bpy.data.materials.get("DR_farwall")
    if m:
        nt = m.node_tree; b = principled(m)
        mx = next(n for n in nt.nodes if n.type == "MIX" and n.inputs[7].is_linked and n.inputs[7].links[0].from_node.type == "VALTORGB")
        win = mx.inputs[0].links[0].from_socket
        wn = next(n for n in nt.nodes if n.type == "TEX_WHITE_NOISE")
        gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .7 if nuit else .85
        nt.links.new(wn.outputs["Value"], gt.inputs[0])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(gt.outputs[0], mu.inputs[0]); nt.links.new(win, mu.inputs[1])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "MULTIPLY"; st.inputs[1].default_value = 6.0 if nuit else 1.6
        nt.links.new(mu.outputs[0], st.inputs[0])
        b.inputs["Emission Color"].default_value = WARM; nt.links.new(st.outputs[0], b.inputs["Emission Strength"])
    # lampadaires et feux des voitures
    for nm, col, s in (("street_lamp_01_bulb", (1.0, .78, .5, 1), 40.0), ("street_lamp_01_glass", (1.0, .78, .5, 1), 6.0), ("M_lamp_led", (1.0, .85, .65, 1), 25.0),
                       ("DR_carlight", (1.0, .9, .75, 1), 8.0)):
        b = principled(bpy.data.materials.get(nm))
        if b:
            b.inputs["Emission Color"].default_value = col; b.inputs["Emission Strength"].default_value = s * (1.0 if nuit else .5)

# heure bleue plus sombre pour que les fenêtres ressortent ; soir un peu plus contrasté
if not jour: sc.view_settings.exposure -= .9 if nuit else .25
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
print("@@JSON@@" + json.dumps({"out": A.out, "mood": str(mood)[:200]}))
