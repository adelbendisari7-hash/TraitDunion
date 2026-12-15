"""Étage courant (3e) détaillé : coque (murs, sols, plinthes, chambranles, façade, radiateurs) et
logement 1 (séjour, salle à manger, coin repas, cuisine) meublé en Japandi, lumière du matin.
Usage : run_in_blender.py build_l1.py -- --save out.blend"""
import bpy, bmesh, json, math, os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jlib import *          # noqa
import furniture as F
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--save"); A = ap.parse_args(argv)
SITE = "C:/Users/Adel/Desktop/immobillier/site/src/three/"
MODEL = json.load(open(SITE + "maquette-v2.json", encoding="utf-8"))
ROOMS = json.load(open(SITE + "rooms-v2.json", encoding="utf-8"))["L"]
Y0, HE, CEIL = 13.32, 3.42, 3.22

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
m = F.mats()
CUR["coll"] = coll("Coque")

def B(px0, py0, px1, py1, h0, h1):
    return (px0 - HALF, py0, h0, px1 - HALF, py1, h1)

# ------------------------------------------------------------------ murs, portes, poteaux
walls, lintels, leaves, entry, misc = [], [], [], [], []
for b in MODEL["boxes"]:
    if b[0] != "in": continue
    _, x0, y0, x1, y1, h0, h1, key = b
    c = key.split("|")[0]
    if c in ("#dcd9d2", "#9a9893"): continue                       # escalier (hors logement)
    if c == "#c9a57a": leaves.append((x0, y0, x1, y1, h1)); continue
    if c == "#6b4a32": entry.append((x0, y0, x1, y1, h1)); continue
    if c in ("#a9adb2", "#3a3c40"): misc.append(B(x0, y0, x1, y1, h0, h1)); continue
    h1 = CEIL if h1 >= 3.15 else h1
    (lintels if h0 >= 2.0 else walls).append((x0, y0, x1, y1, h0, h1))
boxes("Murs", [B(*w) for w in walls] + [B(*l) for l in lintels], m.plaster, 0.004, 2, grain="z")
if misc: boxes("Ascenseur", misc, m.steel, .002)

# plinthes : bande de 8 cm autour de chaque mur, peinte satinée
satin = mat_plain("blanc_satine", "#f1eee8", .35)
skirt = []
for (x0, y0, x1, y1, h0, h1) in walls:
    if h0 > .05: continue
    skirt.append(B(x0 - .012, y0 - .012, x1 + .012, y1 + .012, 0, .08))
boxes("Plinthes", skirt, satin, .002, 2)

# chambranles autour des baies de porte (linteaux) et portes
cas = []
for (x0, y0, x1, y1, h0, h1) in lintels:
    alongx = (x1 - x0) > (y1 - y0)
    if alongx:
        for yy in (y0 - .015, y1):
            cas += [B(x0 - .06, yy, x0, yy + .015, 0, h0 + .06), B(x1, yy, x1 + .06, yy + .015, 0, h0 + .06), B(x0 - .06, yy, x1 + .06, yy + .015, h0, h0 + .06)]
    else:
        for xx in (x0 - .015, x1):
            cas += [B(xx, y0 - .06, xx + .015, y0, 0, h0 + .06), B(xx, y1, xx + .015, y1 + .06, 0, h0 + .06), B(xx, y0 - .06, xx + .015, y1 + .06, h0, h0 + .06)]
boxes("Chambranles", cas, satin, .002, 2)
door_oak = m.oak
for i, (x0, y0, x1, y1, h) in enumerate(leaves):
    box(f"Porte{i}", x0 - HALF, y0, 0, x1 - HALF, y1, 2.08, door_oak, .003, 2, grain="z")
for i, (x0, y0, x1, y1, h) in enumerate(entry):
    box(f"PortePalier{i}", x0 - HALF, y0, 0, x1 - HALF, y1, 2.08, m.oak_dark, .003, 2, grain="z")

# ------------------------------------------------------------------ façade du 3e (a:3)
FM = {"#7f9bab": m.glass, "#b9d0da": m.glass, "#23262A": m.black, "#1E1F21": m.black,
      "#d9d5cc": mat_plain("pierre_appui", "#ddd8cf", .6)}   # le reste (enduits, panneaux extérieurs) : enduit intérieur
groups = {}
for b in MODEL["boxes"]:
    if b[0] != "a:3": continue
    _, x0, y0, x1, y1, h0, h1, key = b
    mt = FM.get(key.split("|")[0], m.plaster)
    e = .002 if mt is m.glass else 0
    groups.setdefault(mt.name, (mt, []))[1].append(B(x0, y0 + e, x1, y1 - e, h0 - Y0, h1 - Y0))
for nm, (mt, lst) in groups.items():
    boxes("Facade_" + nm, lst, mt, 0 if mt is m.glass else .003, 2)

# tablettes de fenêtre et radiateurs sous les allèges
wins = ROOMS["windows"]
rad_white = mat_plain("radiateur", "#eeece8", .35, coat=.3)
for i, w in enumerate(wins):
    a, b_ = w["from_"], w["to"]; at = -w["at"]; front = w["front"]
    inward = 1 if front else -1
    face = at + inward * (.0 if front else .0)
    if w["sill"] > .5:
        y_in = face + inward * .32
        box(f"Tablette{i}", a - .05, min(face, y_in), w["sill"] - .03, b_ + .05, max(face, y_in) + (0 if front else 0), w["sill"], m.oak, .003, grain="x")
        ry0 = face + inward * .3; ry1 = ry0 + inward * .1
        ribs = []
        n = int((b_ - a - .3) / .05)
        for k in range(n):
            x = a + .15 + k * (b_ - a - .3) / n
            ribs.append((x, min(ry0, ry1), .15, x + .035, max(ry0, ry1), .75))
        boxes(f"Radiateur{i}", ribs, rad_white, .004, 2)

# ------------------------------------------------------------------ sols par pièce, plafond, spots
floor_mat = {"chambre": m.oak_floor, "salon": m.oak_floor, "sejour": m.oak_floor, "circ": m.oak_floor, "rangement": m.oak_floor,
             "cuisine": m.terrazzo, "sdb": m.terrazzo, "wc": m.terrazzo, "exterieur": m.terrazzo}
fl = {}
for r in ROOMS["rooms"]:
    for (x0, z0, x1, z1) in r["rects"]:
        fl.setdefault(r["type"], []).append((x0, -z1, -.02, x1, -z0, 0.0))
for t, lst in fl.items():
    # un seul revêtement continu par type de pièce (pas de bandes visibles)
    bm = bmesh.new()
    for (x0, y0, _, x1, y1, _) in lst:
        vs = [bm.verts.new((x, y, 0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.001)
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges)
    obj_from_bm("Sol_" + t, bm, floor_mat.get(t, m.oak_floor), "y", 0, smooth=False)
DEPTH = 13.84   # étages 1 à 5 : profondeur du plan du BET
box("Dalle", -HALF, 0, -.3, HALF, DEPTH, -.02, m.ceiling, 0)
box("Plafond", -HALF, 0, CEIL, HALF, DEPTH, CEIL + .2, m.ceiling, 0)
spot_ring = mat_plain("spot", "#f6f4f0", .3)
for (px, py) in ((12.0, 11.9), (13.3, 11.9), (6.5, 7.0), (6.0, 9.4), (8.5, 9.4), (6.0, 12.0), (8.5, 12.0)):
    cyl(f"Spot{px}", px - HALF, py, CEIL - .004, CEIL, .045, spot_ring, 32, .001)
    cyl(f"SpotLed{px}", px - HALF, py, CEIL - .005, CEIL - .004, .03, m.led, 32, 0)
    sl = bpy.data.lights.new(f"SpotL{px}", "SPOT"); sl.energy = 22; sl.spot_size = math.radians(90); sl.spot_blend = .6; sl.color = (1, .86, .7); sl.shadow_soft_size = .03
    so_ = link(bpy.data.objects.new(f"SpotL{px}", sl)); so_.location = (px - HALF, py, CEIL - .02)

# ------------------------------------------------------------------ extérieur vu des fenêtres arrière
CUR["coll"] = coll("Exterieur")
# toiture de la mezzanine (13,84 → 17,13, à +6,12) : gravillon et acrotère, sous les fenêtres arrière
ZT = 6.12 - 13.32
box("ToitMezz", -HALF + .2, DEPTH, ZT, HALF - .2, 18.70, ZT + .04, mat_tex("gravillon", "smooth_concrete_floor", 1.5, tint="#bdb5a8", mix=.7), 0)
box("AcrotereMezz", -HALF, 18.70, ZT, HALF, 18.90, ZT + .6, mat_plain("enduit_acrotere", "#e9e5dd", .85), 0)
box("Cour", -20, 17.2, -13.32 + 3.6 - .2, 20, 22.4, -13.32 + 3.6, mat_tex("dallage", "terrazzo_tiles", 2.0, tint="#b9b2a6", mix=.8), 0)
box("Sol_ext", -80, -40, -13.5, 80, 120, -13.32, mat_plain("sol_ext", "#8f8a80", .9), 0)
facade_m = mat_tex("facade_voisine", "clay_plaster", 3.0, tint="#e6dccb", mix=1.0, contrast=.2)
for k, (x0, x1, h) in enumerate(((-22, -8, 12.4), (-8, 6, 15.6), (6, 20, 9.2), (20, 34, 12.4))):
    box(f"Voisin{k}", x0, 24, -13.32, x1, 38, -13.32 + h, facade_m, 0)
    win = []
    for fl_ in range(int(h / 3.2)):
        for xx in range(int(x0) + 1, int(x1) - 1, 3):
            win.append((xx, 23.96, -13.32 + fl_ * 3.2 + 1.0, xx + 1.3, 24.0, -13.32 + fl_ * 3.2 + 2.4))
    boxes(f"VoisinFen{k}", win, mat_plain("vitre_voisin", "#3d4348", .15, metal=.2), 0)

# ------------------------------------------------------------------ mobilier du logement 1 (F3 traversant, plan du BET)
CUR["coll"] = coll("Mobilier_L1")
X = lambda px: px - HALF
PI = math.pi
# séjour (5,05–9,45 × 8,75–13,59) : canapé contre le mur ouest devant un mur de lattes (mobilier du plan),
# meuble TV sur le mur est, table basse, tapis, lampadaire, lanterne, plante, voilages de la porte-fenêtre F340
F.slat_wall("MurLattes", 10.25, 12.95, 0, CEIL - .005, X(5.05))
F.sofa("Canape", 2.2, .96, (X(5.05) + .53, 11.1, 0), PI / 2)
F.media_console("MeubleTV", 1.6, .4, .48, (X(9.45) - .22, 11.1, 0), -PI / 2)
F.tv("TV", (X(9.45) - .035, 11.1, 1.0), -PI / 2, 1.1, .64)
F.coffee_table("TableBasse", .42, .37, (X(7.2), 11.1, 0))
F.rug("Tapis", X(5.75), 9.75, X(8.6), 12.45)
F.floor_lamp("Lampadaire", (X(5.45), 12.85, 0))
F.paper_lantern("LanterneSejour", (X(7.2), 11.1, 2.45), .28, 14)
F.books("LivresTable", X(7.05), 11.0, .37, 3, m.book_cols[:4], .3)
gltf("ceramic_vase_02", (X(7.35), 11.2, .37), 0, 1.0)
gltf("pachira_aquatica_01", (X(9.1), 13.15, 0), .5, 1.0)
gltf("ceramic_vase_03", (X(9.2), 10.6, .48), 0, .9)
gltf("wooden_bowl_01", (X(9.2), 11.7, .48), 0, 1.0)
F.curtain("VoilagesSejour", X(5.6), X(9.0), 13.57, .01, 2.5, "both", -1)
# coin repas / galerie (9,6–11,3 × 12,14–13,59) : passage vers la cuisine, porte-fenêtre F130
F.curtain("VoilagesRepas", X(9.8), X(11.1), 13.57, .01, 2.5, "both", -1, .55)
gltf("potted_plant_02", (X(9.95), 12.45, 0), 0, 1.0)
# cuisine en poche (11,3–14,6 × 10,14–13,59) : linéaire contre le mur y = 10,14 (plan du DWG), table au milieu
F.kitchen_run("CuisineA", X(11.7), X(14.0), 10.14, +1, uppers=True, sink_at=X(12.3), hob_at=X(13.0), tall=(X(13.4), X(14.0), "frigo"))
F.dining_table("TableRepas", 1.6, .9, .75, (X(12.6), 12.45, 0), 0.0)
for k, xx in enumerate((12.2, 13.0)):
    F.chair(f"ChaiseS{k}", (X(xx), 11.88, 0), PI)
    F.chair(f"ChaiseN{k}", (X(xx), 13.02, 0), 0.0)
F.paper_lantern("LanterneTable1", (X(12.2), 12.45, 2.2), .2, 8)
F.paper_lantern("LanterneTable2", (X(13.0), 12.45, 2.2), .2, 8)
gltf("ceramic_vase_04", (X(12.6), 12.5, .75), 0, 1.0)
gltf("tea_set_01", (X(12.95), 12.4, .75), .4, 1.0)
F.curtain("VoilagesCuisine", X(11.7), X(14.0), 13.57, 1.06, 2.4, "both", -1, .5)
box("Planche", X(11.95) - .2, 10.18, .9, X(11.95) + .2, 10.2, 1.25, m.oak, .004, grain="z")

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rooms_L.py"), encoding="utf-8").read())

# ------------------------------------------------------------------ extérieur côté rue : chaussée et immeubles d'en face
CUR["coll"] = coll("Exterieur")
for k, (x0, x1, h) in enumerate(((-40, -22, 16.6), (-22, -6, 19.8), (-6, 10, 16.6), (10, 26, 23.0), (26, 44, 13.4))):
    box(f"VisAVis{k}", x0, -45, -13.32, x1, -28, -13.32 + h, facade_m, 0)
    win = []
    for fl_ in range(int(h / 3.2)):
        for xx in range(int(x0) + 1, int(x1) - 1, 3):
            win.append((xx, -28.0, -13.32 + fl_ * 3.2 + 1.0, xx + 1.3, -27.96, -13.32 + fl_ * 3.2 + 2.4))
    boxes(f"VisAVisFen{k}", win, mat_plain("vitre_voisin", "#3d4348", .15, metal=.2), 0)
box("Chaussee", -80, -28, -13.33, 80, -4, -13.31, mat_plain("asphalte", "#55575a", .85), 0)

# ------------------------------------------------------------------ lumière : ciel, soleil du matin (façade arrière à l'est), portails
world = bpy.data.worlds.new("Ciel"); sc.world = world
nt = world.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(ASSETS + "hdri/jour_oran.hdr")
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
bg.inputs["Strength"].default_value = 2.2
sun = bpy.data.lights.new("Soleil", "SUN"); sun.energy = 6.5; sun.angle = math.radians(1.2); sun.color = (1, .95, .88)
so = bpy.data.objects.new("Soleil", sun); sc.collection.objects.link(so)
d = Vector((-.45, -.75, -.62)).normalized(); so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
for i, w in enumerate(wins):
    a, b_ = w["from_"], w["to"]
    lp = bpy.data.lights.new(f"Portail{i}", "AREA"); lp.shape = "RECTANGLE"; lp.size = b_ - a; lp.size_y = w["top"] - max(w["sill"], 0)
    lp.cycles.is_portal = True
    lo = bpy.data.objects.new(f"Portail{i}", lp); sc.collection.objects.link(lo)
    yy = -w["at"] + (-.05 if w["front"] else .05)
    lo.location = ((a + b_) / 2, yy, (w["top"] + max(w["sill"], 0)) / 2); lo.rotation_euler = (math.radians(90 if w["front"] else -90), 0, 0)

# ------------------------------------------------------------------ caméras (perspective à deux points)
def camera(name, frm, to, lens=20, h=1.35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05
    ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
    ob.location = (frm[0] - HALF, frm[1], h)
    dx, dy = to[0] - frm[0], to[1] - frm[1]
    ob.rotation_euler = (math.pi / 2, 0, math.atan2(-dx, dy))
    cd.shift_y = .04
    return ob
camera("CAM_sejour", (9.15, 9.3), (5.6, 12.9), 18)
camera("CAM_cuisine", (14.25, 13.25), (11.6, 10.5), 16)
camera("CAM_repas", (5.9, 13.25), (9.35, 9.4), 18)
camera("CAM_ch1", (3.6, 3.0), (0.8, 1.3), 18)
camera("CAM_ch2", (3.75, 11.0), (0.5, 12.9), 18)
camera("CAM_sdb", (2.95, 6.1), (0.5, 4.6), 16)
camera("CAM_L2_sejour", (8.7, 4.9), (5.6, 1.0), 18)
camera("CAM_L2_cuisine", (8.9, 4.6), (5.4, 7.9), 18)
for r in ROOMS["rooms"]:
    if not r["lg"] or r["type"] in ("rangement",): continue
    p, t = r["view"]["p"], r["view"]["t"]
    c = camera("PANO_" + r["id"], (p[0] + HALF, -p[1]), (t[0] + HALF, -t[1]), 18, 1.6)
    c.data.shift_y = 0
sc.camera = bpy.data.objects["CAM_sejour"]
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
n_obj = len([o for o in bpy.data.objects if o.type == "MESH"])
print("@@JSON@@" + json.dumps({"objets": n_obj, "materiaux": len(bpy.data.materials), "lumieres": len([o for o in bpy.data.objects if o.type == "LIGHT"])}))
