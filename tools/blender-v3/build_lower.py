"""Sous-sol (parking) et rez-de-chaussée (commerces, hall) d'après les plans du permis modificatif, plus la façade du RDC
et le trottoir, pour les vues photoréalistes. Géométrie : boîtes « inss », « inrdc », « a:0 », « a:1 », « com:0/1 » de
src/three/maquette-v2.json (exportées de l'étude). Repère : X = x − 7,40, Y = y (étages ; file 5 à y = 1,30), Z = altitude.
Usage : run_in_blender.py build_lower.py -- --save niveaux_bas.blend"""
import bpy, json, math, os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jlib import *          # noqa
import furniture as F
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--save"); A = ap.parse_args(argv)
SITE = "C:/Users/Adel/Desktop/immobillier/site/src/three/"
MODEL = json.load(open(SITE + "maquette-v2.json", encoding="utf-8"))
ZSS, OY = -3.06, 1.30

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
m = F.mats()
X = lambda px: px - HALF

# ------------------------------------------------------------------ matières
beton = mat_tex("beton_brut", "smooth_concrete_floor", 2.0, tint="#b9b6b0", mix=.8, contrast=.5, rough=(.7, .9), nstr=.4)
epoxy = mat_tex("resine_parking", "smooth_concrete_floor", 3.0, tint="#7d8186", mix=.55, contrast=.35, rough=(.25, .45), nstr=.2, coat=.35)
rampe = mat_tex("beton_balaye", "smooth_concrete_floor", 1.2, tint="#a19d96", mix=.85, contrast=.6, rough=(.8, .95), nstr=1.2)
peinture_sol = mat_plain("peinture_routiere", "#ecebe6", .55)
jaune = mat_plain("peinture_jaune", "#e2b100", .5)
noir_bande = mat_plain("peinture_noire", "#1c1c1c", .6)
galva = mat_plain("acier_galvanise", "#b7bbbe", .35, metal=1.0)
blanc_mur = mat_tex("peinture_blanche", "white_plaster_rough_01", 2.5, tint="#efede8", mix=1.0, contrast=.12, rough=(.8, .95), nstr=.2)
gris_mur = mat_tex("peinture_grise", "white_plaster_rough_01", 2.5, tint="#c9c8c4", mix=1.0, contrast=.12, rough=(.8, .95), nstr=.2)
sol_commerce = mat_tex("gres_commerce", "granite_tile", 1.2, tint="#ebe6dc", mix=.55, contrast=.35, rough=(.15, .3), nstr=.3, coat=.4)
sol_hall = m.terrazzo
travertin = mat_tex("travertin", "marble_tiles", 1.2, tint="#d6c4a5", mix=.9, contrast=.4, rough=(.45, .65), nstr=.5)
enduit_fac = mat_tex("enduit_facade", "white_plaster_rough_01", 3.0, tint="#ece8e1", mix=1.0, contrast=.15, rough=(.8, .95), nstr=.25)
anthracite = mat_plain("alu_anthracite", "#2c3035", .4, metal=.6)
bois_sous_face = mat_tex("lames_bois", "white_oak_veneer", 1.0, tint="#a97b4f", mix=.7, contrast=.5, rough=(.4, .6), nstr=.5)
alu_porte = mat_plain("porte_sectionnelle", "#8f9398", .35, metal=.8)
inox = m.steel
verre = m.glass
COL = {  # couleur de la maquette -> matière
    "#55585d": beton, "#f3f1ec": blanc_mur, "#d9d6cf": blanc_mur, "#c9b2ab": gris_mur, "#dcd9d2": sol_hall, "#e6e4df": blanc_mur,
    "#3a3c40": anthracite, "#a9adb2": inox, "#c9a57a": m.oak, "#6b4a32": m.oak_dark, "#d4cfc5": sol_hall, "#d8d2c6": sol_commerce,
    "#8d8f93": epoxy, "#f2f0ea": peinture_sol, "#a7a49e": rampe, "#7fa3b5": beton, "#b8bcc0": galva, "#7f9bab": verre, "#b9d0da": verre,
    "#b9bcc0": alu_porte, "#cfccc6": beton, "#c9bfae": beton,
    # façade A
    "#D6C4A5": travertin, "#1E1F21": anthracite, "#A97B4F": bois_sous_face, "#ECE8E1": enduit_fac, "#DCD7CE": enduit_fac, "#2C3035": anthracite,
    "#F7F5F0": enduit_fac, "#23262A": anthracite, "#d9d5cc": travertin,
}
SKIP_SS = {"#3d4a57", "#2a2f35"}           # voitures de la maquette web : non reprises (parking livré vide)

groups = {}
def add(name, mat, b):
    groups.setdefault((name, mat.name), (mat, []))[1].append(b)
for b in MODEL["boxes"]:
    tag, x0, y0, x1, y1, h0, h1, key = b
    c = key.split("|")[0]
    if tag == "inss":
        if c in SKIP_SS or c in ("#b9bcc0", "#a7a49e"): continue   # voitures ; rampe refaite en pente continue plus bas
        if c == "#7fa3b5": h1 = 3.06 - 1.1   # bâche à eau : coffre béton fermé sous la rampe
        add("SS", COL.get(c, beton), (X(x0), y0, ZSS + h0, X(x1), y1, ZSS + h1))
    elif tag == "inrdc":
        if c == "#b9bcc0": continue                             # porte de la rampe : ouverte pour les vues
        add("RDC", COL.get(c, blanc_mur), (X(x0), y0, h0, X(x1), y1, h1))
    elif tag == "inmez":   # mezzanine : plancher à +3,60
        if h1 <= .01 and h0 >= -.21: h0, h1 = -.002, .004   # revêtement de sol : sur la dalle, pas dedans
        add("MEZ", COL.get(c, blanc_mur), (X(x0), y0, 3.6 + h0, X(x1), y1, 3.6 + h1))
    elif tag in ("a:0", "a:1", "com:0", "com:1"):   # dalle de la mezzanine percée dans l'étude (trémies du permis)
        add("Fac", COL.get(c, enduit_fac), (X(x0), y0, h0, X(x1), y1, h1))
CUR["coll"] = coll("Niveaux")
for (nm, mn), (mat, lst) in groups.items():
    boxes(f"{nm}_{mn}", lst, mat, 0 if mat is verre else .003, 2)

# ------------------------------------------------------------------ dalles : plafond du parking (sous le RDC), sauf l'ouverture de la rampe
CUR["coll"] = coll("Dalles")
Y = lambda py: py + OY
box("Plafond_SS_a", X(.3), Y(.3), -.32, X(11.35), Y(20.78), .0, beton, 0)
# au-dessus de la rampe : dessous de l'escalier des logements (palier +2,16), du WC et du commerce arrière (+1,08), puis +0,54
box("Plafond_SS_b1", X(11.35), Y(5.4), 1.76, X(14.5), Y(8.9), 1.96, beton, 0)
box("Plafond_SS_b2", X(11.35), Y(8.9), .68, X(14.5), Y(16.1), .88, beton, 0)
box("Plafond_SS_b3", X(11.35), Y(16.1), -.32, X(14.5), Y(20.78), .0, beton, 0)
box("Retombee_SS", X(11.35), Y(8.75), .0, X(14.5), Y(8.9), 1.76, beton, 0)
box("Radier", X(0), Y(0), ZSS - .3, X(14.8), Y(21.08), ZSS - .02, beton, 0)

# ------------------------------------------------------------------ rampe : pente continue de la rue (±0,00, file 5) au parking (−3,06, y = 16,00)
import bmesh
bm = bmesh.new()
ya, yb, xa, xb = Y(.3), Y(16.0), X(11.35), X(14.5)
v = [bm.verts.new(p) for p in ((xa, ya, 0), (xb, ya, 0), (xb, yb, ZSS), (xa, yb, ZSS), (xa, ya, -.3), (xb, ya, -.3), (xb, yb, ZSS - .3), (xa, yb, ZSS - .3))]
for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)): bm.faces.new([v[i] for i in f])
CUR["coll"] = coll("Rampe")
obj_from_bm("Rampe", bm, rampe, "y", 0, smooth=False)
for k, y in enumerate((7.0, 10.0, 13.0)):
    zc = 1.76 if y < 8.9 else .68
    box(f"RegletteRampe{k}", X(12.9) - .06, Y(y) - .75, zc - .08, X(12.9) + .06, Y(y) + .75, zc - .02, mat_plain("reglette_led_r", "#ffffff", .3, emit="#f2f4ff", emit_s=18), .005)
    lt = bpy.data.lights.new(f"LRampe{k}", "AREA"); lt.shape = "RECTANGLE"; lt.size = .12; lt.size_y = 1.5; lt.energy = 160; lt.color = (.95, .97, 1.0)
    lo = link(bpy.data.objects.new(f"LRampe{k}", lt)); lo.location = (X(12.9), Y(y), zc - .1)

# ------------------------------------------------------------------ parking : poteaux balisés, éclairage, numéros, signalétique
CUR["coll"] = coll("Parking")
for (x0, y0, x1, y1) in ([0, 0, .4, .7], [4.65, 4.85, 5.05, 5.55], [9.2, 4.85, 9.6, 5.55], [4.65, 10.55, 5.05, 11.25], [4.65, 15.4, 5.05, 16.1], [9.2, 15.4, 11.3, 16.1]):
    for k in range(6):
        mt = jaune if k % 2 == 0 else noir_bande
        box(f"Balise{x0}_{y0}_{k}", X(x0) - .006, Y(y0) - .006, ZSS + k * .2, X(x1) + .006, Y(y1) + .006, ZSS + (k + 1) * .2, mt, .001)
led = mat_plain("reglette_led", "#ffffff", .3, emit="#f2f4ff", emit_s=18)
for x in (2.6, 7.2, 12.9):
    for y in (3.0, 7.5, 12.5, 17.5):
        if x > 11 and y < 6: continue
        box(f"Reglette{x}_{y}", X(x) - .06, Y(y) - .75, -.40, X(x) + .06, Y(y) + .75, -.34, led, .005)
        lt = bpy.data.lights.new(f"LReglette{x}_{y}", "AREA"); lt.shape = "RECTANGLE"; lt.size = .12; lt.size_y = 1.5; lt.energy = 90; lt.color = (.95, .97, 1.0)
        lo = link(bpy.data.objects.new(f"LReglette{x}_{y}", lt)); lo.location = (X(x), Y(y), -.42)
# numéros des places (peints au sol)
for n, (cx, cy) in enumerate(((2.5, 6.76), (2.5, 8.85), (2.5, 12.2), (2.5, 14.3), (6.5, 2.4)), 1):
    cu = bpy.data.curves.new(f"Num{n}", "FONT"); cu.body = str(n); cu.size = .55; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .001
    ob = link(bpy.data.objects.new(f"Num{n}", cu)); ob.location = (X(cx + 1.6 if n < 5 else cx), Y(cy) if n < 5 else Y(cy + 1.4), ZSS + .004)
    ob.rotation_euler = (0, 0, math.pi / 2 if n < 5 else 0); ob.data.materials.append(peinture_sol)
# sortie de secours (pictogramme lumineux vert) au-dessus de la porte du noyau
sortie = mat_plain("bloc_secours", "#2fa35a", .4, emit="#3fd070", emit_s=6)
box("BlocSecours", X(9.85), Y(6.33), ZSS + 2.3, X(10.5), Y(6.38), ZSS + 2.5, sortie, .003)
# extincteur rouge
rouge = mat_plain("extincteur", "#b5241c", .3, coat=.5)
cyl("Extincteur", X(9.45) + .12, Y(12.5), ZSS + .55, ZSS + 1.05, .085, rouge, 32)

# ------------------------------------------------------------------ RDC : commerces livrés (sol fini, éclairage), hall (boîtes aux lettres), WC
CUR["coll"] = coll("RDC_equip")
spot = mat_plain("spot_blanc", "#f6f4f0", .3)
for x in (1.6, 3.6, 5.8, 7.8):
    for y in (2.5, 5.5, 8.5, 12.0, 15.0, 18.5):
        cyl(f"SpotC{x}_{y}", X(x), Y(y), 3.36, 3.40, .06, spot, 32, .001)
        sl = bpy.data.lights.new(f"SpotC{x}_{y}", "SPOT"); sl.energy = 110; sl.spot_size = math.radians(90); sl.spot_blend = .5; sl.color = (1, .93, .84); sl.shadow_soft_size = .04
        so = link(bpy.data.objects.new(f"SpotC{x}_{y}", sl)); so.location = (X(x), Y(y), 3.35)
# hall : boîtes aux lettres (12 logements) contre le mur x = 9,60, plafonnier linéaire, main courante
for k in range(12):
    r, c = divmod(k, 3)
    box(f"BAL{k}", X(9.6), Y(1.5 + c * .32) + .01, .54 + 1.0 + r * .24, X(9.6) + .28, Y(1.5 + (c + 1) * .32) - .01, .54 + 1.0 + (r + 1) * .24 - .015, anthracite, .003)
box("LedHall", X(10.4) - .04, Y(1.2), 3.34, X(10.4) + .04, Y(4.6), 3.38, led, .004)
lh = bpy.data.lights.new("LHall", "AREA"); lh.shape = "RECTANGLE"; lh.size = .1; lh.size_y = 3.4; lh.energy = 220; lh.color = (1, .9, .78)
lo = link(bpy.data.objects.new("LHall", lh)); lo.location = (X(10.4), Y(2.9), 3.3)
box("MainCourante", X(11.2) - .06, Y(2.75), .54 + .9, X(11.2) - .02, Y(4.85), .54 + .95, inox, .01)

# ------------------------------------------------------------------ rue : trottoir, chaussée, immeubles d'en face
CUR["coll"] = coll("Rue")
dalle_trottoir = mat_tex("dalles_trottoir", "granite_tile", 1.0, tint="#b5aea3", mix=.8, contrast=.5, rough=(.6, .8), nstr=.6)
box("Trottoir", -40, -3.3, -.02, 40, 1.3, .14, dalle_trottoir, 0)
box("Bordure", -40, -3.45, -.02, 40, -3.3, .15, mat_plain("granit_bordure", "#9d9a95", .6), .01)
box("Chaussee", -40, -16, -.05, 40, -3.45, .0, mat_plain("asphalte", "#4f5154", .85), 0)
box("VoisinG", -25, 0, 0, X(0), 24, 16.6, mat_tex("facade_voisine", "clay_plaster", 3.0, tint="#e6dccb", mix=1.0, contrast=.2), 0)
box("VoisinD", X(14.8), 0, 0, 25, 24, 13.4, mat_tex("facade_voisine2", "clay_plaster", 3.0, tint="#d9cbb6", mix=1.0, contrast=.2), 0)
for k, (x0, x1, h) in enumerate(((-40, -22, 16.6), (-22, -6, 19.8), (-6, 10, 16.6), (10, 26, 23.0), (26, 44, 13.4))):
    box(f"VisAVis{k}", x0, -45, 0, x1, -28, h, mat_tex("facade_voisine", "clay_plaster", 3.0, tint="#e6dccb", mix=1.0, contrast=.2), 0)

# ------------------------------------------------------------------ lumière : ciel d'Oran, soleil d'après-midi (façade ouest)
world = bpy.data.worlds.new("Ciel"); sc.world = world
nt = world.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(ASSETS + "hdri/jour_oran.hdr")
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
bg.inputs["Strength"].default_value = 1.6
sun = bpy.data.lights.new("Soleil", "SUN"); sun.energy = 4.5; sun.angle = math.radians(1.2); sun.color = (1, .93, .84)
so = link(bpy.data.objects.new("Soleil", sun)); so.rotation_euler = Vector((.35, .8, -.5)).normalized().to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------------ caméras (perspective à deux points)
def camera(name, frm, to, lens=18, z=1.5, tz=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05
    ob = link(bpy.data.objects.new(name, cd)); ob.location = (X(frm[0]), Y(frm[1]), z)
    dx, dy = to[0] - frm[0], to[1] - frm[1]
    ob.rotation_euler = (math.pi / 2, 0, math.atan2(-dx, dy)); cd.shift_y = .04
    return ob
camera("CAM_parking", (8.3, 16.6), (2.2, 6.5), 16, ZSS + 1.45)
camera("CAM_rampe", (12.9, 20.2), (12.9, 4.0), 18, ZSS + 1.45)
camera("CAM_hall", (10.4, -1.3), (10.4, 7.0), 20, 1.55)
camera("CAM_commerce", (8.2, 9.9), (2.0, .8), 16, .54 + 1.5)
camera("CAM_commerce_arr", (7.4, 11.4), (1.2, 15.2), 16, .54 + 1.5)
camera("CAM_mez", (8.3, 14.6), (2.4, .6), 16, 3.6 + 1.5)
camera("CAM_mez_cour", (7.6, 6.0), (3.8, 17.6), 18, 3.6 + 1.5)
for x in (1.6, 3.6, 5.8, 7.8):
    for y in (2.0, 5.5, 9.0, 12.5, 15.8):
        sl = bpy.data.lights.new(f"SpotM{x}_{y}", "SPOT"); sl.energy = 160; sl.spot_size = math.radians(90); sl.spot_blend = .5; sl.color = (1, .93, .84); sl.shadow_soft_size = .04
        so = link(bpy.data.objects.new(f"SpotM{x}_{y}", sl)); so.location = (X(x), Y(y), 3.6 + 2.3)
        cyl(f"SpotMC{x}_{y}", X(x), Y(y), 3.6 + 2.30, 3.6 + 2.32, .06, spot, 32, .001)
c = camera("CAM_rue", (1.0, -9.5), (8.6, 1.3), 22, 1.6); c.data.shift_y = .16
sc.camera = bpy.data.objects["CAM_commerce"]
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"objets": len([o for o in bpy.data.objects if o.type == "MESH"]), "lumieres": len([o for o in bpy.data.objects if o.type == "LIGHT"])}))
