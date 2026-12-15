"""Quartier détaillé autour de la Résidence Trait d'Union (Blender 5.3, skills blender-geometry-nodes / -texturing / -pbr-materials).

Remplace les « boîtes » du quartier (OSM_buildings, Frontage, mitoyens, arbres en boules) par de vrais immeubles :
- murs percés de vraies ouvertures (embrasures de 22 cm, appuis), bandeaux d'étage, acrotères ;
- menuiseries instanciées (geometry nodes) : volets roulants, persiennes battantes, grilles de défense,
  balcons ouverts / fermés, commerces (rideau métallique ou vitrine), portes d'entrée ;
- éléments de vie : climatiseurs, linge, paraboles, citernes, antennes, cages d'escalier ;
- enduits : base PBR teintée par immeuble + salissures (pied de mur, coulures, poussière, variations) selon le skill texturing.

Args: --quartier quartier.json --geo scene_geo.json --city city_buildings_osm.json --roads city_roads_osm.json
      --radius 1000 --save out.blend
"""
import bpy, bmesh, sys, json, math, random, argparse, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--quartier"); ap.add_argument("--geo"); ap.add_argument("--city"); ap.add_argument("--roads")
ap.add_argument("--radius", type=float, default=1000.0); ap.add_argument("--save")
A = ap.parse_args(argv)
rnd = random.Random(2026)
TEXS = "C:/Users/Adel/Desktop/immobillier/blender-assets/textures/"
TEXP = "C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/"
sc = bpy.context.scene
geo = json.load(open(A.geo, encoding="utf-8"))
LAT0, LON0, BEAR = geo["lat0"], geo["lon0"], math.radians(geo["bearing"])
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
UX, UY = math.sin(BEAR), math.cos(BEAR); NX_, NY_ = UY, -UX
def g2l(lat, lon):
    e, n = (lon - LON0) * KX, (lat - LAT0) * KY
    return (-(e * UX + n * UY), e * NX_ + n * NY_)

# ------------------------------------------------------------------ nettoyage de l'ancien quartier
removed = []
mito = []
for ob in list(bpy.data.objects):
    n = ob.name
    if n.startswith("COMMON_d6d2ca") and ob.type == "MESH":
        # mitoyens : on garde leurs volumes (îlots) pour les reconstruire en détail
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
        seen = set()
        for v in bm.verts:
            if v.index in seen: continue
            stack = [v]; isl = []
            while stack:
                w = stack.pop()
                if w.index in seen: continue
                seen.add(w.index); isl.append(w.co.copy())
                stack.extend(e.other_vert(w) for e in w.link_edges)
            xs = [c.x for c in isl]; ys = [c.y for c in isl]; zs = [c.z for c in isl]
            if max(zs) - min(zs) > 3 and (max(xs) - min(xs)) * (max(ys) - min(ys)) > 15:
                mito.append(((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)), max(zs)))
        bm.free()
    if (n in ("OSM_buildings", "Frontage", "Ground", "LeafCard", "OSM_roads") or n.startswith(("Cylinder", "Icosphere", "COMMON_d6d2ca"))):
        removed.append(n); bpy.data.objects.remove(ob, do_unlink=True)

# ------------------------------------------------------------------ outils matériaux
def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)
def rgba(h): return srgb(h) + (1.0,)
def img(path, color=True):
    im = bpy.data.images.load(path, check_existing=True)
    if not color: im.colorspace_settings.name = "Non-Color"
    return im
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def new_mat(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = N(nt, "ShaderNodeOutputMaterial"); bs = N(nt, "ShaderNodeBsdfPrincipled")
    L(nt, bs.outputs[0], out.inputs[0]); return m, nt, bs
def boxtex(nt, path, scale, color=True, blend=.25):
    tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(nt, tc.outputs["Object"], mp.inputs[0])
    t = N(nt, "ShaderNodeTexImage", projection="BOX", projection_blend=blend); t.image = img(path, color)
    L(nt, mp.outputs[0], t.inputs[0]); return t
def noise(nt, scale, detail=4.0, coords=None, stretch=None):
    nz = N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    tc = N(nt, "ShaderNodeTexCoord")
    if stretch:
        mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
        L(nt, tc.outputs["Object" if coords is None else coords], mp.inputs[0]); L(nt, mp.outputs[0], nz.inputs[0])
    else:
        L(nt, tc.outputs["Object" if coords is None else coords], nz.inputs[0])
    return nz
def mix(nt, fac, a, b, mode="MIX"):
    m = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type=mode)
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: L(nt, fac, m.inputs[0])
    for i, s in ((6, a), (7, b)):
        if isinstance(s, tuple): m.inputs[i].default_value = s
        else: L(nt, s, m.inputs[i])
    return m.outputs[2]
def ramp(nt, src, a, b):
    mr = N(nt, "ShaderNodeMapRange"); L(nt, src, mr.inputs[0]); mr.inputs[1].default_value = a; mr.inputs[2].default_value = b
    return mr.outputs[0]
def attr(nt, name, kind="GEOMETRY"):
    return N(nt, "ShaderNodeAttribute", attribute_type=kind, attribute_name=name)

def plaster_mat(name, tex="white_plaster_rough_01", scale=.45, rough=(.78, .95), streaks=.22, base_dirt=.35, dust=.25):
    """Enduit (skill texturing) : base PBR teintée (attribut 'tint' par face, sinon gris chaud),
    puis salissure en pied de mur, coulures verticales, poussière sur l'horizontal, variations, rugosité cassée."""
    m, nt, bs = new_mat(name)
    d = boxtex(nt, f"{TEXS}{tex}/{tex}_diff_2k.jpg", scale)
    r = boxtex(nt, f"{TEXS}{tex}/{tex}_rough_2k.jpg", scale, False)
    nm = boxtex(nt, f"{TEXS}{tex}/{tex}_nor_gl_2k.png", scale, False)
    # désaturer la texture puis teinter
    bw = N(nt, "ShaderNodeRGBToBW"); L(nt, d.outputs[0], bw.inputs[0])
    # texture adoucie : grain fin de l'enduit, sans motif de blocs (valeur 0..1 → 0,74..1,1)
    gain = N(nt, "ShaderNodeMapRange"); L(nt, bw.outputs[0], gain.inputs[0]); gain.inputs[3].default_value = .74; gain.inputs[4].default_value = 1.1
    ta = attr(nt, "tint")
    base = mix(nt, 1.0, ta.outputs["Color"], gain.outputs[0], "MULTIPLY")
    # variations à grande échelle (reprises d'enduit, soleil)
    v = noise(nt, .08, 3.0)
    base = mix(nt, ramp(nt, v.outputs[0], .35, .75), base, base, "MIX")
    vv = mix(nt, ramp(nt, v.outputs[0], .3, .8), (0.92, 0.9, 0.86, 1), (1.04, 1.03, 1.0, 1), "MIX")
    base = mix(nt, 1.0, base, vv, "MULTIPLY")
    # pied de mur : éclaboussures et poussière de la rue (0 → 1,4 m)
    tc = N(nt, "ShaderNodeTexCoord"); sep = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Object"], sep.inputs[0])
    foot = ramp(nt, sep.outputs[2], 1.4, 0.0)
    fn = noise(nt, 1.5, 6.0)
    fm = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, foot, fm.inputs[0]); L(nt, ramp(nt, fn.outputs[0], .3, .7), fm.inputs[1])
    fm2 = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, fm.outputs[0], fm2.inputs[0]); fm2.inputs[1].default_value = base_dirt
    base = mix(nt, fm2.outputs[0], base, rgba("#6e6253"))
    # coulures : bruit étiré verticalement (pluie qui ruisselle sous les appuis et acrotères)
    st = noise(nt, 2.2, 5.0, stretch=(9.0, 9.0, .35))
    stm = ramp(nt, st.outputs[0], .52, .72)
    stx = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, stm, stx.inputs[0]); stx.inputs[1].default_value = streaks
    base = mix(nt, stx.outputs[0], base, rgba("#5d564d"))
    # poussière sur les surfaces tournées vers le haut
    gm = N(nt, "ShaderNodeNewGeometry"); sn = N(nt, "ShaderNodeSeparateXYZ"); L(nt, gm.outputs["Normal"], sn.inputs[0])
    up = ramp(nt, sn.outputs[2], .55, .95)
    dm = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, up, dm.inputs[0]); dm.inputs[1].default_value = dust
    base = mix(nt, dm.outputs[0], base, rgba("#b9ab95"))
    L(nt, base, bs.inputs["Base Color"])
    # rugosité : texture + cassure ±25 % (le gain de réalisme le moins cher)
    rb = noise(nt, 3.0, 6.0)
    rr = N(nt, "ShaderNodeMapRange"); L(nt, r.outputs[0], rr.inputs[0]); rr.inputs[3].default_value = rough[0]; rr.inputs[4].default_value = rough[1]
    rk = N(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); L(nt, rb.outputs[0], rk.inputs[0]); rk.inputs[1].default_value = .18; L(nt, rr.outputs[0], rk.inputs[2])
    rk2 = N(nt, "ShaderNodeMath", operation="SUBTRACT"); L(nt, rk.outputs[0], rk2.inputs[0]); rk2.inputs[1].default_value = .09
    L(nt, rk2.outputs[0], bs.inputs["Roughness"])
    nmap = N(nt, "ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = .3
    L(nt, nm.outputs[0], nmap.inputs["Color"]); L(nt, nmap.outputs[0], bs.inputs["Normal"])
    return m

def plain(name, col, rough=.5, metal=0.0, coat=0.0, var=None):
    """var : liste de couleurs choisies par instance (attribut 'var' de l'instancieur, 0..1)."""
    m, nt, bs = new_mat(name)
    if var:
        a = attr(nt, "var", "INSTANCER")
        cr = N(nt, "ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
        els = cr.color_ramp.elements
        while len(els) < len(var): els.new(0.5)
        for i, h in enumerate(var):
            els[i].position = i / len(var); els[i].color = rgba(h)
        L(nt, a.outputs["Fac"], cr.inputs[0])
        nz = noise(nt, 6.0, 4.0)
        L(nt, mix(nt, ramp(nt, nz.outputs[0], .3, .7), cr.outputs[0], cr.outputs[0]), bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = rgba(col) if isinstance(col, str) else col + (1,)
    rb = noise(nt, 8.0, 4.0)
    rk = N(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); L(nt, rb.outputs[0], rk.inputs[0]); rk.inputs[1].default_value = rough * .4; rk.inputs[2].default_value = rough * .8
    L(nt, rk.outputs[0], bs.inputs["Roughness"])
    bs.inputs["Metallic"].default_value = metal
    if coat: bs.inputs["Coat Weight"].default_value = coat
    return m

def glass_mat(name, alpha=1.0):
    m, nt, bs = new_mat(name)
    bs.inputs["Base Color"].default_value = rgba("#0d1114"); bs.inputs["Roughness"].default_value = .04
    bs.inputs["Specular IOR Level"].default_value = .6
    # reflets légèrement irréguliers (verre flotté)
    nz = noise(nt, .6, 2.0); nm = N(nt, "ShaderNodeBump"); nm.inputs["Strength"].default_value = .03
    L(nt, nz.outputs[0], nm.inputs["Height"]); L(nt, nm.outputs[0], bs.inputs["Normal"])
    if alpha < 1: bs.inputs["Alpha"].default_value = alpha
    return m

def shutter_tex_mat(name, var):
    """Rideau métallique de commerce : texture painted_metal_shutter teintée par instance + saleté."""
    m, nt, bs = new_mat(name)
    tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.45, .45, .45)
    L(nt, tc.outputs["Generated"], mp.inputs[0])
    d = N(nt, "ShaderNodeTexImage"); d.image = img(TEXP + "painted_metal_shutter/diff.jpg"); L(nt, mp.outputs[0], d.inputs[0])
    nm = N(nt, "ShaderNodeTexImage"); nm.image = img(TEXP + "painted_metal_shutter/nor.jpg", False); L(nt, mp.outputs[0], nm.inputs[0])
    a = attr(nt, "var", "INSTANCER")
    cr = N(nt, "ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    while len(cr.color_ramp.elements) < len(var): cr.color_ramp.elements.new(.5)
    for i, h in enumerate(var): cr.color_ramp.elements[i].position = i / len(var); cr.color_ramp.elements[i].color = rgba(h)
    L(nt, a.outputs["Fac"], cr.inputs[0])
    bw = N(nt, "ShaderNodeRGBToBW"); L(nt, d.outputs[0], bw.inputs[0])
    L(nt, mix(nt, 1.0, cr.outputs[0], bw.outputs[0], "MULTIPLY"), bs.inputs["Base Color"])
    bs.inputs["Metallic"].default_value = .55; bs.inputs["Roughness"].default_value = .5
    nmap = N(nt, "ShaderNodeNormalMap"); L(nt, nm.outputs[0], nmap.inputs["Color"]); L(nt, nmap.outputs[0], bs.inputs["Normal"])
    return m

def emissive(name, hexc, strength):
    m, nt, bs = new_mat(name)
    bs.inputs["Base Color"].default_value = rgba(hexc); bs.inputs["Emission Color"].default_value = rgba(hexc)
    bs.inputs["Emission Strength"].default_value = strength; return m

# -- palette des enduits d'Oran (blanc, crème, sable, ocre clair, rose pâle, gris chaud)
WALL_TINTS = ["#f1ece2", "#ece3d2", "#e8dcc4", "#e3d1b2", "#d9c19c", "#efe6dc", "#e6d6c6", "#dcd4c8", "#f3efe8", "#d8c3a5", "#e9ddd0"]
M_WALL = plaster_mat("DR_wall", scale=1.1)
M_SIDE = plaster_mat("DR_wall_side", tex="plastered_wall", scale=.9, streaks=.35, base_dirt=.45, dust=.3)
M_ROOF = plaster_mat("DR_roof", tex="smooth_concrete_floor", scale=.25, rough=(.85, .98), streaks=.0, base_dirt=.0, dust=.5)
M_CAP = plaster_mat("DR_cap", scale=1.1, streaks=.3, dust=.4)
M_SILL = plain("DR_sill", "#d8d2c6", .6)
M_FRAME = plain("DR_frame", None, .4, var=["#f2f1ed", "#f2f1ed", "#e9e6df", "#8a8f93", "#5c4a3b", "#f2f1ed"])
M_GLASS = glass_mat("DR_glass")
M_GLASS_A = glass_mat("DR_glass_alpha", .45)
M_ROLL = plain("DR_roller", None, .45, var=["#ecebe6", "#e2ddd2", "#d9d4c8", "#c9c3b7", "#a8a49c", "#ecebe6", "#ddd6c6"])
M_LOUV = plain("DR_louvres", None, .55, var=["#4f6b4a", "#6b4a32", "#5b6b78", "#ede9e0", "#7a5a3a", "#3f5a5f", "#8b6a4c"])
M_METAL = plain("DR_railing", None, .45, .0, var=["#2a2b2c", "#3a3d40", "#e7e5df", "#4a3d33", "#2a2b2c"])
M_ALU = plain("DR_alu", "#c9cacb", .35, .8)
M_CURT = plain("DR_curtain", None, .9, var=["#f3efe6", "#e9e2d2", "#d8cdb8", "#eae7e1", "#c9b9a0", "#f6f4ef", "#b9a58a"])
M_SHOPSH = shutter_tex_mat("DR_shopshutter", ["#9ea3a6", "#7f8b84", "#8c9aa3", "#a7a39a", "#6f7b86"])
M_SIGN = plain("DR_sign", None, .35, var=["#c0392b", "#1f5f8b", "#f2f0ea", "#2e7d32", "#f0b429", "#3b3c3f", "#8e44ad", "#d35400"])
M_SHOPIN = emissive("DR_shop_in", "#ffe2b8", 2.2)
M_SHOPWALL = plain("DR_shop_wall", "#d8d0c2", .8)
M_DOOR = plain("DR_door", None, .45, .3, var=["#3b2f28", "#2d3033", "#5a4636", "#4a4f55"])
M_AC = plain("DR_ac", "#ecebe7", .45)
M_DARK = plain("DR_dark", "#1d1e1f", .6)
M_TANK = plain("DR_tank", None, .5, var=["#ecebe6", "#2f5f8f", "#1f1f20", "#e0dcd0", "#3c7fb0", "#ecebe6"])
M_DISH = plain("DR_dish", "#e4e4e2", .4, .2)
M_CLOTH = plain("DR_cloth", None, .85, var=["#c0392b", "#f2f0ea", "#2c6fbb", "#f0b429", "#2e7d32", "#e5e0d8", "#8e44ad", "#1f1f20", "#e67e22"])
M_BALC = M_CAP

# ------------------------------------------------------------------ modules (menuiseries, objets de façade)
MODCOL = bpy.data.collections.new("DR_MODULES"); sc.collection.children.link(MODCOL)
def mk(name, mats):
    me = bpy.data.meshes.new(name)
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); MODCOL.objects.link(ob)
    return ob, bmesh.new()
def fin(ob, bm):
    bm.normal_update(); bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = False
def box(bm, x0, x1, y0, y1, z0, z1, mi):
    M_ = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((max(x1 - x0, 1e-4), max(y1 - y0, 1e-4), max(z1 - z0, 1e-4), 1))
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=M_)
    for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = mi
def cyl(bm, r, h, M_, mi, seg=16, r2=None):
    out = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=M_)
    for f in {f for v in out["verts"] for f in v.link_faces}: f.material_index = mi

# Convention : x le long du mur, y = profondeur DANS le mur (y < 0 = dehors), z = 0 au bas de l'ouverture.
W_W, W_H = 1.2, 1.4        # fenêtre
D_W, D_H = 1.0, 2.2        # porte-fenêtre de balcon
S_W, S_H = 3.0, 3.0        # commerce
E_W, E_H = 1.2, 2.4        # entrée d'immeuble
REV = .22                  # profondeur d'embrasure

def window_frame(bm, w, h, glass_y=.14, mull=True, mi_f=0, mi_g=1):
    t = .055
    box(bm, -w / 2, w / 2, glass_y - .03, glass_y + .03, 0, t, mi_f); box(bm, -w / 2, w / 2, glass_y - .03, glass_y + .03, h - t, h, mi_f)
    box(bm, -w / 2, -w / 2 + t, glass_y - .03, glass_y + .03, 0, h, mi_f); box(bm, w / 2 - t, w / 2, glass_y - .03, glass_y + .03, 0, h, mi_f)
    if mull: box(bm, -t / 2, t / 2, glass_y - .03, glass_y + .03, 0, h, mi_f)
    box(bm, -w / 2 + t, w / 2 - t, glass_y, glass_y + .006, t, h - t, mi_g)
def sill(bm, w, mi):
    box(bm, -w / 2 - .07, w / 2 + .07, -.055, REV, -.045, 0, mi)
def roller(bm, w, h, frac, mi):
    # lames horizontales du volet roulant, descendues de frac × h
    y = .035; top = h; bot = h - frac * h
    n = max(1, int((top - bot) / .045))
    for k in range(n):
        z1 = top - k * .045; box(bm, -w / 2 + .01, w / 2 - .01, y, y + .012, z1 - .041, z1, mi)
    if frac > .02: box(bm, -w / 2 + .01, w / 2 - .01, y - .01, y + .03, bot - .02, bot + .02, mi)   # lame finale
def louvres(bm, x0, x1, h, y, mi, slat=.075):
    box(bm, x0, x0 + .05, y - .015, y + .015, 0, h, mi); box(bm, x1 - .05, x1, y - .015, y + .015, 0, h, mi)
    box(bm, x0, x1, y - .015, y + .015, 0, .06, mi); box(bm, x0, x1, y - .015, y + .015, h - .06, h, mi)
    box(bm, x0, x1, y - .015, y + .015, h * .5 - .03, h * .5 + .03, mi)
    z = .08
    while z < h - .08:
        box(bm, x0 + .05, x1 - .05, y - .012, y + .012, z, z + slat * .7, mi); z += slat
def railing(bm, x0, x1, y0, y1, h, mi, step=.12):
    box(bm, x0, x1, y0 - .02, y0 + .02, h - .04, h, mi)
    box(bm, x0 - .02, x0 + .02, y0, y1, h - .04, h, mi); box(bm, x1 - .02, x1 + .02, y0, y1, h - .04, h, mi)
    x = x0
    while x <= x1 + 1e-6:
        box(bm, x - .009, x + .009, y0 - .009, y0 + .009, 0, h, mi); x += step
    for xx in (x0, x1):
        y = y0 + step
        while y < y1:
            box(bm, xx - .009, xx + .009, y - .009, y + .009, 0, h, mi); y += step

MODS = []   # (nom, fonction de construction)
def module(fn):
    MODS.append(fn); return fn

@module
def m_roll_closed():
    ob, bm = mk("m00_roll_closed", [M_FRAME, M_GLASS, M_ROLL, M_SILL])
    window_frame(bm, W_W, W_H); roller(bm, W_W, W_H, 1.0, 2); sill(bm, W_W, 3); return ob, bm
@module
def m_roll_half():
    ob, bm = mk("m01_roll_half", [M_FRAME, M_GLASS, M_ROLL, M_SILL, M_CURT])
    window_frame(bm, W_W, W_H); roller(bm, W_W, W_H, .55, 2); sill(bm, W_W, 3)
    box(bm, -W_W / 2, W_W / 2, .2, .21, 0, W_H, 4); return ob, bm
@module
def m_roll_up():
    ob, bm = mk("m02_roll_up", [M_FRAME, M_GLASS_A, M_ROLL, M_SILL, M_CURT])
    window_frame(bm, W_W, W_H); roller(bm, W_W, W_H, .1, 2); sill(bm, W_W, 3)
    box(bm, -W_W / 2, -.1, .2, .21, 0, W_H, 4); box(bm, .25, W_W / 2, .2, .21, 0, W_H, 4); box(bm, -W_W / 2, W_W / 2, .5, .51, 0, W_H, 4)
    return ob, bm
@module
def m_louvre_closed():
    ob, bm = mk("m03_louvre_closed", [M_FRAME, M_GLASS, M_LOUV, M_SILL])
    window_frame(bm, W_W, W_H); louvres(bm, -W_W / 2, 0, W_H, .03, 2); louvres(bm, 0, W_W / 2, W_H, .03, 2); sill(bm, W_W, 3); return ob, bm
@module
def m_louvre_open():
    ob, bm = mk("m04_louvre_open", [M_FRAME, M_GLASS_A, M_LOUV, M_SILL, M_CURT])
    window_frame(bm, W_W, W_H); sill(bm, W_W, 3)
    louvres(bm, -W_W - .02, -W_W / 2 - .02, W_H, -.03, 2); louvres(bm, W_W / 2 + .02, W_W + .02, W_H, -.03, 2)
    box(bm, -W_W / 2, W_W / 2, .45, .46, 0, W_H, 4); return ob, bm
@module
def m_grille():
    ob, bm = mk("m05_grille", [M_FRAME, M_GLASS, M_ROLL, M_SILL, M_METAL])
    window_frame(bm, W_W, W_H); roller(bm, W_W, W_H, .8, 2); sill(bm, W_W, 3)
    x = -W_W / 2 + .06
    while x < W_W / 2 - .03:
        box(bm, x - .009, x + .009, -.03, -.012, 0, W_H, 4); x += .12
    for z in (.05, W_H / 2, W_H - .05): box(bm, -W_W / 2, W_W / 2, -.035, -.012, z - .012, z + .012, 4)
    return ob, bm
@module
def m_balcony():
    ob, bm = mk("m06_balcony", [M_FRAME, M_GLASS, M_ROLL, M_BALC, M_METAL])
    window_frame(bm, D_W, D_H, mull=False); roller(bm, D_W, D_H, .35, 2)
    box(bm, -1.35, 1.35, -1.15, 0, -.2, 0, 3)                      # dalle
    box(bm, -1.35, 1.35, -1.15, -1.1, -.32, -.2, 3)                # nez de dalle
    railing(bm, -1.3, 1.3, -1.12, -.02, 1.0, 4); return ob, bm
@module
def m_balcony_wall():
    ob, bm = mk("m07_balcony_wall", [M_FRAME, M_GLASS, M_ROLL, M_BALC, M_METAL])
    window_frame(bm, D_W, D_H, mull=False); roller(bm, D_W, D_H, .6, 2)
    box(bm, -1.35, 1.35, -1.15, 0, -.2, 0, 3)
    box(bm, -1.35, 1.35, -1.15, -1.03, 0, .95, 3); box(bm, -1.35, -1.23, -1.15, 0, 0, .95, 3); box(bm, 1.23, 1.35, -1.15, 0, 0, .95, 3)
    box(bm, -1.37, 1.37, -1.17, -1.01, .95, 1.0, 3); return ob, bm
@module
def m_balcony_closed():
    ob, bm = mk("m08_balcony_closed", [M_ALU, M_GLASS, M_BALC, M_CURT])
    box(bm, -1.35, 1.35, -1.15, 0, -.2, 0, 2)
    box(bm, -1.35, 1.35, -1.15, -1.03, 0, .9, 2)
    h = 2.75
    for x in (-1.33, -.66, 0, .66, 1.31): box(bm, x - .025, x + .025, -1.1, -1.05, .9, h, 0)
    box(bm, -1.35, 1.35, -1.12, -1.03, h - .05, h, 0); box(bm, -1.35, 1.35, -1.12, -1.03, .9, .95, 0)
    box(bm, -1.3, 1.3, -1.08, -1.075, .95, h - .05, 1)
    for x in (-1.33, 1.31): box(bm, x - .02, x + .02, -1.08, 0, .9, h, 0)
    box(bm, -1.32, -1.31, -1.05, -.02, .95, h - .05, 1); box(bm, 1.31, 1.32, -1.05, -.02, .95, h - .05, 1)
    box(bm, -1.35, 1.35, -1.15, 0, h, h + .12, 2)
    box(bm, -1.2, -.3, -.9, -.89, .95, h - .1, 3); return ob, bm
@module
def m_shop_closed():
    ob, bm = mk("m09_shop_closed", [M_SHOPSH, M_METAL, M_SIGN, M_DARK])
    box(bm, -S_W / 2, S_W / 2, .05, .07, 0, S_H - .3, 0)
    box(bm, -S_W / 2 - .02, S_W / 2 + .02, -.12, .1, S_H - .32, S_H, 1)
    box(bm, -S_W / 2 - .15, S_W / 2 + .15, -.1, 0, S_H + .12, S_H + .72, 2)
    box(bm, -S_W / 2, -S_W / 2 + .05, -.02, .1, 0, S_H - .3, 1); box(bm, S_W / 2 - .05, S_W / 2, -.02, .1, 0, S_H - .3, 1)
    return ob, bm
@module
def m_shop_open():
    ob, bm = mk("m10_shop_open", [M_ALU, M_GLASS_A, M_SIGN, M_SHOPIN, M_SHOPWALL, M_SHOPSH])
    box(bm, -S_W / 2, S_W / 2, .1, .16, 0, .08, 0); box(bm, -S_W / 2, S_W / 2, .1, .16, S_H - .4, S_H - .32, 0)
    for x in (-S_W / 2, -.5, .5, S_W / 2): box(bm, x - .03, x + .03, .1, .16, 0, S_H - .32, 0)
    box(bm, -S_W / 2 + .03, S_W / 2 - .03, .13, .135, .08, S_H - .4, 1)
    box(bm, -S_W / 2, S_W / 2, 3.2, 3.3, 0, S_H, 3)                    # fond éclairé
    box(bm, -S_W / 2, S_W / 2, .2, 3.2, -.01, 0, 4)                    # sol
    for k in range(3): box(bm, -S_W / 2 + .1, S_W / 2 - .1, 2.6, 3.1, .5 + k * .7, .55 + k * .7, 4)
    box(bm, -S_W / 2, S_W / 2, .2, 3.2, S_H - .02, S_H, 4)
    box(bm, -S_W / 2 + .02, S_W / 2 - .02, .05, .07, S_H - .65, S_H - .32, 5)
    box(bm, -S_W / 2 - .15, S_W / 2 + .15, -.1, 0, S_H + .12, S_H + .72, 2)
    return ob, bm
@module
def m_entrance():
    ob, bm = mk("m11_entrance", [M_DOOR, M_GLASS, M_CAP, M_METAL])
    box(bm, -E_W / 2, E_W / 2, .08, .12, 0, E_H, 0)
    box(bm, -E_W / 2 + .15, -.05, .07, .075, 1.2, E_H - .2, 1); box(bm, .05, E_W / 2 - .15, .07, .075, 1.2, E_H - .2, 1)
    box(bm, -E_W / 2 + .12, E_W / 2 - .12, .04, .07, 1.15, E_H - .15, 3)
    box(bm, -1.1, 1.1, -.9, 0, E_H + .25, E_H + .38, 2); return ob, bm
@module
def m_ac():
    ob, bm = mk("m12_ac", [M_AC, M_DARK, M_METAL])
    box(bm, -.4, .4, -.32, -.02, 0, .56, 0)
    cyl(bm, .19, .02, Matrix.Translation((-.08, -.325, .28)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 1, 20)
    box(bm, -.38, .38, -.25, -.02, -.05, 0, 2)
    for x in (-.32, .32): box(bm, x - .015, x + .015, -.28, 0, -.08, 0, 2)
    return ob, bm
@module
def m_laundry():
    ob, bm = mk("m13_laundry", [M_METAL, M_CLOTH])
    for x in (-1.1, 1.1): box(bm, x - .01, x + .01, -1.25, -1.0, .9, 1.25, 0)
    for k, y in enumerate((-1.22, -1.14)):
        box(bm, -1.1, 1.1, y - .004, y + .004, 1.22, 1.23, 0)
        x = -1.0
        while x < .95:
            w = rnd.uniform(.25, .55); hh = rnd.uniform(.35, .8)
            if rnd.random() < .8: box(bm, x, min(x + w, 1.05), y - .006, y + .006, 1.22 - hh, 1.22, 1)
            x += w + rnd.uniform(.03, .15)
    return ob, bm
@module
def m_dish():
    ob, bm = mk("m14_dish", [M_DISH, M_METAL])
    box(bm, -.02, .02, -.02, .02, 0, 1.1, 1)
    cyl(bm, .38, .1, Matrix.Translation((0, -.12, 1.2)) @ Matrix.Rotation(math.radians(70), 4, "X"), 0, 24, r2=.08)
    box(bm, -.012, .012, -.5, -.12, 1.15, 1.18, 1); return ob, bm
@module
def m_tank_v():
    ob, bm = mk("m15_tank_v", [M_TANK, M_METAL])
    cyl(bm, .62, 1.35, Matrix.Translation((0, 0, .72)), 0, 28); cyl(bm, .3, .12, Matrix.Translation((0, 0, 1.45)), 0, 20)
    box(bm, -.7, .7, -.7, .7, 0, .05, 1); return ob, bm
@module
def m_tank_h():
    ob, bm = mk("m16_tank_h", [M_TANK, M_METAL])
    cyl(bm, .55, 1.9, Matrix.Translation((0, 0, .75)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), 0, 28)
    for x in (-.6, .6): box(bm, x - .05, x + .05, -.45, .45, 0, .3, 1)
    return ob, bm
@module
def m_antenna():
    ob, bm = mk("m17_antenna", [M_METAL])
    box(bm, -.02, .02, -.02, .02, 0, 3.2, 0)
    for z in (2.2, 2.6, 3.0): box(bm, -.6, .6, -.01, .01, z, z + .02, 0)
    return ob, bm
@module
def m_roof_laundry():
    ob, bm = mk("m18_roof_laundry", [M_METAL, M_CLOTH])
    for x in (-2.2, 2.2): box(bm, x - .03, x + .03, -.03, .03, 0, 1.8, 0)
    for y in (-.3, .3):
        box(bm, -2.2, 2.2, y - .004, y + .004, 1.75, 1.76, 0)
        x = -2.0
        while x < 2.0:
            w = rnd.uniform(.3, .7); hh = rnd.uniform(.4, 1.0)
            if rnd.random() < .75: box(bm, x, min(x + w, 2.1), y - .006, y + .006, 1.75 - hh, 1.75, 1)
            x += w + rnd.uniform(.05, .2)
    return ob, bm

for fn in MODS:
    ob, bm = fn(); fin(ob, bm)
MODCOL.hide_render = False
lc = bpy.context.view_layer.layer_collection.children.get(MODCOL.name)
if lc: lc.exclude = True
MI = {fn.__name__[2:]: i for i, fn in enumerate(MODS)}

# ------------------------------------------------------------------ instancieur geometry nodes
def instancer_group(name, coll):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd = ng.nodes; lk = ng.links
    gi = nd.new("NodeGroupInput"); go = nd.new("NodeGroupOutput")
    ci = nd.new("GeometryNodeCollectionInfo"); ci.transform_space = "ORIGINAL"
    ci.inputs["Collection"].default_value = coll; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    io = nd.new("GeometryNodeInstanceOnPoints"); io.inputs["Pick Instance"].default_value = True
    a_mi = nd.new("GeometryNodeInputNamedAttribute"); a_mi.data_type = "INT"; a_mi.inputs["Name"].default_value = "mi"
    a_rz = nd.new("GeometryNodeInputNamedAttribute"); a_rz.data_type = "FLOAT"; a_rz.inputs["Name"].default_value = "rz"
    a_sc = nd.new("GeometryNodeInputNamedAttribute"); a_sc.data_type = "FLOAT"; a_sc.inputs["Name"].default_value = "sc"
    cb = nd.new("ShaderNodeCombineXYZ"); e2r = nd.new("FunctionNodeEulerToRotation")
    cs = nd.new("ShaderNodeCombineXYZ")
    lk.new(gi.outputs[0], io.inputs["Points"]); lk.new(ci.outputs[0], io.inputs["Instance"])
    lk.new(a_mi.outputs["Attribute"], io.inputs["Instance Index"])
    lk.new(a_rz.outputs["Attribute"], cb.inputs["Z"]); lk.new(cb.outputs[0], e2r.inputs[0]); lk.new(e2r.outputs[0], io.inputs["Rotation"])
    for k in ("X", "Y", "Z"): lk.new(a_sc.outputs["Attribute"], cs.inputs[k])
    lk.new(cs.outputs[0], io.inputs["Scale"])
    lk.new(io.outputs["Instances"], go.inputs[0])
    return ng

def points_object(name, pts, coll, parent_coll):
    """pts : liste de (x, y, z, mi, rz, var, sc)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts)); me.vertices.foreach_set("co", [c for p in pts for c in p[:3]])
    for an, ty, idx in (("mi", "INT", 3), ("rz", "FLOAT", 4), ("var", "FLOAT", 5), ("sc", "FLOAT", 6)):
        at = me.attributes.new(an, ty, "POINT"); at.data.foreach_set("value", [p[idx] for p in pts])
    ob = bpy.data.objects.new(name, me); parent_coll.objects.link(ob)
    md = ob.modifiers.new("instances", "NODES"); md.node_group = instancer_group(name + "_GN", coll)
    return ob

# ------------------------------------------------------------------ bâtiments : empreintes
def clean(poly):
    p = [tuple(map(float, q)) for q in poly]
    if len(p) > 2 and math.dist(p[0], p[-1]) < .05: p = p[:-1]
    out = []
    for q in p:
        if not out or math.dist(out[-1], q) > .35: out.append(q)
    if len(out) > 2 and math.dist(out[0], out[-1]) < .35: out.pop()
    if len(out) < 3: return None
    a = sum(out[i - 1][0] * out[i][1] - out[i][0] * out[i - 1][1] for i in range(len(out))) / 2
    if abs(a) < 25: return None
    if a < 0: out.reverse()
    return out
def centroid(p): return (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p))
def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i - 1]; x2, y2 = poly[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
NEAR = lambda x, y: -36 < x < 35 and -28 < y < 40     # parcelle + mitoyens : déjà modélisés par build_scene

B = []   # (poly, hauteur, kind)
q = json.load(open(A.quartier, encoding="utf-8"))
for b in q["buildings"]:
    p = clean([(x, -z) for x, z in b["p"]])
    if not p: continue
    c = centroid(p)
    if NEAR(*c) or math.hypot(*c) > A.radius: continue
    B.append((p, float(b.get("h", 13.4)), "osm"))
cb = json.load(open(A.city, encoding="utf-8"))
for e in cb["elements"]:
    g = e.get("geometry") or []
    if len(g) < 4: continue
    p = clean([g2l(pt["lat"], pt["lon"]) for pt in g])
    if not p: continue
    c = centroid(p); d = math.hypot(*c)
    if d < 440 or d > A.radius: continue
    t = e.get("tags", {})
    if "height" in t:
        try: h = float(str(t["height"]).split()[0])
        except ValueError: h = 0
    elif "building:levels" in t:
        try: h = 4.0 + float(t["building:levels"]) * 3.06
        except ValueError: h = 0
    else: h = 0
    if not h: h = 4.0 + rnd.choice([2, 3, 3, 4, 4, 5, 5, 6, 7]) * 3.06
    B.append((p, h, "city"))
# front bâti du boulevard (comme add_frontage.py, même tirage) et mitoyens
fr = random.Random(11)
for side in (-1, 1):
    x = -19.6 if side < 0 else 18.6
    while abs(x) < 110:
        w = fr.uniform(9, 17); h = fr.choice([10.2, 13.4, 13.4, 16.6, 16.6, 19.8, 23.0])
        a_, b_ = (x - w, x) if side < 0 else (x, x + w)
        y0, y1 = fr.uniform(-.2, .4), fr.uniform(14, 22); fr.randrange(6)
        B.append(([(a_, y0), (b_, y0), (b_, y1), (a_, y1)], h, "front"))
        x = a_ - .05 if side < 0 else b_ + .05
for x0 in list(range(-130, -45, 14)) + list(range(26, 130, 14)):
    h = fr.choice([13.4, 16.6, 19.8, 23.0]); fr.randrange(6)
    B.append(([(x0, -38), (x0 + 13.6, -38), (x0 + 13.6, -18), (x0, -18)], h, "front"))
# blocs du front bâti qui chevauchent un vrai bâtiment OSM : retirés
osm_polys = [p for p, h, k in B if k == "osm"]
B = [b for b in B if b[2] != "front" or not any(inside(centroid(b[0]), op) or inside(centroid(op), b[0]) for op in osm_polys)]
for (p0, p1, p2, p3, top) in mito:
    B.append(([p0, p1, p2, p3], top, "mito"))

# ------------------------------------------------------------------ îlots : fronts bâtis continus le long des rues
# OSM est lacunaire à Haï Seddikia : on reconstitue le tissu oranais (immeubles R+3 à R+7 à l'alignement, mitoyens)
# des deux côtés de chaque rue, sans empiéter sur la chaussée, le trottoir ni les bâtiments existants.
import numpy as np
CELL = 2.0; RR = A.radius; NC = int(2 * RR / CELL) + 1
occ = np.zeros((NC, NC), bool)
def ij(x, y): return int((x + RR) / CELL), int((y + RR) / CELL)
def fill_poly(p, grow=0.0):
    xs = [q_[0] for q_ in p]; ys = [q_[1] for q_ in p]
    i0, j0 = ij(min(xs) - grow, min(ys) - grow); i1, j1 = ij(max(xs) + grow, max(ys) + grow)
    for i in range(max(i0, 0), min(i1 + 1, NC)):
        for j in range(max(j0, 0), min(j1 + 1, NC)):
            if inside((i * CELL - RR + 1, j * CELL - RR + 1), p): occ[i, j] = True
for p_, h_, k_ in B: fill_poly(p_)
WID_ = {"trunk": 16, "primary": 15, "primary_link": 8, "secondary": 12, "secondary_link": 7, "tertiary": 10, "trunk_link": 8,
        "residential": 7.5, "unclassified": 7, "service": 4.5, "living_street": 5, "pedestrian": 6}
SIDE_ = {"trunk": 3.5, "primary": 3.5, "secondary": 3.0, "tertiary": 2.6, "residential": 2.2, "unclassified": 2.0}
roads_ = json.load(open(A.roads, encoding="utf-8"))
RL = []
for e in roads_["elements"]:
    t = e.get("tags", {}); hw = t.get("highway")
    if hw not in WID_: continue
    pts = [g2l(p_["lat"], p_["lon"]) for p_ in e.get("geometry", [])]
    if len(pts) < 2 or min(math.hypot(*p_) for p_ in pts) > RR: continue
    try: w = float(t.get("width", WID_[hw]))
    except ValueError: w = WID_[hw]
    half = w / 2 + SIDE_.get(hw, 1.2)
    RL.append((pts, half, hw))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):           # chaussée + trottoir : interdits
        Lg = math.hypot(x1 - x0, y1 - y0)
        for k in range(int(Lg / 1.0) + 1):
            x = x0 + (x1 - x0) * k / max(Lg, 1); y = y0 + (y1 - y0) * k / max(Lg, 1)
            i0, j0 = ij(x - half, y - half); i1, j1 = ij(x + half, y + half)
            for i in range(max(i0, 0), min(i1 + 1, NC)):
                for j in range(max(j0, 0), min(j1 + 1, NC)):
                    if math.hypot(i * CELL - RR + 1 - x, j * CELL - RR + 1 - y) < half: occ[i, j] = True
TZ_ = np.load(os.path.join(os.path.dirname(A.geo), "terrain_z.npy")); TG_ = geo["terrain"]
def tz_(x, y):
    j = int(round((x - TG_["x0"]) / (TG_["x1"] - TG_["x0"]) * (TZ_.shape[1] - 1))); i = int(round((y - TG_["y0"]) / (TG_["y1"] - TG_["y0"]) * (TZ_.shape[0] - 1)))
    return float(TZ_[i, j])
def on_plateau(poly): return all(abs(tz_(*q_)) < .5 for q_ in poly + [centroid(poly)])   # sur le plateau recalé à la cote des rues
B = [b_ for b_ in B if b_[2] != "city" or on_plateau(b_[0])]   # bâtiments OSM hors plateau (pentes du port) : retirés
HERO_KEEP_ = lambda x, y: -45 < x < 26 and -80 < y < -15   # entre la caméra finale et la façade
ir = random.Random(77); n_inf = 0
def free(poly):
    xs = [q_[0] for q_ in poly]; ys = [q_[1] for q_ in poly]
    i0, j0 = ij(min(xs), min(ys)); i1, j1 = ij(max(xs), max(ys))
    if i0 < 0 or j0 < 0 or i1 >= NC or j1 >= NC: return False
    cnt = tot = 0
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            c_ = (i * CELL - RR + 1, j * CELL - RR + 1)
            if inside(c_, poly):
                tot += 1; cnt += occ[i, j]
    return tot > 0 and cnt / tot < .08
for pts, half, hw in RL:
    big = hw in ("primary", "secondary", "trunk")
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        Lg = math.hypot(x1 - x0, y1 - y0)
        if Lg < 10: continue
        ux, uy = (x1 - x0) / Lg, (y1 - y0) / Lg; nx, ny = -uy, ux
        for side in (-1, 1):
            s0 = ir.uniform(0, 3)
            while s0 < Lg - 6:
                wdt = min(ir.uniform(8, 16), Lg - s0)
                dep = ir.uniform(11, 17)
                o = half + .1
                a0 = (x0 + ux * s0 + side * nx * o, y0 + uy * s0 + side * ny * o)
                a1 = (a0[0] + ux * wdt, a0[1] + uy * wdt)
                a2 = (a1[0] + side * nx * dep, a1[1] + side * ny * dep)
                a3 = (a0[0] + side * nx * dep, a0[1] + side * ny * dep)
                poly = [a0, a1, a2, a3]
                cx, cy = centroid(poly)
                if math.hypot(cx, cy) < RR - 20 and not NEAR(cx, cy) and not HERO_KEEP_(cx, cy) and on_plateau(poly) and free(poly):
                    lv = ir.choice([3, 4, 4, 5, 5, 5, 6, 6, 7] if big else [2, 3, 3, 4, 4, 5, 5, 6])
                    if side < 0: poly = [a0, a3, a2, a1]
                    poly = clean(poly)
                    if poly:
                        B.append((poly, 4.0 + lv * 3.06, "infill")); fill_poly(poly); n_inf += 1
                s0 += wdt + (ir.uniform(0, .3) if ir.random() < .85 else ir.uniform(4, 12))
# intérieurs d'îlots vides (rues manquantes dans OSM) : immeubles sur cour, quelques places laissées libres
for gx in np.arange(-RR + 10, RR - 10, 15.0):
    for gy in np.arange(-RR + 10, RR - 10, 15.0):
        cx, cy = gx + ir.uniform(-2, 2), gy + ir.uniform(-2, 2)
        if math.hypot(cx, cy) > RR - 25 or NEAR(cx, cy) or HERO_KEEP_(cx, cy) or ir.random() < .1: continue
        w_, d_ = ir.uniform(10, 15), ir.uniform(10, 15)
        poly = [(cx, cy), (cx + w_, cy), (cx + w_, cy + d_), (cx, cy + d_)]
        if on_plateau(poly) and free(poly):
            poly = clean(poly)
            if poly:
                B.append((poly, 4.0 + ir.choice([2, 3, 3, 4, 4, 5, 5, 6]) * 3.06, "infill")); fill_poly(poly); n_inf += 1
print("infill", n_inf)

# index spatial des empreintes (murs mitoyens = aveugles)
GRID = {}
for i, (p, h, k) in enumerate(B):
    xs = [q_[0] for q_ in p]; ys = [q_[1] for q_ in p]
    for gx in range(int(min(xs) // 20), int(max(xs) // 20) + 1):
        for gy in range(int(min(ys) // 20), int(max(ys) // 20) + 1):
            GRID.setdefault((gx, gy), []).append(i)
def blocked(pt, me_i):
    for j in GRID.get((int(pt[0] // 20), int(pt[1] // 20)), []):
        if j != me_i and inside(pt, B[j][0]): return True
    return False

# rues (pour savoir quelles façades sont sur rue : commerces au RDC)
roads = json.load(open(A.roads, encoding="utf-8"))
RSEG = {}
for e in roads["elements"]:
    hw = e.get("tags", {}).get("highway")
    if hw not in ("primary", "secondary", "tertiary", "trunk", "primary_link", "secondary_link", "residential", "unclassified"): continue
    pts = [g2l(p["lat"], p["lon"]) for p in e.get("geometry", [])]
    for a_, b_ in zip(pts, pts[1:]):
        for t in (0, .5, 1):
            x = a_[0] + (b_[0] - a_[0]) * t; y = a_[1] + (b_[1] - a_[1]) * t
            RSEG.setdefault((int(x // 25), int(y // 25)), []).append((a_, b_, hw))
def near_road(pt, dist=16):
    best = None
    for gx in range(int(pt[0] // 25) - 1, int(pt[0] // 25) + 2):
        for gy in range(int(pt[1] // 25) - 1, int(pt[1] // 25) + 2):
            for a_, b_, hw in RSEG.get((gx, gy), []):
                ax, ay = a_; bx, by = b_; dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy or 1
                t = max(0, min(1, ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / l2))
                d = math.hypot(pt[0] - ax - t * dx, pt[1] - ay - t * dy)
                if d < dist and (best is None or d < best[0]): best = (d, hw)
    return best

# ------------------------------------------------------------------ génération des murs percés
WALLS = bmesh.new()
tint_l = WALLS.faces.layers.float_color.new("tint")
mod_pts, roof_pts = [], []
GF_SHOP, GF, FL = 4.0, 3.3, 3.06

def quad(p, desired, mi, tint):
    a, b_, c, d = p
    nrm = (b_ - a).cross(d - a)
    vs = [WALLS.verts.new(v) for v in (p if nrm.dot(desired) >= 0 else (d, c, b_, a))]
    f = WALLS.faces.new(vs); f.material_index = mi; f[tint_l] = tint
    return f

def wall(A_, B_, z0, z1, kind_rows, tint, mi, blank):
    """Mur de A_ à B_ (vecteurs 2D), lignes (zb, zt, ouvertures[(c, w, sill, h, depth)])."""
    t = (B_ - A_); Lw = t.length; t.normalize()
    n = Vector((t.y, -t.x, 0)); up = Vector((0, 0, 1))
    P = lambda s, z, d=0.0: Vector((A_.x, A_.y, 0)) + Vector((t.x, t.y, 0)) * s + up * z - n * d
    if blank:
        quad([P(0, z0), P(Lw, z0), P(Lw, z1), P(0, z1)], n, mi, tint); return
    for (zb, zt, ops) in kind_rows:
        ops = sorted(ops); s_prev = 0.0
        for (c, w, si, h, dep) in ops:
            s0, s1 = c - w / 2, c + w / 2; za, zc = zb + si, min(zb + si + h, zt - .2)
            if s0 > s_prev + 1e-3: quad([P(s_prev, zb), P(s0, zb), P(s0, zt), P(s_prev, zt)], n, mi, tint)
            if za > zb + 1e-3: quad([P(s0, zb), P(s1, zb), P(s1, za), P(s0, za)], n, mi, tint)
            quad([P(s0, zc), P(s1, zc), P(s1, zt), P(s0, zt)], n, mi, tint)
            # embrasures
            quad([P(s0, za), P(s0, za, dep), P(s0, zc, dep), P(s0, zc)], Vector((t.x, t.y, 0)), mi, tint)
            quad([P(s1, za), P(s1, zc), P(s1, zc, dep), P(s1, za, dep)], -Vector((t.x, t.y, 0)), mi, tint)
            quad([P(s0, zc), P(s0, zc, dep), P(s1, zc, dep), P(s1, zc)], -up, mi, tint)
            quad([P(s0, za), P(s1, za), P(s1, za, dep), P(s0, za, dep)], up, mi, tint)
            if dep >= .2: quad([P(s0, za, dep), P(s1, za, dep), P(s1, zc, dep), P(s0, zc, dep)], n, 5, tint)   # fond sombre
            s_prev = s1
        if Lw > s_prev + 1e-3: quad([P(s_prev, zb), P(Lw, zb), P(Lw, zt), P(s_prev, zt)], n, mi, tint)

def band(A_, B_, z, tint, out=.07, h=.2):
    t = (B_ - A_); Lw = t.length; t.normalize(); n = Vector((t.y, -t.x, 0))
    P = lambda s, zz, d: Vector((A_.x, A_.y, 0)) + Vector((t.x, t.y, 0)) * s + Vector((0, 0, zz)) + n * d
    quad([P(-out, z - h / 2, out), P(Lw + out, z - h / 2, out), P(Lw + out, z + h / 2, out), P(-out, z + h / 2, out)], n, 3, tint)
    quad([P(-out, z + h / 2, 0), P(-out, z + h / 2, out), P(Lw + out, z + h / 2, out), P(Lw + out, z + h / 2, 0)], Vector((0, 0, 1)), 3, tint)
    quad([P(-out, z - h / 2, 0), P(Lw + out, z - h / 2, 0), P(Lw + out, z - h / 2, out), P(-out, z - h / 2, out)], Vector((0, 0, -1)), 3, tint)

def inset(poly, d):
    out = []
    n_ = len(poly)
    for i in range(n_):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n_])
        e1 = (p1 - p0).normalized(); e2 = (p2 - p1).normalized()
        n1 = Vector((-e1.y, e1.x)); n2 = Vector((-e2.y, e2.x))
        m_ = n1 + n2; k = 1 + n1.dot(n2)
        out.append(p1 + m_ * (d / k) if k > .2 else p1 + n1 * d)
    return out

stats = {"buildings": 0, "openings": 0, "shops": 0, "balconies": 0}
for bi, (poly, H, kind) in enumerate(B):
    tint = rgba(rnd.choice(WALL_TINTS))
    dist = math.hypot(*centroid(poly))
    detail = dist < 480                         # au-delà : façades percées mais sans petits objets
    style = rnd.choices(["roll", "louvre", "modern"], [.55, .25, .2])[0]
    gf_shop_bld = rnd.random() < .75
    n_up = max(1, round((H - GF_SHOP) / FL))
    zs = [0.0, GF_SHOP] + [GF_SHOP + FL * k for k in range(1, n_up + 1)]
    top = zs[-1]; Hp = top + .95
    pv = [Vector(p) for p in poly]
    for i in range(len(pv)):
        A_, B_ = pv[i], pv[(i + 1) % len(pv)]
        Lw = (B_ - A_).length
        if Lw < .5: continue
        t = (B_ - A_).normalized(); n = Vector((t.y, -t.x))
        mid = (A_ + B_) / 2
        party = blocked(tuple(mid + n * 2.5), bi) or kind == "mito" and abs(n.y) < .5
        rd = near_road(tuple(mid + n * 4)) if not party else None
        if party or Lw < 2.4:
            wall(A_, B_, 0, Hp, [], tint, 4 if party else 0, True); continue
        nb = max(1, int((Lw - 1.0) / 3.25)); pitch = min(3.6, (Lw - 1.0) / nb)
        cs_ = [Lw / 2 + (k - (nb - 1) / 2) * pitch for k in range(nb)]
        balc_col = [rnd.random() < (.45 if style != "louvre" else .3) and pitch > 2.9 for _ in cs_]
        rows = []
        # RDC
        ops = []; shopfront = rd is not None and gf_shop_bld and pitch >= 3.3
        ent = rnd.randrange(nb) if rd is not None else -1
        for k, c in enumerate(cs_):
            if k == ent and not shopfront or (shopfront and k == ent and nb > 2):
                ops.append((c, E_W, 0.0, E_H, REV)); mod_pts.append((c, 0.0, "entrance", None)); continue
            if shopfront:
                ops.append((c, S_W, 0.0, S_H, .1)); mod_pts.append((c, 0.0, rnd.choice(["shop_closed", "shop_closed", "shop_open"]), None)); stats["shops"] += 1
            else:
                ops.append((c, W_W, 1.0, W_H, REV)); mod_pts.append((c, 1.0, "grille", None))
        rows.append((0.0, GF_SHOP, ops))
        for fl in range(n_up):
            zb = zs[1 + fl]; ops = []
            for k, c in enumerate(cs_):
                if balc_col[k]:
                    ops.append((c, D_W, 0.0, D_H, REV))
                    bk = rnd.choices(["balcony", "balcony_wall", "balcony_closed"], [.35, .35, .3] if style != "modern" else [.25, .2, .55])[0]
                    mod_pts.append((c, zb - zb, bk, zb)); stats["balconies"] += 1
                    if detail and bk != "balcony_closed" and rnd.random() < .3: mod_pts.append((c, 0.0, "laundry", zb))
                    if detail and rnd.random() < .3: mod_pts.append((c + .9, 0.05 + 1.25, "ac", zb))
                else:
                    ops.append((c, W_W, .95, W_H, REV))
                    if style == "louvre": mk_ = rnd.choices(["louvre_closed", "louvre_open", "roll_half"], [.45, .4, .15])[0]
                    elif style == "modern": mk_ = rnd.choices(["roll_up", "roll_half", "roll_closed"], [.5, .35, .15])[0]
                    else: mk_ = rnd.choices(["roll_closed", "roll_half", "roll_up", "louvre_open"], [.3, .35, .25, .1])[0]
                    mod_pts.append((c, .95, mk_, zb))
                    if detail and rnd.random() < .22: mod_pts.append((c + rnd.choice((-1, 1)) * (W_W / 2 + .55), .95 + .55, "ac", zb))
                stats["openings"] += 1
            rows.append((zb, zs[2 + fl] if fl + 1 < n_up else top, ops))
        # convertir les points de module de ce mur en coordonnées monde
        rz = math.atan2(n.y, n.x) + math.pi / 2
        WALL_MODS = [(A_.x + t.x * c, A_.y + t.y * c, (zb or 0.0) + zz, MI[mname], rz, rnd.random(), 1.0) for (c, zz, mname, zb) in mod_pts]
        mod_pts.clear()
        roof_pts.extend(WALL_MODS)
        wall(A_, B_, 0, Hp, rows + [(top, Hp, [])], tint, 0, False)
        if detail:
            for z in zs[2:]: band(A_, B_, z - .02, tint)
            band(A_, B_, top + .02, tint, .09, .26)
    # toit : dalle, acrotère, couvertine
    inner = inset(poly, .22)
    try:
        f = WALLS.faces.new([WALLS.verts.new((p.x, p.y, top)) for p in inner]); f.material_index = 1; f[tint_l] = tint
    except ValueError: pass
    for i in range(len(inner)):
        a_, b_ = inner[i], inner[(i + 1) % len(inner)]
        o0, o1 = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
        quad([Vector((b_.x, b_.y, top)), Vector((a_.x, a_.y, top)), Vector((a_.x, a_.y, Hp)), Vector((b_.x, b_.y, Hp))], Vector((0, 0, 0)) + (Vector(((a_ + b_) / 2 - (o0 + o1) / 2)).to_3d()), 3, tint)
        quad([Vector((o0.x, o0.y, Hp)), Vector((o1.x, o1.y, Hp)), Vector((b_.x, b_.y, Hp)), Vector((a_.x, a_.y, Hp))], Vector((0, 0, 1)), 3, tint)
    # objets de toit
    if detail:
        xs = [p[0] for p in inner]; ys = [p[1] for p in inner]
        def rp():
            for _ in range(30):
                pt = (rnd.uniform(min(xs) + 1, max(xs) - 1), rnd.uniform(min(ys) + 1, max(ys) - 1))
                if inside(pt, [tuple(p) for p in inner]): return pt
        c0 = rp()
        if c0:   # cage d'escalier
            cx, cy = c0; w2, d2 = 1.4, 1.9; ang = math.atan2(poly[1][1] - poly[0][1], poly[1][0] - poly[0][0])
            ca, sa = math.cos(ang), math.sin(ang)
            R = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
            cs4 = [R(-w2, -d2), R(w2, -d2), R(w2, d2), R(-w2, d2)]
            for i in range(4):
                a_, b_ = Vector(cs4[i]), Vector(cs4[(i + 1) % 4]); tt = (b_ - a_).normalized()
                quad([Vector((a_.x, a_.y, top)), Vector((b_.x, b_.y, top)), Vector((b_.x, b_.y, top + 2.6)), Vector((a_.x, a_.y, top + 2.6))], Vector((tt.y, -tt.x, 0)), 0, tint)
            f = WALLS.faces.new([WALLS.verts.new((p[0], p[1], top + 2.6)) for p in cs4]); f.material_index = 3; f[tint_l] = tint
        for _ in range(rnd.randint(1, 6)):
            pt = rp()
            if pt: roof_pts.append((pt[0], pt[1], top, MI[rnd.choice(["tank_v", "tank_v", "tank_h"])], rnd.uniform(0, 6.28), rnd.random(), rnd.uniform(.85, 1.1)))
        for _ in range(rnd.randint(0, 3)):
            pt = rp()
            if pt: roof_pts.append((pt[0], pt[1], top, MI["dish"], rnd.uniform(0, 6.28), rnd.random(), rnd.uniform(.9, 1.4)))
        if rnd.random() < .35:
            pt = rp()
            if pt: roof_pts.append((pt[0], pt[1], top, MI["antenna"], rnd.uniform(0, 6.28), 0, 1.0))
        if rnd.random() < .3:
            pt = rp()
            if pt: roof_pts.append((pt[0], pt[1], top, MI["roof_laundry"], rnd.uniform(0, 6.28), rnd.random(), 1.0))
    stats["buildings"] += 1

me = bpy.data.meshes.new("DR_buildings"); WALLS.to_mesh(me); WALLS.free()
for m in (M_WALL, M_ROOF, M_WALL, M_CAP, M_SIDE, M_DARK): me.materials.append(m)
CITY = bpy.data.collections.new("DR_CITY"); sc.collection.children.link(CITY)
bo = bpy.data.objects.new("DR_buildings", me); CITY.objects.link(bo)
po = points_object("DR_facade_items", roof_pts, MODCOL, CITY)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
stats.update(removed=len(removed), mitoyens=len(mito), faces=len(me.polygons), items=len(roof_pts))
print("@@JSON@@" + json.dumps(stats))
