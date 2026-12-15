"""Build the R+7 building (3 facade variants) from model.json exported by the web model — realistic v2.
Usage: run_in_blender.py build_scene.py -- --json model.json --save scene.blend
Plan coords: x 0..14.8 (left mitoyen -> right), y 0 (street facade) .. 13.84 (rear), h = height.
Blender: X = x - 7.4, Y = y, Z = h.  Street is -Y.
"""
import bpy, bmesh, json, math, sys, argparse, random

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--json"); ap.add_argument("--save")
A = ap.parse_args(argv)
TEX = "C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/"
MOD = "C:/Users/Adel/Desktop/immobillier/site/public/assets/models/"
rnd = random.Random(7)

for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 1.0
rec = json.load(open(A.json))

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1.0,)

def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)

def proj_coords(nt):
    """Planar coordinates in metres: (X,Z) on street/rear faces, (Y,Z) on sides, (X,Y) on top faces."""
    tc = N(nt, "ShaderNodeTexCoord"); geo = N(nt, "ShaderNodeNewGeometry")
    p = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Object"], p.inputs[0])
    n = N(nt, "ShaderNodeSeparateXYZ"); L(nt, geo.outputs["Normal"], n.inputs[0])
    def ab(s): m = N(nt, "ShaderNodeMath", operation="ABSOLUTE"); L(nt, s, m.inputs[0]); return m.outputs[0]
    ax, ay, az = ab(n.outputs[0]), ab(n.outputs[1]), ab(n.outputs[2])
    def comb(a, b): c = N(nt, "ShaderNodeCombineXYZ"); L(nt, a, c.inputs[0]); L(nt, b, c.inputs[1]); return c.outputs[0]
    front, side, top = comb(p.outputs[0], p.outputs[2]), comb(p.outputs[1], p.outputs[2]), comb(p.outputs[0], p.outputs[1])
    def gt(a, b): m = N(nt, "ShaderNodeMath", operation="GREATER_THAN"); L(nt, a, m.inputs[0]); L(nt, b, m.inputs[1]); return m.outputs[0]
    def mixv(f, a, b): m = N(nt, "ShaderNodeMix", data_type="VECTOR"); L(nt, f, m.inputs[0]); L(nt, a, m.inputs[4]); L(nt, b, m.inputs[5]); return m.outputs[1]
    mx = N(nt, "ShaderNodeMath", operation="MAXIMUM"); L(nt, ax, mx.inputs[0]); L(nt, ay, mx.inputs[1])
    return mixv(gt(az, mx.outputs[0]), mixv(gt(ax, ay), front, side), top)

IMGS = {}
def img(path, color=True):
    k = (path, color)
    if k not in IMGS:
        im = bpy.data.images.load(path, check_existing=True)
        if not color: im.colorspace_settings.name = "Non-Color"
        IMGS[k] = im
    return IMGS[k]

def new_mat(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    return m, nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

def textured(name, tint, tex, tile, rough=(.75, .95), bump=.25, tint_amt=1.0, joints=None, coat=0.0, gain=1.15, contrast=.35):
    """Poly Haven texture set in planar projection, tinted; roughness from the map; bump from albedo; optional slab joints."""
    m, nt, b = new_mat(name)
    uv = proj_coords(nt)
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1)
    L(nt, uv, mp.inputs["Vector"])
    d = N(nt, "ShaderNodeTexImage", image=img(TEX + tex + "/diff.jpg")); L(nt, mp.outputs[0], d.inputs[0])
    r = N(nt, "ShaderNodeTexImage", image=img(TEX + tex + "/rough.jpg", False)); L(nt, mp.outputs[0], r.inputs[0])
    bw = N(nt, "ShaderNodeRGBToBW"); L(nt, d.outputs["Color"], bw.inputs[0])
    lum = N(nt, "ShaderNodeMapRange"); L(nt, bw.outputs[0], lum.inputs["Value"])
    lum.inputs["From Min"].default_value = .2; lum.inputs["From Max"].default_value = .8
    lum.inputs["To Min"].default_value = gain * (1 - contrast / 2); lum.inputs["To Max"].default_value = gain * (1 + contrast / 2)
    tm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); tm.inputs[0].default_value = 1.0
    tm.inputs[6].default_value = tint; L(nt, lum.outputs["Result"], tm.inputs[7])
    col = N(nt, "ShaderNodeMix", data_type="RGBA"); col.inputs[0].default_value = tint_amt
    L(nt, d.outputs["Color"], col.inputs[6]); L(nt, tm.outputs[2], col.inputs[7])
    out_col = col.outputs[2]
    rr = N(nt, "ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough[0]; rr.inputs["To Max"].default_value = rough[1]
    L(nt, r.outputs["Color"], rr.inputs["Value"]); L(nt, rr.outputs["Result"], b.inputs["Roughness"])
    bp = N(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .004
    L(nt, bw.outputs[0], bp.inputs["Height"])
    if joints:
        w, h, mort = joints
        br = N(nt, "ShaderNodeTexBrick", offset=.5, squash=1.0)
        br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h
        br.inputs["Mortar Size"].default_value = mort; br.inputs["Mortar Smooth"].default_value = .15
        br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.93, .93, .93, 1); br.inputs["Mortar"].default_value = (.45, .45, .45, 1)
        L(nt, uv, br.inputs["Vector"])
        jm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); jm.inputs[0].default_value = 1.0
        L(nt, out_col, jm.inputs[6]); L(nt, br.outputs["Color"], jm.inputs[7]); out_col = jm.outputs[2]
        hb = N(nt, "ShaderNodeMath", operation="ADD"); L(nt, bw.outputs[0], hb.inputs[0]); L(nt, br.outputs["Fac"], hb.inputs[1])
        L(nt, hb.outputs[0], bp.inputs["Height"]); bp.inputs["Strength"].default_value = max(bump, .45)
    L(nt, out_col, b.inputs["Base Color"]); L(nt, bp.outputs["Normal"], b.inputs["Normal"])
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .25
    return m

def plain(name, col, rough=.5, metal=0.0, coat=0.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat
    return m

def glass_clear(name, tint="#e9f2f3"):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = srgb(tint); b.inputs["Roughness"].default_value = 0.0
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.52
    if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    return m

def fabric(name, hexc):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Roughness"].default_value = .85
    b.inputs["Transmission Weight"].default_value = .35
    if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = .3
    return m

def emissive(name, hexc, strength):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Emission Color"].default_value = srgb(hexc)
    b.inputs["Emission Strength"].default_value = strength
    return m

def leaf_mat(name, hexc):
    m, nt, b = new_mat(name)
    c = srgb(hexc)
    vo = N(nt, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 14.0
    L(nt, N(nt, "ShaderNodeTexCoord").outputs["Object"], vo.inputs["Vector"])
    mix = N(nt, "ShaderNodeMix", data_type="RGBA"); L(nt, vo.outputs["Distance"], mix.inputs[0])
    mix.inputs[6].default_value = tuple(v * .55 for v in c[:3]) + (1,); mix.inputs[7].default_value = c
    L(nt, mix.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .65
    bp = N(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = .8; L(nt, vo.outputs["Distance"], bp.inputs["Height"]); L(nt, bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Subsurface Weight"].default_value = .2
    return m

GLASS_W = glass_clear("M_glass")
PLASTER = "white_plaster_rough_01"
def material_for(key):
    hexc, r, mt, op = key.split("|"); r, mt, op = float(r), float(mt), float(op)
    if hexc == "#7f9bab": return GLASS_W
    if hexc == "#6f7a82": return plain("M_nb_glass", srgb("#2a3238"), .05, 0, coat=1)
    if hexc == "#b9d0da": return glass_clear("M_rail", "#dbe8ec")
    if hexc == "#D6C4A5": return textured("M_travertin", srgb("#d9c6a6"), "marble_01", 1.2, (.3, .5), .3, .9, joints=(1.2, .6, .004), coat=.15, gain=1.0, contrast=.6)
    if hexc == "#3B3C3F" and r < .6: return textured("M_basalte", srgb("#3c3d40"), "granite_tile", 1.2, (.45, .65), .35, 1.0, joints=(1.2, .6, .004), gain=1.0, contrast=.7)
    if hexc == "#EDEAE3" and r < .6: return textured("M_beton_fibre", srgb("#ebe8e1"), PLASTER, 2.4, (.7, .9), .2, 1.0, joints=(2.4, 1.2, .003))
    if hexc == "#9E978C": return textured("M_pierre", srgb("#9e978c"), "granite_tile", .6, (.6, .8), .3, .9, joints=(.6, .3, .004))
    if hexc in ("#A97B4F", "#8C5E3C"): return textured("M_bois_" + hexc[1:], srgb(hexc), "dark_wooden_planks", 1.0, (.45, .65), .2, 1.0, gain=1.0, contrast=.9)
    if hexc == "#56595e": return textured("M_asphalt", srgb("#5a5c60"), "asphalt_02", 3.0, (.75, .95), .5, .35, gain=1.0)
    if hexc in ("#cfc9bf", "#cdc7bd"): return textured("M_paving_" + hexc[1:], srgb("#cbc4b8"), "patterned_paving", 1.5, (.6, .85), .5, .5, gain=1.0)
    if hexc == "#b9b3a9": return textured("M_curb", srgb("#b9b3a9"), "granite_tile", .8, (.6, .8), .3, .8)
    if hexc == "#f2f0ea": return plain("M_marking", srgb("#efede6"), .6)
    if mt > 0: return plain("M_alu_" + hexc[1:], srgb(hexc), .32, 0.0, coat=.5)  # thermolaqué: peinture = diélectrique
    if hexc == "#d9d5cc": return textured("M_appui", srgb("#dcd7cd"), "granite_tile", .6, (.4, .6), .2, .7)
    if hexc in ("#cfccc6", "#b9b4ab", "#bdb6aa"): return textured("M_beton_" + hexc[1:], srgb(hexc), PLASTER, 2.0, (.8, .95), .2, 1.0)
    return textured("M_enduit_" + hexc[1:] + f"_{r}", srgb(hexc), PLASTER, 2.5, (.8, .95), .1, 1.0, gain=1.0, contrast=.18)

MATS = {}
def material(key):
    if key not in MATS: MATS[key] = material_for(key)
    return MATS[key]

def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    return c

GLASSES = ("#7f9bab", "#6f7a82", "#b9d0da")
CLADS = ("#D6C4A5", "#3B3C3F", "#EDEAE3", "#9E978C", "#A97B4F", "#8C5E3C")
TRIMS = ("#F7F5F0|0.7", "#F5F2EB|0.7", "#B4623F|0.75", "#d9d5cc", "#C8C5BE", "#5F6C57|0.7", "#bdb6aa")
def eps(key):
    hexc, r, mt, op = key.split("|")
    if hexc in GLASSES: return -.004
    if hexc == "#d9d5cc": return .005
    if hexc == "#9E978C": return .004
    if hexc in ("#A97B4F", "#8C5E3C"): return .0025
    if key.startswith(TRIMS): return .003
    if hexc in CLADS: return .002
    if float(mt) > 0: return .0015
    if hexc == "#cfccc6": return -.003
    return 0.0

groups = {}; windows = []
for r in rec:
    if r[0] == "tree": continue
    tag, x0, y0, x1, y1, h0, h1, key = r
    grp = "VAR_" + tag if tag in ("a", "b", "c") else "COMMON"
    e = eps(key)
    ea = e if (e < 0 or key.startswith("#d9d5cc")) else 0.0
    groups.setdefault((grp, key), []).append((x0 - 7.4 - ea, y0 - e, h0 - ea, x1 - 7.4 + ea, y1 + e, h1 + ea))
    if key.startswith("#7f9bab") and tag in ("a", "b", "c"):
        windows.append((tag, x0, y0, x1, y1, h0, h1))

stats = {"objects": 0, "boxes": 0}
def box_mesh(name, boxes, mat, col, bevel=0.0):
    bm = bmesh.new()
    for (ax, ay, az, bx_, by, bz) in boxes:
        v = [bm.verts.new(p) for p in ((ax, ay, az), (bx_, ay, az), (bx_, by, az), (ax, by, az), (ax, ay, bz), (bx_, ay, bz), (bx_, by, bz), (ax, by, bz))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = "ANGLE"
    stats["objects"] += 1; stats["boxes"] += len(boxes)
    return ob

for (grp, key), boxes in groups.items():
    hexc = key.split("|")[0]
    bev = 0.0 if (hexc in GLASSES or hexc in ("#56595e", "#cfc9bf", "#cdc7bd", "#f2f0ea")) else (.006 if float(key.split("|")[2]) == 0 else .003)
    box_mesh(f"{grp}_{hexc.lstrip('#')}", boxes, material(key), coll(grp), bev)

# ---------------- window interiors: curtains, room back walls, lit shops ----------------
CURT = [fabric("M_curtain_" + h[1:], h) for h in ("#f3efe6", "#ece5d8", "#e9e9e6", "#d9d2c4", "#f6f4ef")]
ROOMW = [plain("M_room_" + h[1:], srgb(h), .9) for h in ("#7d7468", "#8a8378", "#6f675c", "#94897a", "#5f5850")]
SHOP = plain("M_shop_back", srgb("#b8b0a3"), .8)
SHOPLIGHT = emissive("M_shop_light", "#ffd9a8", 6.0)
seen = set(); by_var = {}
for (tag, x0, y0, x1, y1, h0, h1) in windows:
    k = (tag, round(x0, 2), round(y0, 2), round(h0, 2))
    if k in seen: continue
    seen.add(k)
    front = y0 < 7.0; d = 1 if front else -1
    gy = y1 if front else y0
    shop = front and abs(y0 - 1.36) < .05
    V = by_var.setdefault(tag, {"curt": {}, "room": {}, "shop": [], "light": []})
    X0, X1 = x0 - 7.4, x1 - 7.4
    if shop:
        a_, b_ = sorted((gy + d * .1, gy + d * 5.5))
        V["shop"].append((X0, b_ - .1, h0, X1, b_, h1))
        V["shop"].append((X0, a_, h0 - .02, X1, b_, h0))
        if h1 - h0 > 2.0:
            for hz in (3.55, 6.1):
                if hz < h1: V["light"].append((X0 + .3, gy + d * 1.2 if d > 0 else gy - 4.5, hz, X1 - .3, gy + 4.5 if d > 0 else gy - 1.2, hz + .04))
        continue
    w = X1 - X0
    ci = rnd.randrange(len(CURT)); ri = rnd.randrange(len(ROOMW))
    cy0, cy1 = sorted((gy + d * .18, gy + d * .2))
    for side in (0, 1):
        cw = w * rnd.uniform(.12, .48)
        a, b = (X0, X0 + cw) if side == 0 else (X1 - cw, X1)
        V["curt"].setdefault(ci, []).append((a, cy0, h0, b, cy1, h1 + .25))
    ry0, ry1 = sorted((gy + d * 3.2, gy + d * 3.3))
    V["room"].setdefault(ri, []).append((X0 - 1.2, ry0, h0 - 1.2, X1 + 1.2, ry1, h1 + .6))

for tag, V in by_var.items():
    c = coll("VAR_" + tag)
    for ci, bxs in V["curt"].items(): box_mesh(f"VAR_{tag}_curtains{ci}", bxs, CURT[ci], c)
    for ri, bxs in V["room"].items(): box_mesh(f"VAR_{tag}_rooms{ri}", bxs, ROOMW[ri], c)
    if V["shop"]: box_mesh(f"VAR_{tag}_shops", V["shop"], SHOP, c)
    if V["light"]: box_mesh(f"VAR_{tag}_shoplights", V["light"], SHOPLIGHT, c)

# ---------------- context ----------------
cm = coll("COMMON")
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -.03))
g = bpy.context.active_object; g.name = "Ground"
g.data.materials.append(textured("M_ground", srgb("#a9a397"), "asphalt_02", 4.0, (.8, .95), .3, .5))
for c_ in g.users_collection: c_.objects.unlink(g)
cm.objects.link(g)
for ob in list(cm.objects):
    if ob.name.startswith("COMMON_d6d2ca"):
        ob.data.materials[0] = textured("M_voisins", srgb("#e0d4be"), PLASTER, 2.5, (.8, .95), .12, 1.0, gain=1.0, contrast=.25)

bark = textured("M_bark", srgb("#5a4a3c"), "dark_wooden_planks", .5, (.8, .95), .6, .8)
leaves = [leaf_mat("M_leaf1", "#3d5229"), leaf_mat("M_leaf2", "#465c2e")]
tex = bpy.data.textures.new("T_tree", "CLOUDS"); tex.noise_scale = .35
LEAFCOL = coll("LEAFCARD"); LEAFCOL.hide_render = False
bpy.ops.mesh.primitive_plane_add(size=.22, location=(0, 0, -50)); leafcard = bpy.context.active_object; leafcard.name = "LeafCard"
for c_ in leafcard.users_collection: c_.objects.unlink(leafcard)
LEAFCOL.objects.link(leafcard)
lm = leaf_mat("M_leafcard", "#5e7a40"); lb = next(n for n in lm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
if "Thin Wall" in lb.inputs: lb.inputs["Thin Wall"].default_value = True
lb.inputs["Transmission Weight"].default_value = .25
leafcard.data.materials.append(lm)
def foliage(c_, n):
    try:
        mod = c_.modifiers.new("leaves", "PARTICLE_SYSTEM"); st = mod.particle_system.settings
        st.type = "HAIR"; st.count = n; st.hair_length = .2; st.emit_from = "FACE"; st.use_emit_random = True
        st.render_type = "OBJECT"; st.instance_object = leafcard; st.particle_size = 1.0; st.size_random = .5
        st.use_advanced_hair = True; st.use_rotations = True; st.rotation_mode = "NOR"
        st.rotation_factor_random = 1.0; st.phase_factor_random = 2.0
        return True
    except Exception as ex:
        print("foliage failed", ex); return False
def tree(x, y, s=1.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=.13 * s, depth=3.2 * s, location=(x, y, 1.6 * s))
    t = bpy.context.active_object; t.data.materials.append(bark); obs = [t]
    for k in range(6):
        ang = rnd.uniform(0, math.tau); rr = rnd.uniform(.3, 1.0) * s
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=rnd.uniform(1.0, 1.5) * s,
                                              location=(x + math.cos(ang) * rr, y + math.sin(ang) * rr, (3.8 + rnd.uniform(0, 1.6)) * s))
        c_ = bpy.context.active_object; c_.data.materials.append(leaves[k % 2])
        dm = c_.modifiers.new("disp", "DISPLACE"); dm.texture = tex; dm.strength = .55 * s
        for pg in c_.data.polygons: pg.use_smooth = True
        foliage(c_, 900)
        obs.append(c_)
    for o in obs:
        for cc in o.users_collection: cc.objects.unlink(o)
        cm.objects.link(o)
for x in (-11.4, 12.1, 22.6, -23.4):
    tree(x, -2.3, rnd.uniform(.9, 1.1))

alu = plain("M_lamp_alu", srgb("#3a3d40"), .35)
lampl = emissive("M_lamp_led", "#fff1dc", 2.0)
def street_lamp(x, y):
    box_mesh("Lamp_pole", [(x - .07, y - .07, 0, x + .07, y + .07, 6.0), (x - .05, y - .05, 5.9, x + .05, y + 1.4, 6.0)], alu, cm, .01)
    box_mesh("Lamp_head", [(x - .18, y + .9, 5.78, x + .18, y + 1.6, 5.9)], alu, cm, .01)
    box_mesh("Lamp_led", [(x - .15, y + .95, 5.775, x + .15, y + 1.55, 5.78)], lampl, cm)
for x in (-16.0, 2.0, 19.0):
    street_lamp(x, -3.0)

def import_gltf(path, loc, rot=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None: o.location = loc; o.rotation_euler[2] = rot
        for cc in o.users_collection: cc.objects.unlink(o)
        cm.objects.link(o)
for x in (-6.2, -1.6, 2.9):
    import_gltf(MOD + "planter_box_01/planter_box_01.gltf", (x, .8, 0.0))

# ---------------- cameras (architectural: level, shifted) ----------------
def camera(name, loc, look_xy, lens, shift_y, shift_x=0.0, tilt=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.shift_y = shift_y; cd.shift_x = shift_x; cd.sensor_width = 36; cd.clip_end = 3000
    ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
    ob.location = loc
    dx, dy = look_xy[0] - loc[0], look_xy[1] - loc[1]
    ob.rotation_euler = (math.pi / 2 - math.radians(tilt), 0, math.atan2(-dx, dy))
    return ob

camera("CAM_34", (-17, -27, 1.7), (0, 6), 18, .30)
camera("CAM_front", (0, -64, 8.0), (0, 6), 52, .19)
camera("CAM_back", (14, 47, 23), (0, 12), 26, .04, tilt=17)
camera("CAM_rdc", (-6, -13, 1.6), (1, 4), 24, .14)
sc.camera = bpy.data.objects["CAM_34"]
sc.render.engine = "CYCLES"
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
stats.update(materials=len(bpy.data.materials), windows=len(seen), collections=[c.name for c in sc.collection.children])
print("@@JSON@@" + json.dumps(stats))
