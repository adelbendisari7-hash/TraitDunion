"""Japandi économique — interiors of the étage courant (L2 séjour/cuisine, L1 séjour, L1 chambre 2, L1 SdB).
Usage: run_in_blender.py build_interior.py -- --json model.json --save interior.blend
Plan coords (x right, y from street facade, h up) -> Blender X = x - 7.4, Y = y, Z = h.
"""
import bpy, bmesh, json, math, sys, argparse, random
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--json"); ap.add_argument("--save")
A = ap.parse_args(argv)
TEX = "C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/"
MOD = "C:/Users/Adel/Desktop/immobillier/site/public/assets/models/"
rnd = random.Random(11)
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
sc = bpy.context.scene
rec = [r for r in json.load(open(A.json)) if r[0] == "etage"]
CEIL = 3.22

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1.0,)
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def proj(nt):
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
IM = {}
def img(path, color=True):
    if (path, color) not in IM:
        im = bpy.data.images.load(path, check_existing=True)
        if not color: im.colorspace_settings.name = "Non-Color"
        IM[(path, color)] = im
    return IM[(path, color)]
def new_mat(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    return m, nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
def tex_mat(name, tex, tile, tint, contrast=.4, rough=(.5, .8), bump=.15, joints=None, stretch=(1, 1)):
    m, nt, b = new_mat(name)
    uv = proj(nt)
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (stretch[0] / tile, stretch[1] / tile, 1); L(nt, uv, mp.inputs["Vector"])
    import os
    dp = TEX + tex + "/diff.jpg"
    d = N(nt, "ShaderNodeTexImage", image=img(dp if os.path.exists(dp) else TEX + tex + "/rough.jpg", os.path.exists(dp))); L(nt, mp.outputs[0], d.inputs[0])
    r = N(nt, "ShaderNodeTexImage", image=img(TEX + tex + "/rough.jpg", False)); L(nt, mp.outputs[0], r.inputs[0])
    bw = N(nt, "ShaderNodeRGBToBW"); L(nt, d.outputs["Color"], bw.inputs[0])
    lum = N(nt, "ShaderNodeMapRange"); L(nt, bw.outputs[0], lum.inputs["Value"])
    lum.inputs["From Min"].default_value = .15; lum.inputs["From Max"].default_value = .85
    lum.inputs["To Min"].default_value = 1 - contrast / 2; lum.inputs["To Max"].default_value = 1 + contrast / 2
    tm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); tm.inputs[0].default_value = 1
    tm.inputs[6].default_value = tint; L(nt, lum.outputs["Result"], tm.inputs[7]); col = tm.outputs[2]
    rr = N(nt, "ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough[0]; rr.inputs["To Max"].default_value = rough[1]
    L(nt, r.outputs["Color"], rr.inputs["Value"]); L(nt, rr.outputs["Result"], b.inputs["Roughness"])
    bp = N(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .002
    L(nt, bw.outputs[0], bp.inputs["Height"])
    if joints:
        w, h, mort = joints
        br = N(nt, "ShaderNodeTexBrick", offset=.5, squash=1.0)
        br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h
        br.inputs["Mortar Size"].default_value = mort; br.inputs["Mortar Smooth"].default_value = .1
        br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.95, .95, .95, 1); br.inputs["Mortar"].default_value = (.55, .55, .55, 1)
        L(nt, uv, br.inputs["Vector"])
        jm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); jm.inputs[0].default_value = 1
        L(nt, col, jm.inputs[6]); L(nt, br.outputs["Color"], jm.inputs[7]); col = jm.outputs[2]
        hb = N(nt, "ShaderNodeMath", operation="ADD"); L(nt, bw.outputs[0], hb.inputs[0]); L(nt, br.outputs["Fac"], hb.inputs[1]); L(nt, hb.outputs[0], bp.inputs["Height"])
        bp.inputs["Strength"].default_value = .35
    L(nt, col, b.inputs["Base Color"]); L(nt, bp.outputs["Normal"], b.inputs["Normal"])
    return m
def plain(name, hexc, rough=.5, metal=0.0, coat=0.0, trans=0.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    return m
def glass(name):
    m, nt, b = new_mat(name); b.inputs["Base Color"].default_value = srgb("#eef4f5"); b.inputs["Roughness"].default_value = 0
    b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.5
    if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    return m
def paper(name):
    m, nt, b = new_mat(name); b.inputs["Base Color"].default_value = srgb("#f4ede0"); b.inputs["Roughness"].default_value = .9
    b.inputs["Transmission Weight"].default_value = .6
    if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    b.inputs["Emission Color"].default_value = srgb("#ffd9a8"); b.inputs["Emission Strength"].default_value = .25
    return m

# ---------------- Japandi palette ----------------
WALL = tex_mat("J_mur_blanc_chaud", "white_plaster_rough_01", 2.5, srgb("#efe9de"), .12, (.85, .95), .05)
CEILM = plain("J_plafond", "#f4f1ea", .9)
OAK = tex_mat("J_chene_clair", "wood_floor", 1.2, srgb("#c9a57c"), .5, (.45, .6), .1, stretch=(1, 1))
OAKD = tex_mat("J_bois_miel", "wood_floor", 1.2, srgb("#a3825c"), .6, (.45, .6), .1)
FLOOR = tex_mat("J_gres_bois", "wood_floor", 1.6, srgb("#e2cba8"), .38, (.35, .55), .12, joints=(1.2, .2, .0015))
TILE = tex_mat("J_gres_beton", "granite_tile", .6, srgb("#c9c4bb"), .35, (.5, .7), .1, joints=(.6, .6, .0025))
WTILE = tex_mat("J_faience", "long_white_tiles", .6, srgb("#f2efe9"), .2, (.15, .3), .1)
LINEN = tex_mat("J_lin", "fabric_pattern_07", .25, srgb("#d8ccb8"), .35, (.85, .95), .2)
LINENW = tex_mat("J_lin_blanc", "fabric_pattern_07", .25, srgb("#efe9df"), .25, (.85, .95), .15)
RUG = tex_mat("J_tapis_jute", "fabric_pattern_07", .12, srgb("#c2ad8c"), .7, (.9, 1.0), .4)
BLACK = plain("J_noir_mat", "#1f1e1c", .45)
WHITE = plain("J_blanc", "#f2f0eb", .3)
TOP = plain("J_plan_blanc", "#ece8e1", .25, coat=.2)
TAUPE = plain("J_taupe", "#5b5650", .7)
STEEL = plain("J_inox", "#c8c8c4", .3, 1.0)
GLASS = glass("J_verre")
PAPER = paper("J_papier")
CERAM = plain("J_ceramique", "#f3f1ec", .15, coat=.4)

KEY = {"#f3f1ec": WALL, "#d9d6cf": WALL, "#55585d": WALL, "#3f63b8": WALL, "#e6e4df": WALL, "#c9b2ab": WALL, "#efede8": WALL,
       "#c9a57a": OAK, "#6b4a32": OAKD, "#a9adb2": STEEL, "#3a3c40": TAUPE, "#dcd9d2": TILE, "#2a2c2f": BLACK,
       "#7f9bab": GLASS, "#b9d0da": GLASS, "#d9d5cc": TILE, "#bdb6aa": TILE}

def box_mesh(name, boxes, mat, bevel=0.0):
    bm = bmesh.new()
    for (ax, ay, az, bx, by, bz) in boxes:
        v = [bm.verts.new(p) for p in ((ax, ay, az), (bx, ay, az), (bx, by, az), (ax, by, az), (ax, ay, bz), (bx, ay, bz), (bx, by, bz), (ax, by, bz))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if bevel:
        b = ob.modifiers.new("bv", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    for p in ob.data.polygons: p.use_smooth = bool(bevel)
    return ob
def B(x0, y0, x1, y1, h0, h1):  # plan rect -> Blender box tuple
    return (x0 - 7.4, y0, h0, x1 - 7.4, y1, h1)

groups = {}
for r in rec:
    _, x0, y0, x1, y1, h0, h1, key = r
    hexc = key.split("|")[0]
    if hexc in ("#cfdcf3", "#f3dfc4", "#dedede", "#d4cfc5", "#9a9893"): continue
    m = KEY.get(hexc, WALL)
    e = -.003 if m is GLASS else 0
    groups.setdefault(m.name, (m, []))[1].append(B(x0 - e, y0 - e, x1 + e, y1 + e, h0 - e, h1 + e))
for name, (m, bxs) in groups.items():
    box_mesh("E_" + name, bxs, m, .004 if m in (OAK, OAKD, BLACK) else 0)

# floor, wet-room tiles, ceiling, outdoor ground
box_mesh("Floor", [B(0, 0, 14.8, 17.13, -.2, 0)], FLOOR)
wet = [(12.6, 5.2, 14.8, 6.86), (11.6, 5.2, 12.5, 6.86), (0, 4.2, 3.2, 6.5), (1.9, 6.7, 3.2, 8.3), (.1, 10.1, 2.2, 13.59)]
box_mesh("WetTiles", [B(a, b, c, d, 0, .004) for a, b, c, d in wet], TILE)
box_mesh("Ceiling", [B(0, 0, 14.8, 17.13, CEIL, CEIL + .2)], CEILM)
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -16)); g = bpy.context.active_object
g.data.materials.append(tex_mat("J_sol_ext", "asphalt_02", 4, srgb("#b4ad9f"), .4, (.8, .95), .1))

# ---------------- furniture helpers ----------------
def gltf(name, loc, rot=0.0, s=(1, 1, 1)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=MOD + name + "/" + name + ".gltf")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.location = (loc[0] - 7.4, loc[1], loc[2] if len(loc) > 2 else 0.0)
            o.rotation_euler[2] = math.radians(rot); o.scale = s
    return new
def pendant(x, y, z=2.25, r=.26, watt=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x - 7.4, y, z), segments=32, ring_count=16)
    o = bpy.context.active_object; o.data.materials.append(PAPER); o.scale[2] = .85
    for p in o.data.polygons: p.use_smooth = True
    box_mesh("Cord", [B(x - .004, y - .004, x + .004, y + .004, z + r * .8, CEIL)], BLACK)
    ld = bpy.data.lights.new("PL", "POINT"); ld.energy = watt; ld.color = (1, .82, .6); ld.shadow_soft_size = .12
    lo = bpy.data.objects.new("PL", ld); lo.location = (x - 7.4, y, z); sc.collection.objects.link(lo)
def slats(face_x, y0, y1, h0, h1, direction=1, w=.04, gap=.035, depth=.03):
    bx = []
    y = y0
    while y + w <= y1 + 1e-6:
        x0, x1 = (face_x, face_x + depth) if direction > 0 else (face_x - depth, face_x)
        bx.append(B(x0, y, x1, y + w, h0, h1)); y += w + gap
    box_mesh("Slats", bx, OAK, .003)
    back = (face_x, face_x + .012) if direction > 0 else (face_x - .012, face_x)
    box_mesh("SlatBack", [B(back[0], y0, back[1], y1, h0, h1)], BLACK)
def rug(x0, y0, x1, y1): box_mesh("Rug", [B(x0, y0, x1, y1, 0, .012)], RUG, .004)
def plant(x, y, s=4.0): gltf("potted_plant_04", (x, y, 0), rnd.uniform(0, 360), (s, s, s))

# ---------------- Japandi furniture (procedural, low, oak + linen) ----------------
def cyl(name, x, y, r, h0, h1, mat, verts=48, bevel=.004):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h1 - h0, location=(x - 7.4, y, (h0 + h1) / 2))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"
    for pg in o.data.polygons: pg.use_smooth = True
    return o
def rot_rect(cx, cy, dx0, dy0, dx1, dy1, facing):
    """local rect (dx along width, dy along depth, +dy = back) rotated so the front faces `facing`."""
    if facing == "-y": return (cx + dx0, cy + dy0, cx + dx1, cy + dy1)
    if facing == "+y": return (cx - dx1, cy - dy1, cx - dx0, cy - dy0)
    if facing == "-x": return (cx + dy0, cy - dx1, cx + dy1, cy - dx0)
    return (cx - dy1, cy + dx0, cx - dy0, cy + dx1)  # +x
def R(cx, cy, dx0, dy0, dx1, dy1, facing, h0, h1):
    a, b, c, d = rot_rect(cx, cy, dx0, dy0, dx1, dy1, facing); return B(a, b, c, d, h0, h1)
def sofa(cx, cy, length, facing, depth=.95):
    hw, hd = length / 2, depth / 2
    box_mesh("Sofa_socle", [R(cx, cy, -hw + .06, -hd + .06, hw - .06, hd - .06, facing, 0, .1)], OAK, .004)
    box_mesh("Sofa_assise", [R(cx, cy, -hw + .18, -hd, hw - .18, hd, facing, .1, .3)], LINEN, .03)
    n = 3 if length > 2.2 else 2; w = (2 * hw - .36) / n
    box_mesh("Sofa_coussins", [R(cx, cy, -hw + .18 + k * w + .005, -hd + .02, -hw + .18 + (k + 1) * w - .005, hd - .2, facing, .3, .44) for k in range(n)], LINEN, .05)
    box_mesh("Sofa_dossier", [R(cx, cy, -hw + .18, hd - .22, hw - .18, hd, facing, .3, .78)], LINEN, .06)
    box_mesh("Sofa_bras", [R(cx, cy, -hw, -hd, -hw + .18, hd, facing, .1, .6), R(cx, cy, hw - .18, -hd, hw, hd, facing, .1, .6)], LINEN, .05)
    box_mesh("Sofa_plaid", [R(cx, cy, hw - .7, -hd + .05, hw - .25, hd - .22, facing, .44, .47)], plain("J_plaid", "#8a7d6b", .9), .02)
def chair(cx, cy, facing):
    box_mesh("Chaise_assise", [R(cx, cy, -.22, -.22, .22, .2, facing, .43, .47)], OAKD, .006)
    legs = [R(cx, cy, sx - .018, sy - .018, sx + .018, sy + .018, facing, 0, .43) for sx in (-.19, .19) for sy in (-.19, .17)]
    legs += [R(cx, cy, sx - .018, .17, sx + .018, .206, facing, .43, .82) for sx in (-.19, .19)]
    box_mesh("Chaise_pieds", legs, OAKD, .004)
    box_mesh("Chaise_dossier", [R(cx, cy, -.2, .17, .2, .2, facing, .68, .8)], OAKD, .006)
    box_mesh("Chaise_galette", [R(cx, cy, -.19, -.19, .19, .16, facing, .47, .5)], LINENW, .015)
def table_round(cx, cy, r=.6):
    cyl("Table_plateau", cx, cy, r, .72, .76, OAK)
    cyl("Table_pied", cx, cy, .07, .04, .72, OAK)
    cyl("Table_base", cx, cy, .3, 0, .04, OAK)
def coffee(cx, cy, r=.5):
    cyl("Basse_plateau", cx, cy, r, .3, .34, OAK); cyl("Basse_pied", cx, cy, r * .7, 0, .3, OAK, bevel=.002)
def lounge(cx, cy, facing):
    box_mesh("Fauteuil_cadre", [R(cx, cy, -.38, -.38, .38, .38, facing, 0, .12)], OAKD, .006)
    box_mesh("Fauteuil_assise", [R(cx, cy, -.36, -.36, .36, .3, facing, .12, .38)], LINENW, .04)
    box_mesh("Fauteuil_dossier", [R(cx, cy, -.36, .18, .36, .38, facing, .12, .78)], LINENW, .05)
    box_mesh("Fauteuil_bras", [R(cx, cy, -.38, -.36, -.3, .36, facing, .12, .55), R(cx, cy, .3, -.36, .38, .36, facing, .12, .55)], OAKD, .006)
def pouf(cx, cy, r=.3): cyl("Pouf", cx, cy, r, 0, .42, RUG, bevel=.03)
def artwork(face, a, b, h0, h1, axis="x"):
    """thin oak frame + print hung on a wall plane; axis='x' -> wall at plan x=face (spans y a..b)."""
    if axis == "x":
        box_mesh("Cadre", [B(face - .03, a, face, b, h0, h1)], OAK, .002)
        box_mesh("Toile", [B(face - .032, a + .05, face - .03, b - .05, h0 + .05, h1 - .05)], plain("J_toile", "#e6ddcd", .9))
        m = (a + b) / 2; box_mesh("Trait", [B(face - .034, m - .12, face - .032, m + .18, h0 + .25, h1 - .2)], BLACK)
    else:
        box_mesh("Cadre", [B(a, face, b, face + .03, h0, h1)], OAK, .002)
        box_mesh("Toile", [B(a + .05, face + .03, b - .05, face + .032, h0 + .05, h1 - .05)], plain("J_toile", "#e6ddcd", .9))
        m = (a + b) / 2; box_mesh("Trait", [B(m - .15, face + .032, m + .1, face + .034, h0 + .3, h1 - .2)], BLACK)

# ================= L2 : séjour + cuisine ouverte (x 5.05–9.45, y 0.25–8.5) =================
slats(5.05, .8, 4.1, 0, 2.7, +1)
box_mesh("L2_meubleTV", [B(5.09, 1.3, 5.52, 3.6, .12, .5)], OAK, .006)
box_mesh("L2_meubleTV_pieds", [B(5.12, 1.35, 5.16, 1.39, 0, .12), B(5.12, 3.51, 5.16, 3.55, 0, .12), B(5.45, 1.35, 5.49, 1.39, 0, .12), B(5.45, 3.51, 5.49, 3.55, 0, .12)], BLACK)
box_mesh("L2_TV", [B(5.13, 1.75, 5.17, 3.15, 1.0, 1.8)], plain("J_ecran", "#0b0c0d", .08, coat=1))
sofa(8.62, 2.45, 2.4, "-x")
coffee(7.05, 2.45, .48)
rug(6.0, 1.0, 8.75, 3.9)
lounge(6.35, .95, "+y")
plant(5.4, .6, 4.2); plant(9.0, .62, 3.4)
gltf("ceramic_vase_01", (7.05, 2.3, .34))
artwork(9.2, 1.8, 3.1, 1.25, 2.05)
pendant(7.05, 2.45, 2.45, .22, 25)
table_round(7.45, 5.25, .58)
for f, (dx, dy) in (("+y", (0, -.72)), ("-y", (0, .72)), ("-x", (.72, 0))):
    chair(7.45 + dx, 5.25 + dy, f)
pendant(7.45, 5.25, 1.85, .28, 35)
box_mesh("L2_bas", [B(5.05, 6.0, 5.65, 8.4, .1, .86)], OAK, .004)
box_mesh("L2_socle", [B(5.08, 6.0, 5.6, 8.4, 0, .1)], BLACK)
box_mesh("L2_plan", [B(5.05, 5.98, 5.68, 8.42, .86, .9)], TOP, .003)
box_mesh("L2_credence", [B(5.05, 6.0, 5.07, 8.4, .9, 1.5)], WTILE)
box_mesh("L2_etagere", [B(5.05, 6.2, 5.35, 8.2, 1.62, 1.66)], OAK, .003)
box_mesh("L2_colonne", [B(5.05, 8.42, 5.7, 8.5, 0, 2.35)], OAK)
box_mesh("L2_evier", [B(5.2, 7.0, 5.55, 7.55, .78, .905)], STEEL)
box_mesh("L2_robinet", [B(5.12, 7.25, 5.16, 7.29, .9, 1.22), B(5.12, 7.25, 5.32, 7.29, 1.18, 1.22)], BLACK)
box_mesh("L2_penin", [B(5.7, 6.0, 9.2, 6.6, .1, .86)], OAK, .004)
box_mesh("L2_penin_top", [B(5.68, 5.98, 9.22, 6.62, .86, .9)], TOP, .003)
for x in (6.4, 7.4, 8.4): pendant(x, 6.3, 1.95, .13, 10)
gltf("ceramic_vase_01", (5.3, 6.4, .9), 0, (.8, .8, .8))

# ================= L1 : séjour et salle à manger (x 5.05–9.45, y 8.75–16.88) =================
slats(5.05, 13.3, 16.7, 0, 2.7, +1)
sofa(5.55, 15.0, 2.6, "+x")
coffee(7.05, 15.0, .5)
rug(6.1, 13.6, 8.7, 16.5)
lounge(8.4, 15.7, "-x")
pouf(8.35, 14.2, .28)
plant(9.05, 16.55, 4.4)
pendant(7.05, 15.0, 2.45, .24, 25)
table_round(7.25, 11.0, .62)
for f, (dx, dy) in (("+y", (0, -.78)), ("-y", (0, .78)), ("+x", (-.78, 0)), ("-x", (.78, 0))):
    chair(7.25 + dx, 11.0 + dy, f)
pendant(7.25, 11.0, 1.85, .3, 40)
box_mesh("L1_buffet", [B(8.97, 9.95, 9.45, 12.4, .15, .75)], OAK, .006)
box_mesh("L1_buffet_pieds", [B(9.0, 10.0, 9.04, 10.04, 0, .15), B(9.0, 12.31, 9.04, 12.35, 0, .15), B(9.38, 10.0, 9.42, 10.04, 0, .15), B(9.38, 12.31, 9.42, 12.35, 0, .15)], BLACK)
gltf("ceramic_vase_01", (9.2, 10.5, .75))
artwork(9.45, 10.6, 11.9, 1.15, 2.0)

# ================= L1 : chambre 2 (x 0.1–4.65, y 13.84–16.88) =================
box_mesh("Ch2_tete", [B(.1, 14.0, .16, 16.4, .25, 1.15)], OAK, .004)
slats(.16, 14.0, 16.4, 1.15, 2.6, +1, w=.04, gap=.06, depth=.025)
box_mesh("Ch2_plateforme", [B(.16, 14.3, 2.3, 16.1, 0, .25)], OAK, .006)
box_mesh("Ch2_matelas", [B(.2, 14.35, 2.25, 16.05, .25, .47)], LINENW, .04)
box_mesh("Ch2_couette", [B(.85, 14.3, 2.3, 16.1, .47, .53)], LINEN, .03)
box_mesh("Ch2_oreillers", [B(.25, 14.45, .7, 15.15, .47, .62), B(.25, 15.25, .7, 15.95, .47, .62)], LINENW, .06)
box_mesh("Ch2_chevet", [B(.18, 16.2, .68, 16.7, 0, .45)], OAK, .006)
gltf("ceramic_vase_01", (.43, 16.45, .45), 0, (.7, .7, .7))
pendant(.45, 16.45, 1.3, .14, 12)
box_mesh("Ch2_armoire", [B(4.0, 14.7, 4.6, 16.7, .05, 2.35)], OAK, .004)
box_mesh("Ch2_poignees", [B(3.98, 15.66, 4.0, 15.69, .9, 1.4), B(3.98, 15.71, 4.0, 15.74, .9, 1.4)], BLACK)
rug(1.3, 14.0, 3.5, 16.5)
plant(3.65, 16.55, 3.6)
artwork(13.84, 1.8, 3.2, 1.3, 2.1, axis="y")

# ================= L1 : salle de bain (x 0–3.2, y 4.2–6.5) =================
box_mesh("SdB_murs", [B(0, 4.2, 3.2, 4.205, 0, 2.4), B(0, 4.2, .005, 6.5, 0, 2.4)], TILE)
box_mesh("SdB_baignoire", [B(.02, 4.22, 1.7, 5.0, 0, .55)], TILE, .004)
box_mesh("SdB_cuve", [B(.1, 4.3, 1.62, 4.92, .35, .551)], CERAM, .03)
box_mesh("SdB_meuble", [B(.1, 5.35, .58, 6.35, .35, .8)], OAK, .005)
box_mesh("SdB_vasque", [B(.17, 5.6, .5, 6.1, .8, .92)], CERAM, .04)
box_mesh("SdB_robinet", [B(.1, 5.83, .26, 5.87, 1.0, 1.04), B(.1, 5.83, .14, 5.87, .92, 1.04)], BLACK)
bpy.ops.mesh.primitive_cylinder_add(radius=.36, depth=.02, location=(.115 - 7.4, 5.85, 1.6), rotation=(0, math.pi / 2, 0))
bpy.context.active_object.data.materials.append(plain("J_miroir", "#e8ecec", .02, 1.0))
bpy.ops.mesh.primitive_torus_add(major_radius=.37, minor_radius=.012, location=(.125 - 7.4, 5.85, 1.6), rotation=(0, math.pi / 2, 0))
bpy.context.active_object.data.materials.append(BLACK)
box_mesh("SdB_mitigeur", [B(.8, 4.205, .84, 4.3, .75, .79)], BLACK)
box_mesh("SdB_etagere", [B(1.9, 4.205, 2.9, 4.45, 1.2, 1.23)], OAK, .003)
gltf("ceramic_vase_01", (2.2, 4.32, 1.23), 0, (.6, .6, .6))
plant(2.9, 4.45, 2.5)
pendant(1.6, 5.4, 2.55, .16, 18)
ld = bpy.data.lights.new("SdB_led", "AREA"); ld.energy = 25; ld.size = .8; ld.color = (1, .85, .65)
lo = bpy.data.objects.new("SdB_led", ld); lo.location = (.4 - 7.4, 5.85, 2.15); lo.rotation_euler = (0, math.radians(-90), 0); sc.collection.objects.link(lo)

# window light portals (Cycles) on the facades that matter
for (x0, x1, y, d) in ((5.7, 8.6, .26, 1), (1.0, 3.6, 16.87, -1), (5.6, 9.0, 16.87, -1), (9.8, 11.1, 16.87, -1)):
    ld = bpy.data.lights.new("Portal", "AREA"); ld.shape = "RECTANGLE"; ld.size = x1 - x0; ld.size_y = 2.4
    try: ld.cycles.is_portal = True
    except Exception: pass
    lo = bpy.data.objects.new("Portal", ld); lo.location = ((x0 + x1) / 2 - 7.4, y, 1.2)
    lo.rotation_euler = (math.radians(-90 if d > 0 else 90), 0, 0); sc.collection.objects.link(lo)

# ---------------- cameras ----------------
def camera(name, loc, look, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05
    ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
    ob.location = (loc[0] - 7.4, loc[1], loc[2])
    dx, dy = look[0] - loc[0], look[1] - loc[1]
    ob.rotation_euler = (math.radians(90 - 6), 0, math.atan2(-dx, dy))
camera("CAM_L2_sejour", (8.95, 4.75, 1.45), (5.5, .9), 16)
camera("CAM_L2_cuisine", (7.7, .6, 1.6), (6.1, 7.9), 16)
camera("CAM_L1_sejour", (9.0, 9.15, 1.5), (6.0, 16.4), 16)
camera("CAM_L1_chambre", (3.85, 14.15, 1.45), (.6, 16.1), 16)
camera("CAM_L1_sdb", (3.05, 6.3, 1.5), (.4, 4.9), 15)
sc.camera = bpy.data.objects["CAM_L2_sejour"]
sc.render.engine = "CYCLES"
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"objects": len(bpy.data.objects), "materials": len(bpy.data.materials), "records": len(rec)}))
