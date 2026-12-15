"""Voisins réels de la Résidence Trait d'Union, d'après les photos du site du 15/12/2026 (photos-reelles/).
À lancer sur drone.blend (scène du vol et des photos d'accueil). Remplace les immeubles génériques des deux côtés
de la parcelle par :
  - à gauche : le restaurant ARABESQUE (R+5 : RDC double hauteur en granit noir et vitrines à rosaces dorées,
    bandeau d'enseigne, étage vitré noir, trois étages en pierre crème à balcons galbés en fer forgé, attique),
    puis la structure en béton inachevée (3 dalles, fers en attente, palissade bleue) ;
  - à droite : l'immeuble blanc de style colonial R+2 (balustres, porte en arc, rideaux métalliques)
    et, derrière lui, la tour blanche R+9 (bande de loggias gris foncé, garde-corps vitrés) ;
  - sur le trottoir : le grand palmier devant l'Arabesque, le jeune palmier, le lampadaire LED, deux grands pins.
Repère : façade de la résidence en Y = 0 (boulevard côté -Y), X de -7,4 à +7,4, Z vers le haut, 1 unité = 1 m.

Args : --save FICHIER.blend (optionnel). Les autres arguments sont ignorés (script enchaîné avec hero_moment.py).
"""
import bpy, bmesh, sys, json, math, random, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--save", default=""); ap.add_argument("--moment", default="dore")
A, _ = ap.parse_known_args(argv)
rnd = random.Random(1512)
TX = "C:/Users/Adel/Desktop/immobillier/blender-assets/textures/"
TP = "C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/"
sc = bpy.context.scene
COL = bpy.data.collections.get("VOISINS_REELS") or bpy.data.collections.new("VOISINS_REELS")
if COL.name not in sc.collection.children: sc.collection.children.link(COL)
stats = {}

# ------------------------------------------------------------------ 1. découpe des immeubles génériques
ZONES = [(-39.6, -7.5, -2.2, 24.0), (7.5, 31.0, -2.2, 32.0)]          # x0, x1, y0, y1
SIDEWALK = [(-42.0, 32.0, -4.2, 0.6)]                                  # arbres, palmiers, lampadaires, massifs
def cutter(name, domain, boxes):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd, lk = ng.nodes, ng.links
    gi = nd.new("NodeGroupInput"); go = nd.new("NodeGroupOutput")
    pos = nd.new("GeometryNodeInputPosition"); sep = nd.new("ShaderNodeSeparateXYZ"); lk.new(pos.outputs[0], sep.inputs[0])
    acc = None
    for (x0, x1, y0, y1) in boxes:
        terms = []
        for comp, lo, hi in ((0, x0, x1), (1, y0, y1)):
            a = nd.new("FunctionNodeCompare"); a.data_type = "FLOAT"; a.operation = "GREATER_THAN"
            lk.new(sep.outputs[comp], a.inputs[0]); a.inputs[1].default_value = lo
            b = nd.new("FunctionNodeCompare"); b.data_type = "FLOAT"; b.operation = "LESS_THAN"
            lk.new(sep.outputs[comp], b.inputs[0]); b.inputs[1].default_value = hi
            terms += [a.outputs[0], b.outputs[0]]
        cur = terms[0]
        for t in terms[1:]:
            m = nd.new("FunctionNodeBooleanMath"); m.operation = "AND"; lk.new(cur, m.inputs[0]); lk.new(t, m.inputs[1]); cur = m.outputs[0]
        if acc is None: acc = cur
        else:
            m = nd.new("FunctionNodeBooleanMath"); m.operation = "OR"; lk.new(acc, m.inputs[0]); lk.new(cur, m.inputs[1]); acc = m.outputs[0]
    dg = nd.new("GeometryNodeDeleteGeometry"); dg.domain = domain
    lk.new(gi.outputs[0], dg.inputs["Geometry"]); lk.new(acc, dg.inputs["Selection"]); lk.new(dg.outputs[0], go.inputs[0])
    return ng
def add_cut(obname, domain, boxes):
    ob = bpy.data.objects.get(obname)
    if not ob: return
    for dm in (domain if isinstance(domain, tuple) else (domain,)):   # instances et géométrie déjà réalisée
        md = ob.modifiers.new("voisins_reels_cut_" + dm, "NODES"); md.node_group = cutter(f"VR_cut_{obname}_{dm}", dm, boxes)
    stats.setdefault("cut", []).append(obname)
add_cut("DR_buildings", "FACE", ZONES)
add_cut("COMMON_6f7a82", "FACE", ZONES)                    # vitres des anciens mitoyens (maquette d'étude)
add_cut("DR_facade_items", ("INSTANCE", "FACE", "POINT"), ZONES)
for n in ("DR_trees_pts", "DR_palms_pts", "DR_lamps_pts", "DR_shrubs_pts"): add_cut(n, ("INSTANCE", "FACE"), SIDEWALK)
add_cut("DR_cars_pts", ("INSTANCE", "FACE"), [(-42.0, 32.0, -2.6, 0.6)])        # aucune voiture sur le trottoir
# anciens lampadaires de 6 m (remplacés par le vrai)
for ob in list(bpy.data.objects):
    if ob.name.startswith(("Lamp_pole", "Lamp_head", "Lamp_led")): bpy.data.objects.remove(ob, do_unlink=True)

# ------------------------------------------------------------------ 2. matériaux
def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1.0,)
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def plain(name, col, rough=.5, metal=0.0, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); b = bsdf(m)
    b.inputs["Base Color"].default_value = srgb(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = srgb(emit); b.inputs["Emission Strength"].default_value = es
    return m
def image_mat(name, path, tile=None, rough=.6, alpha=False, metal=0.0, bump=0.0, tint=None, emit=0.0, coat=0.0):
    """tile = (u, v) en mètres pour une répétition sur UV en mètres ; None = image étirée sur les UV 0..1."""
    m = bpy.data.materials.new(name); nt = m.node_tree; b = bsdf(m)
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(path, check_existing=True)
    uv = nt.nodes.new("ShaderNodeTexCoord")
    if tile:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile[0], 1 / tile[1], 1)
        nt.links.new(uv.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0])
    else:
        nt.links.new(uv.outputs["UV"], im.inputs[0])
    col = im.outputs["Color"]
    if tint:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        nt.links.new(col, mx.inputs[6]); mx.inputs[7].default_value = srgb(tint); col = mx.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat
    if alpha:
        nt.links.new(im.outputs["Alpha"], b.inputs["Alpha"])
    if bump:
        bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump
        nt.links.new(im.outputs["Color"], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    if emit:
        nt.links.new(im.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m
def pbr_set(name, folder, tile, tint=None, rough_mul=1.0):
    m = image_mat(name, TP + folder + "/diff.jpg", tile, tint=tint)
    nt = m.node_tree; b = bsdf(m); im = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    r = nt.nodes.new("ShaderNodeTexImage"); r.image = bpy.data.images.load(TP + folder + "/rough.jpg", check_existing=True); r.image.colorspace_settings.name = "Non-Color"
    nt.links.new(im.inputs[0].links[0].from_socket, r.inputs[0]); nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(TP + folder + "/nor.jpg", check_existing=True); n.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(im.inputs[0].links[0].from_socket, n.inputs[0])
    nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m

AR = TX + "arabesque/"
M = {
    "pierre": image_mat("VR_pierre", AR + "pierre.png", (2.4, 2.4), rough=.8, bump=.15),
    "pierre_cadre": image_mat("VR_pierre_cadre", AR + "pierre.png", (2.4, 2.4), rough=.75, bump=.1, tint="#efe3cf"),
    "granit": pbr_set("VR_granit_noir", "granite_tile", (1.2, 1.2), tint="#2a2a2c"),
    "verre_noir": plain("VR_verre_noir", "#0b1014", .04, 0.0, 1.0),
    "alu_noir": plain("VR_alu_noir", "#141516", .35, .6),
    "bandeau": image_mat("VR_bandeau", AR + "bandeau.png", None, rough=.35, emit=0.0),
    "vitrine": image_mat("VR_vitrine", AR + "vitrine.png", None, rough=.08, coat=1.0, emit=.6),
    "porte": image_mat("VR_porte", AR + "porte.png", None, rough=.3, metal=.5),
    "fer": image_mat("VR_ferronnerie", AR + "ferronnerie.png", (1.2, 1.0), rough=.45, alpha=True, metal=.3),
    "enseigne": image_mat("VR_enseigne", AR + "enseigne.png", None, rough=.3, emit=.3),
    "rideau": pbr_set("VR_rideau", "painted_metal_shutter", (1.5, 1.5), tint="#b9bcbf"),
    "rideau_blanc": pbr_set("VR_rideau_blanc", "painted_metal_shutter", (1.5, 1.5), tint="#d9dadb"),
    "pvc": plain("VR_pvc_blanc", "#ecebe7", .35),
    "vitre": plain("VR_vitre", "#1c262c", .03, 0.0, 1.0),
    "interieur": plain("VR_interieur", "#5d544a", .9),
    "beton": pbr_set("VR_beton", "white_plaster_rough_01", (2.5, 2.5), tint="#9fa2a4"),
    "beton_sombre": plain("VR_beton_ombre", "#7d8083", .95),
    "fer_attente": plain("VR_fer_attente", "#4a3a30", .7, .8),
    "tole_bleue": plain("VR_tole_bleue", "#2f5d9a", .45, .3),
    "blanc_colonial": pbr_set("VR_enduit_blanc", "white_plaster_rough_01", (2.0, 2.0), tint="#f4f2ec"),
    "bandes": plain("VR_bandes_grises", "#6d6f72", .6),
    "balustres": image_mat("VR_balustres", AR + "balustres.png", (1.0, 0.9), rough=.6, alpha=True),
    "bois": plain("VR_menuiserie_bois", "#6b4a33", .5),
    "tour_blanc": plain("VR_tour_enduit", "#f3f2ef", .7),
    "tour_gris": plain("VR_tour_gris", "#45484d", .5),
    "verre_gc": plain("VR_garde_corps_verre", "#a9c3c9", .02),
    "clim": plain("VR_climatiseur", "#e6e6e3", .4),
    "pot": plain("VR_pot_noir", "#18181a", .4),
    "gazon": plain("VR_gazon", "#4f7a32", .9),
    "rouille": plain("VR_mat_rouille", "#7c3b2a", .6, .5),
}
g = bsdf(M["verre_gc"]); g.inputs["Transmission Weight"].default_value = .85; g.inputs["IOR"].default_value = 1.5
NUIT, SOIR = A.moment == "nuit", A.moment == "soir"
LUM = 4.0 if NUIT else (1.4 if SOIR else 0.0)
M["vitre_on"] = plain("VR_vitre_allumee", "#e9d2b0", .15, emit="#ffb46b", es=LUM)
M["plafond_on"] = plain("VR_plafond_resto", "#e8dcc8", .6, emit="#ffc985", es=LUM * .8)
if LUM:   # verre de l'étage vitré : laisse voir l'éclairage intérieur le soir
    g = bsdf(M["verre_noir"]); g.inputs["Transmission Weight"].default_value = .75; g.inputs["Base Color"].default_value = srgb("#1d2a33")
if LUM:   # enseigne et vitrines du restaurant éclairées le soir
    for k, f in (("bandeau", .9), ("enseigne", .9), ("vitrine", 2.2)):
        b = bsdf(M[k]); im = next(n for n in M[k].node_tree.nodes if n.type == "TEX_IMAGE")
        M[k].node_tree.links.new(im.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = f * (1.0 if NUIT else .5)
g = bsdf(M["vitre"]); g.inputs["Specular IOR Level"].default_value = .8
g = bsdf(M["verre_noir"]); g.inputs["Specular IOR Level"].default_value = 1.0
for k in ("fer", "balustres"):
    try: M[k].surface_render_method = "DITHERED"
    except Exception: pass

# ------------------------------------------------------------------ 3. géométrie : boîtes regroupées par matériau
BOX = {}
def box(mk, x0, x1, y0, y1, z0, z1, front=None):
    """front : matériau de la face avant (-Y) si différent."""
    BOX.setdefault(mk, []).append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), front))
def build_boxes(prefix):
    for mk, lst in BOX.items():
        me = bpy.data.meshes.new(prefix + mk); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
        mats = [M[mk]]; fronts = {}
        for (x0, x1, y0, y1, z0, z1, fr) in lst:
            r = bmesh.ops.create_cube(bm, size=1)
            for v in r["verts"]:
                v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
            for f in {f for v in r["verts"] for f in v.link_faces}:
                n = f.normal
                if fr and n.y < -.9:
                    if fr not in fronts: fronts[fr] = len(mats); mats.append(M[fr])
                    f.material_index = fronts[fr]
                for l in f.loops:
                    c = l.vert.co
                    if abs(n.z) > .9: l[uvl].uv = (c.x, c.y)
                    elif abs(n.x) > .9: l[uvl].uv = (c.y, c.z)
                    else: l[uvl].uv = (c.x, c.z)
        bm.normal_update(); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        ob = bpy.data.objects.new(prefix + mk, me); COL.objects.link(ob)
        stats[prefix + mk] = len(me.polygons)
    BOX.clear()
def quad(name, mk, p0, p1, p2, p3, uv=((0, 0), (1, 0), (1, 1), (0, 1)), both=False):
    """Panneau texturé (UV 0..1 ou en mètres)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)])
    for l, u in zip(f.loops, uv): l[uvl].uv = u
    bm.to_mesh(me); bm.free(); me.materials.append(M[mk])
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob); return ob
def wall_with_holes(mk, x0, x1, z0, z1, y0, y1, holes, front=None):
    """Mur (bande d'étage) percé de baies rectangulaires (xa, xb, za, zb) qui ne se chevauchent pas en X."""
    xs = sorted(holes)
    cur = x0
    for (xa, xb, za, zb) in xs:
        if xa > cur: box(mk, cur, xa, y0, y1, z0, z1, front)
        if za > z0: box(mk, xa, xb, y0, y1, z0, za, front)
        if zb < z1: box(mk, xa, xb, y0, y1, zb, z1, front)
        cur = xb
    if cur < x1: box(mk, cur, x1, y0, y1, z0, z1, front)

def window(xa, xb, za, zb, yw, shutter=.3, frame_mk="pvc"):
    """Fenêtre : dormant, vitrage et coffre de volet roulant (fraction fermée)."""
    t = .06
    box(frame_mk, xa, xb, yw, yw + .08, za, za + t); box(frame_mk, xa, xb, yw, yw + .08, zb - t, zb)
    box(frame_mk, xa, xa + t, yw, yw + .08, za, zb); box(frame_mk, xb - t, xb, yw, yw + .08, za, zb)
    xm = (xa + xb) / 2; box(frame_mk, xm - .03, xm + .03, yw, yw + .08, za, zb)
    box("vitre_on" if (LUM and rnd.random() < .33) else "vitre", xa + t, xb - t, yw + .03, yw + .05, za + t, zb - t)
    if shutter > 0:
        box("pvc", xa + t, xb - t, yw - .02, yw + .02, zb - t - (zb - za) * shutter, zb - t)

def curved_slab(cx, w, depth, z, th, y0=0.0):
    """Dalle de balcon galbée (extrémités arrondies) ; renvoie le contour avant (points) pour le garde-corps."""
    r = min(depth, w / 2) * .9; pts = []
    pts.append((cx - w / 2, y0))
    for i in range(9):
        a = math.pi - i / 8 * math.pi / 2
        pts.append((cx - w / 2 + r + math.cos(a) * r, y0 - depth + r - math.sin(a) * r))
    for i in range(9):
        a = math.pi * 1.5 + i / 8 * math.pi / 2
        pts.append((cx + w / 2 - r + math.cos(a) * r, y0 - depth + r + math.sin(a) * r))
    pts.append((cx + w / 2, y0))
    return pts
def extrude_poly(name, mk, pts, z0, z1):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]; top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((bot[i], bot[j], top[j], top[i]))
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.materials.append(M[mk])
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob); return ob
def ribbon(name, mk, pts, z0, z1):
    """Garde-corps suivant un contour ; UV en mètres (longueur, hauteur)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    s = [0.0]
    for (a, b) in zip(pts, pts[1:]): s.append(s[-1] + math.dist(a, b))
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        f = bm.faces.new([bm.verts.new((xa, ya, z0)), bm.verts.new((xb, yb, z0)), bm.verts.new((xb, yb, z1)), bm.verts.new((xa, ya, z1))])
        for l, u in zip(f.loops, ((s[i], 0), (s[i + 1], 0), (s[i + 1], z1 - z0), (s[i], z1 - z0))): l[uvl].uv = u
    bm.to_mesh(me); bm.free(); me.materials.append(M[mk])
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob); return ob

# ================================================================== ARABESQUE (x -24,45 .. -7,45 ; 17 m de façade)
AX0, AX1, AD = -24.45, -7.45, 20.0
W = AX1 - AX0
fx = lambda f: AX0 + W * f
Z_RDC, Z_VIT, Z_E1 = 7.1, 11.1, 11.1       # RDC double hauteur + bandeau ; étage vitré ; 1er étage pierre
FL = [11.1, 14.6, 18.1, 21.6]               # trois étages de 3,50 m
Z_ATT, Z_TOP = 21.6, 25.4
# corps : faces latérales et toit en pierre, face avant « intérieur » (visible seulement à travers les vitrages)
box("pierre", AX0, AX1, .32, AD, 0, Z_ATT, front="interieur")
# étages en pierre : peau de façade percée (Y 0..0,32)
BAYS = [(.10, 1.35, "fen"), (.31, 1.55, "bal"), (.68, 1.55, "bal"), (.88, 1.35, "fen")]
for i in range(3):
    z0, z1 = FL[i], FL[i + 1]
    holes = []
    for f, w, kind in BAYS:
        cx = fx(f)
        za, zb = (z0 + .12, z0 + 2.35) if kind == "bal" else (z0 + .2, z0 + 2.25)
        holes.append((cx - w / 2, cx + w / 2, za, zb))
        # encadrement en pierre plus claire, en saillie de 6 cm
        box("pierre_cadre", cx - w / 2 - .2, cx - w / 2, -.06, 0, za - .2, zb + .2)
        box("pierre_cadre", cx + w / 2, cx + w / 2 + .2, -.06, 0, za - .2, zb + .2)
        box("pierre_cadre", cx - w / 2 - .2, cx + w / 2 + .2, -.06, 0, zb, zb + .2)
        box("pierre_cadre", cx - w / 2 - .25, cx + w / 2 + .25, -.1, 0, za - .2, za)
        window(cx - w / 2, cx + w / 2, za, zb, .16, shutter=rnd.choice([.15, .35, .5, .7]))
        if kind == "fen":   # garde-corps bas en fer forgé dans la baie
            quad(f"VR_arab_gc_{i}_{f}", "fer", (cx - w / 2, .05, za), (cx + w / 2, .05, za), (cx + w / 2, .05, za + .95), (cx - w / 2, .05, za + .95),
                 uv=((0, 0), (w, 0), (w, .95), (0, .95)))
        else:               # balcon galbé : dalle en pierre et garde-corps galbé
            pts = curved_slab(cx, 2.55, .9, z0, .22)
            extrude_poly(f"VR_arab_balcon_{i}_{f}", "pierre_cadre", pts, z0 - .1, z0 + .14)
            ribbon(f"VR_arab_fer_{i}_{f}", "fer", [(x, y - .02) for x, y in pts[1:-1]], z0 + .14, z0 + 1.15)
    wall_with_holes("pierre", AX0, AX1, z0, z1, 0, .32, holes)
    box("pierre_cadre", AX0, AX1, -.04, 0, z0 - .02, z0 + .02)       # joint de dalle
# corniche sous l'attique
box("pierre_cadre", AX0 - .05, AX1, -.38, .3, Z_ATT - .25, Z_ATT + .22)
# attique : deux volumes hauts aux extrémités, partie centrale plus basse et en retrait
ATT = [(0.0, .50, Z_TOP, 0.0), (.50, .62, Z_TOP - 1.0, 1.0), (.62, 1.0, Z_TOP, 0.0)]
for a, b, top, ret in ATT:
    xa, xb = fx(a), fx(b)
    box("pierre", xa, xb, .32 + ret, AD - 1.5, Z_ATT, top, front="interieur")
    holes = []
    for f, w, kind in BAYS:
        cx = fx(f)
        if xa + .8 < cx < xb - .8:
            holes.append((cx - .65, cx + .65, Z_ATT + .55, Z_ATT + 2.55))
            box("pierre_cadre", cx - .85, cx - .65, ret - .06, ret, Z_ATT + .35, Z_ATT + 2.75)
            box("pierre_cadre", cx + .65, cx + .85, ret - .06, ret, Z_ATT + .35, Z_ATT + 2.75)
            box("pierre_cadre", cx - .85, cx + .85, ret - .06, ret, Z_ATT + 2.55, Z_ATT + 2.75)
            window(cx - .65, cx + .65, Z_ATT + .55, Z_ATT + 2.55, ret + .16, shutter=rnd.choice([.1, .3]))
            quad(f"VR_arab_gc_att_{f}", "fer", (cx - .65, ret + .05, Z_ATT + .55), (cx + .65, ret + .05, Z_ATT + .55),
                 (cx + .65, ret + .05, Z_ATT + 1.45), (cx - .65, ret + .05, Z_ATT + 1.45), uv=((0, 0), (1.3, 0), (1.3, .9), (0, .9)))
    wall_with_holes("pierre", xa, xb, Z_ATT, top, ret, ret + .32, holes)
    box("pierre_cadre", xa, xb, ret - .05, AD - 1.5, top, top + .12)   # couvertine
# mât sur le toit (treillis métallique)
mx_, my_ = fx(.80), 6.0
for dx in (-.35, .35):
    for dy in (-.35, .35): box("rouille", mx_ + dx - .03, mx_ + dx + .03, my_ + dy - .03, my_ + dy + .03, Z_TOP, Z_TOP + 3.2)
for k in range(5): box("rouille", mx_ - .38, mx_ + .38, my_ - .38, my_ + .38, Z_TOP + .6 * k + .3, Z_TOP + .6 * k + .34)
# étage vitré noir (mur-rideau) en léger encorbellement
box("alu_noir", AX0, AX1, -.25, .32, Z_RDC, Z_RDC + .75, front=None)          # allège noire
box("verre_noir", AX0 + .05, AX1 - .05, -.2, -.16, Z_RDC + .75, Z_VIT - .1)
box("alu_noir", AX0, AX1, -.27, .32, Z_VIT - .12, Z_VIT)                      # nez de dalle
for k in range(11):
    x = AX0 + .05 + k * (W - .1) / 10; box("alu_noir", x - .035, x + .035, -.24, -.14, Z_RDC + .75, Z_VIT - .1)
for z in (Z_RDC + 2.0, Z_RDC + 2.95): box("alu_noir", AX0 + .05, AX1 - .05, -.24, -.14, z - .03, z + .03)
box("interieur", AX0, AX1, .3, .35, Z_RDC, Z_VIT)
if LUM:
    for k in range(6): box("plafond_on", AX0 + .6 + k * 2.75, AX0 + 2.4 + k * 2.75, -.1, .3, Z_VIT - .35, Z_VIT - .3)
for k in (2, 7):   # deux ouvrants à l'italienne entrouverts
    x = AX0 + .05 + k * (W - .1) / 10
    box("verre_noir", x + .05, x + (W - .1) / 10 - .05, -.55, -.2, Z_RDC + 1.4, Z_RDC + 1.95)
# RDC double hauteur : granit noir, vitrines à rosaces dorées, porte en fer forgé doré, rideau métallique
Z_B = 5.65                                   # dessous du bandeau
box("bandeau", AX0 - .25, AX1, -.42, -.12, Z_B, Z_RDC, front="bandeau")
bandeau = quad("VR_arab_bandeau", "bandeau", (AX0 - .25, -.43, Z_B), (AX1, -.43, Z_B), (AX1, -.43, Z_RDC), (AX0 - .25, -.43, Z_RDC))
OPEN = [(.03, .22), (.25, .43), (.46, .63), (.66, .82), (.85, .98)]
up = [(fx(a), fx(b), 3.55, 5.45) for a, b in OPEN]
lo = [(fx(a), fx(b), .15, 3.25) for a, b in OPEN]
wall_with_holes("granit", AX0, AX1, 0, 3.4, -.12, .1, lo)
wall_with_holes("granit", AX0, AX1, 3.4, Z_B, -.12, .1, up)
for k, (xa, xb, za, zb) in enumerate(up):
    quad(f"VR_arab_vit_h{k}", "vitrine", (xa, -.02, za), (xb, -.02, za), (xb, -.02, zb), (xa, -.02, zb))
    box("alu_noir", xa, xb, -.1, .0, za - .04, za)
for k, (xa, xb, za, zb) in enumerate(lo):
    mk = "porte" if k == 2 else ("rideau" if k == 3 else "vitrine")
    quad(f"VR_arab_vit_b{k}", mk, (xa, -.02, za), (xb, -.02, za), (xb, -.02, zb), (xa, -.02, zb),
         uv=((0, 0), ((xb - xa) / 1.5, 0), ((xb - xa) / 1.5, (zb - za) / 1.5), (0, (zb - za) / 1.5)) if mk == "rideau" else ((0, 0), (1, 0), (1, 1), (0, 1)))
box("granit", AX0, AX1, -.35, .1, 0, .15)                                     # emmarchement
# enseigne verticale « Arabesque · Oran » à l'angle gauche, perpendiculaire à la façade
ex = AX0 + .25
box("pvc", ex - .1, ex + .1, -1.35, -.1, 11.6, 14.4)
for sgn in (-1, 1):
    x = ex + sgn * .11
    p = [(x, -1.33, 11.62), (x, -.12, 11.62), (x, -.12, 14.38), (x, -1.33, 14.38)]
    quad(f"VR_arab_enseigne{sgn}", "enseigne", *(p if sgn > 0 else list(reversed(p))),
         uv=((0, 0), (1, 0), (1, 1), (0, 1)) if sgn > 0 else ((1, 1), (0, 1), (0, 0), (1, 0)))
# terrasse : bande de gazon synthétique, pots noirs avec oliviers
box("gazon", AX0 + .3, AX1 - .4, -1.25, -.35, 0, .05)
olive_src = bpy.data.collections.get("v3_small")
for k in range(7):
    x = AX0 + 1.0 + k * (W - 2.2) / 6
    box("pot", x - .28, x + .28, -1.0, -.44, 0, .62)
    if olive_src:
        e = bpy.data.objects.new(f"VR_olivier{k}", None); e.instance_type = "COLLECTION"; e.instance_collection = olive_src
        e.location = (x, -.72, .6); s = rnd.uniform(.32, .4); e.scale = (s, s, s * 1.1); e.rotation_euler[2] = rnd.uniform(0, 6.28)
        COL.objects.link(e)
build_boxes("VR_arab_")

# ================================================================== STRUCTURE INACHEVÉE (x -39,6 .. -24,45)
SX0, SX1, SD = -39.6, -24.6, 16.0
SL = [0.0, 3.9, 7.3, 10.7, 14.1]
for z in SL[1:]:
    box("beton", SX0, SX1, -.35, SD, z - .24, z)                     # dalle
    box("beton", SX0, SX1, -.35, -.05, z - .62, z - .24)             # poutre de rive
    box("beton_sombre", SX0 + .3, SX1 - .3, .2, SD - .3, z - .26, z - .24)   # sous-face (hourdis) dans l'ombre
cols = [SX0 + .3, (SX0 + SX1) / 2, SX1 - .3]
for cx in cols:
    for cy in (.0, 7.5, 15.0):
        box("beton", cx - .23, cx + .23, cy - .23 + .2, cy + .23 + .2, 0, SL[-1])
box("beton_sombre", SX0, SX1, SD - .2, SD, 0, SL[-2])                # mur de fond en parpaings
box("beton", SX0 - .01, SX0 + .2, 0, SD, 0, SL[-1] + 0)               # mitoyen gauche aveugle
# poteau en attente au-dessus de la dernière dalle et fers d'attente
pc = cols[1]
box("beton", pc - .45, pc + .45, -.1, 1.0, SL[-1], SL[-1] + 2.6)
for cx in cols:
    top = SL[-1] + (2.6 if cx == pc else 0)
    for i in range(4):
        for j in range(2):
            x = cx - .3 + i * .2; y = .1 + j * .6
            box("fer_attente", x - .012, x + .012, y - .012, y + .012, top, top + rnd.uniform(.9, 1.6))
# palissade en tôle bleue et quelques briques rouges
for k in range(int((SX1 - .3 - SX0) / .25)):
    x = SX0 + k * .25
    box("tole_bleue", x, x + .25, -.2 + (.04 if k % 2 else 0), -.12 + (.04 if k % 2 else 0), 0, 2.4)
box("rouille", SX1 - 2.3, SX1 - .4, -.15, -.05, 2.4, 2.7)
build_boxes("VR_chantier_")

# ================================================================== IMMEUBLE COLONIAL R+2 (x 7,45 .. 23)
CX0, CX1, CD = 7.45, 23.0, 12.0
CF = [0.0, 4.3, 7.7, 11.1]
box("blanc_colonial", CX0, CX1, .3, CD, 0, CF[-1], front="interieur")
# RDC : soubassement à bandes grises, trois rideaux métalliques, porte d'entrée en arc
DOORS = [(CX0 + .6, CX0 + 3.8, "rideau_blanc"), (CX0 + 4.6, CX0 + 7.8, "rideau_blanc"), (CX0 + 10.9, CX0 + 14.6, "rideau_blanc")]
ENT = (CX0 + 8.6, CX0 + 10.1)
holes = [(a, b, .1, 3.3) for a, b, _ in DOORS] + [(ENT[0], ENT[1], .1, 3.0)]
wall_with_holes("blanc_colonial", CX0, CX1, 0, CF[1], 0, .3, holes)
for a, b, mk in DOORS:
    quad(f"VR_col_rideau{a:.1f}", mk, (a, .1, .1), (b, .1, .1), (b, .1, 3.3), (a, .1, 3.3), uv=((0, 0), ((b - a) / 1.5, 0), ((b - a) / 1.5, 2.13), (0, 2.13)))
quad("VR_col_porte", "porte", (ENT[0], .12, .1), (ENT[1], .12, .1), (ENT[1], .12, 3.0), (ENT[0], .12, 3.0))
for k in range(7):   # bandes horizontales gris foncé du soubassement
    z = .25 + k * .5
    for (a, b) in ((CX0, DOORS[0][0]), (DOORS[0][1], DOORS[1][0]), (DOORS[1][1], ENT[0]), (ENT[1], DOORS[2][0]), (DOORS[2][1], CX1)):
        box("bandes", a, b, -.03, 0, z, z + .18)
box("blanc_colonial", ENT[0] - .35, ENT[1] + .35, -.15, 0, 3.0, 3.6)        # arc (linteau mouluré)
# étages : fenêtres à menuiseries bois, balcons à balustres, corniches
for i in (1, 2):
    z0, z1 = CF[i], CF[i + 1]
    holes = []
    for cxw in (CX0 + 2.2, CX0 + 6.0, CX0 + 9.4, CX0 + 13.4):
        holes.append((cxw - .65, cxw + .65, z0 + .3, z0 + 2.5))
        window(cxw - .65, cxw + .65, z0 + .3, z0 + 2.5, .14, shutter=0, frame_mk="bois")
    wall_with_holes("blanc_colonial", CX0, CX1, z0, z1, 0, .3, holes)
    box("blanc_colonial", CX0, CX1, -.25, 0, z0 - .2, z0 + .08)           # corniche d'étage
    for a, b in ((CX0 + 1.0, CX0 + 7.2), (CX0 + 12.2, CX0 + 14.6)):
        box("blanc_colonial", a, b, -1.05, 0, z0 - .18, z0 + .06)       # dalle de balcon
        for (p0, p1) in (((a, -1.0), (b, -1.0)), ((a, -1.0), (a, 0)), ((b, -1.0), (b, 0))):
            ribbon(f"VR_col_bal_{i}_{a:.1f}_{p0[0]:.1f}_{p1[1]:.1f}", "balustres", [p0, p1], z0 + .06, z0 + .96)
# couronnement : corniche et acrotère à balustres
box("blanc_colonial", CX0, CX1, -.35, .3, CF[-1] - .1, CF[-1] + .25)
ribbon("VR_col_acrotere", "balustres", [(CX0, -.1), (CX1, -.1)], CF[-1] + .25, CF[-1] + 1.15)
for x in (CX0 + 1.2, CX0 + 9.0): box("clim", x, x + .85, -.35, 0, 6.0, 6.6)
build_boxes("VR_colonial_")

# ================================================================== TOUR BLANCHE R+9 (derrière l'immeuble colonial)
TX0, TX1, TY0, TY1 = 8.0, 28.5, 12.6, 30.0
TF = [1.0 + 3.15 * k for k in range(11)]               # 10 niveaux : toit à 32,5 m
box("tour_blanc", TX0, TX1, TY0, TY1, 0, TF[-1], front="tour_blanc")
LOG = (TX0 + 7.0, TX0 + 12.6)                          # bande de loggias gris foncé, au centre de la face avant (photo)
box("tour_gris", LOG[0] - .3, LOG[1] + .3, TY0 - .25, TY0, 3.0, TF[-1] + .4)
for i in range(1, 10):
    z0, z1 = TF[i], TF[i + 1]
    box("vitre", LOG[0] + 1.2, LOG[1] - 1.0, TY0 - .27, TY0 - .25, z0 + .25, z0 + 2.4)  # baie vitrée au fond de la loggia (gris foncé)
    box("tour_blanc", LOG[0], LOG[1], TY0 - 1.5, TY0 - .25, z0, z0 + .22)           # dalle (nez blanc)
    gc = quad(f"VR_tour_gc{i}", "verre_gc", (LOG[0] + .2, TY0 - 1.48, z0 + .22), (LOG[1] - .2, TY0 - 1.48, z0 + .22),
              (LOG[1] - .2, TY0 - 1.48, z0 + 1.2), (LOG[0] + .2, TY0 - 1.48, z0 + 1.2))
    box("clim", LOG[0] + .6, LOG[0] + 1.45, TY0 - .9, TY0 - .3, z0 + .25, z0 + .85)
    for x in (TX0 + 2.2, TX0 + 4.8, TX0 + 15.0, TX0 + 18.0):                        # fenêtres des parties blanches
        window(x - .55, x + .55, z0 + .8, z0 + 2.3, TY0 - .1, shutter=rnd.choice([0, .2, .5]))
        box("interieur", x - .55, x + .55, TY0 - .02, TY0, z0 + .8, z0 + 2.3)
    box("tour_gris", LOG[1] + .3, TX1, TY0 - .03, TY0, z0 - .03, z0 + .03)          # rainure d'étage
    if i >= 4:   # balcons d'angle à garde-corps vitré (partie droite, étages hauts)
        box("tour_blanc", TX1 - 4.2, TX1 + .4, TY0 - 1.3, TY0, z0, z0 + .2)
        quad(f"VR_tour_gc_angle{i}", "verre_gc", (TX1 - 4.1, TY0 - 1.28, z0 + .2), (TX1 + .3, TY0 - 1.28, z0 + .2), (TX1 + .3, TY0 - 1.28, z0 + 1.15), (TX1 - 4.1, TY0 - 1.28, z0 + 1.15))
    for y in (TY0 + 3.0, TY0 + 8.0, TY0 + 13.0):                                     # face latérale gauche
        box("interieur", TX0 - .02, TX0, y - .4, y + .4, z0 + 1.0, z0 + 2.1)
    box("tour_gris", TX0 - .03, TX0, TY0, TY1, z0 - .03, z0 + .03)
# terrasse en toiture : édicule et garde-corps vitrés
box("tour_blanc", TX0 + 2.0, TX0 + 8.0, TY0 + 4.0, TY0 + 9.0, TF[-1], TF[-1] + 2.8)
for (p0, p1) in (((TX0, TY0 - .05), (TX1, TY0 - .05)), ((TX0 - .05, TY0), (TX0 - .05, TY1))):
    quad(f"VR_tour_gc_toit{p0[0]:.0f}{p1[1]:.0f}", "verre_gc", (p0[0], p0[1], TF[-1]), (p1[0], p1[1], TF[-1]), (p1[0], p1[1], TF[-1] + 1.1), (p0[0], p0[1], TF[-1] + 1.1))
build_boxes("VR_tour_")

# ================================================================== TROTTOIR : palmiers, lampadaire, pins
def dup(src_name, loc, scale=1.0, rotz=0.0, name=None):
    s = bpy.data.objects.get(src_name)
    if not s: return None
    o = bpy.data.objects.new(name or ("VR_" + src_name), s.data)
    o.location = loc; o.scale = (scale, scale, scale); o.rotation_euler[2] = rotz; COL.objects.link(o); return o
def phoenix(name, x, y, H, R, nf, seed, trunk_r=.42):
    """Palmier des Canaries (Phoenix canariensis) comme celui de la photo : stipe épais à écailles en losange,
    couronne dense de palmes arquées (vertes en haut, retombantes dessous)."""
    pr = random.Random(seed); me = bpy.data.meshes.new(name); bm = bmesh.new()
    ring, seg = 16, 12; prev = None
    for i in range(seg + 1):
        t = i / seg; z = H * t; r = trunk_r * (1.15 - .25 * t) + (.12 if i == 0 else 0)
        vs = [bm.verts.new((x + math.cos(a) * r * (1 + .05 * math.sin(a * 6 + i)), y + math.sin(a) * r, z)) for a in [j / ring * math.tau for j in range(ring)]]
        if prev:
            for j in range(ring): bm.faces.new((prev[j], prev[(j + 1) % ring], vs[(j + 1) % ring], vs[j])).material_index = 0
        prev = vs
    top = Vector((x, y, H + .2))
    for f_ in range(nf):
        az = pr.uniform(0, math.tau); tier = pr.random()
        el = math.radians(-30 + 85 * tier ** .9 + pr.uniform(-8, 8))      # dessous arqué, dessus dressé (couronne en boule étalée)
        Lr = R * pr.uniform(.85, 1.1); dry = tier < .12
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        side = Vector((-math.sin(az), math.cos(az), 0)); p = top + Vector((0, 0, pr.uniform(-.4, .4))); pts = []
        for s in range(16):
            pts.append(p.copy()); p = p + d * (Lr / 16); d = (d + Vector((0, 0, -.055))).normalized()
        mi = 2 if dry else 1
        for s in range(1, 15):
            q = pts[s]; tng = (pts[s + 1] - pts[s - 1]).normalized()
            ll = .75 * math.sin(math.pi * min(1, s / 15 + .08)) + .1
            for sg in (-1, 1):
                for k2 in (0, 1):
                    dirl = (side * sg * .8 + tng * .5 + Vector((0, 0, .3 if k2 else -.2))).normalized()
                    w = tng * .055
                    fc = bm.faces.new([bm.verts.new(q - w), bm.verts.new(q + w), bm.verts.new(q + dirl * ll + w * .35), bm.verts.new(q + dirl * ll - w * .35)])
                    fc.material_index = mi
    # « ananas » : base des palmes coupées sous la couronne
    for k in range(40):
        a = pr.uniform(0, math.tau); z = H - pr.uniform(0, .9); r = trunk_r * .95
        c = Vector((x + math.cos(a) * r, y + math.sin(a) * r, z)); o = Vector((math.cos(a), math.sin(a), .6)).normalized() * .35
        fc = bm.faces.new([bm.verts.new(c - side * .08), bm.verts.new(c + side * .08), bm.verts.new(c + o + Vector((0, 0, .1))), bm.verts.new(c + o)]); fc.material_index = 0
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for mn in ("DR_palm_trunk", "DR_palm_frond", "DR_palm_dry"): me.materials.append(bpy.data.materials.get(mn) or M["bois"])
    o = bpy.data.objects.new(name, me); COL.objects.link(o); return o
phoenix("VR_grand_palmier", -8.4, -2.45, 5.3, 4.8, 95, 31)                       # devant l'Arabesque
phoenix("VR_jeune_palmier", -2.0, -2.5, .5, 2.2, 28, 7, trunk_r=.22)            # jeune palmier devant la résidence
# lampadaire LED (~9,5 m) devant la résidence, crosse vers la chaussée
def lamp(x, y):
    me = bpy.data.meshes.new("VR_lamp"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.11, radius2=.06, depth=9.4,
                          matrix=__import__("mathutils").Matrix.Translation((x, y, 4.7)))
    bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.get("M_lamp_alu") or M["alu_noir"])
    o = bpy.data.objects.new("VR_lampadaire_mat", me); COL.objects.link(o)
    box("alu_noir", x - .04, x + .04, y - 1.5, y + .02, 9.25, 9.33)
    box("alu_noir", x - .17, x + .17, y - 2.1, y - 1.35, 9.18, 9.32)
    led = plain("M_lamp_led", "#fff1dc", .3, emit="#fff1dc", es=2.0)
    M["led"] = led; box("led", x - .14, x + .14, y - 2.05, y - 1.4, 9.17, 9.18)
lamp(2.8, -2.95)
# panneau rond « stationnement interdit » près du jeune palmier
box("alu_noir", 4.6, 4.66, -2.84, -2.78, 0, 2.6)
M["panneau"] = plain("VR_panneau_bleu", "#1f4fa0", .4); box("panneau", 4.36, 4.9, -2.86, -2.84, 2.35, 2.89)
build_boxes("VR_rue_")
# deux grands pins devant l'immeuble colonial (même essence que ceux des photos, ~15 m)
pin_pairs = [("pine_tree_01_b_LOD2", "pine_tree_01_trunk_b"), ("pine_tree_01_c_LOD2", "pine_tree_01_trunk_c")]
for (crown, trunk), (tx, sc_) in zip(pin_pairs, ((10.8, 1.05), (19.6, .9))):
    t = bpy.data.objects.get(trunk); c = bpy.data.objects.get(crown)
    if not (t and c): continue
    bb = [t.matrix_world @ Vector(v) for v in t.bound_box]
    cx_, cy_ = sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8
    for src in (t, c):
        o = bpy.data.objects.new("VR_" + src.name, src.data); o.matrix_world = src.matrix_world.copy()
        o.scale = tuple(v * sc_ for v in src.scale)
        o.location = (tx + (src.location.x - cx_) * sc_, -2.6 + (src.location.y - cy_) * sc_, src.location.z)
        COL.objects.link(o)
        if src is c:
            for k, rz in enumerate((1.9, 4.1)):
                o2 = bpy.data.objects.new(f"VR_{src.name}_bis{k}", src.data); o2.matrix_world = o.matrix_world.copy()
                COL.objects.link(o2); bpy.context.view_layer.update()
                # rotation autour du tronc
                from mathutils import Matrix
                piv = Vector((tx, -2.6, 0)); R_ = Matrix.Translation(piv) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Translation(-piv)
                o2.matrix_world = R_ @ o.matrix_world @ Matrix.Scale(rnd.uniform(.9, 1.0), 4)
    stats.setdefault("pins", []).append(crown)

stats["objects"] = len(COL.objects)
stats["faces"] = sum(len(o.data.polygons) for o in COL.objects if o.type == "MESH")
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({k: v for k, v in stats.items() if not k.startswith("VR_")} | {"save": A.save}))
