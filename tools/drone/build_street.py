"""Rues du quartier (Blender 5.3, skills blender-environment-kits / -pbr-materials / -geometry-nodes) :
chaussées et trottoirs d'après OpenStreetMap, marquages usés, arbres d'alignement (Poly Haven), palmiers modélisés,
voitures garées et en circulation, lampadaires, jardins publics. À lancer après build_city.py.

Args: --geo scene_geo.json --roads city_roads_osm.json --radius 1100 --save out.blend
"""
import bpy, bmesh, sys, json, math, random, argparse
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--geo"); ap.add_argument("--roads"); ap.add_argument("--radius", type=float, default=1100.0); ap.add_argument("--save")
A = ap.parse_args(argv)
rnd = random.Random(77)
sc = bpy.context.scene
MODELS = "C:/Users/Adel/Desktop/immobillier/blender-assets/models/"
TEXP = "C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/"
geo = json.load(open(A.geo, encoding="utf-8"))
LAT0, LON0, BEAR = geo["lat0"], geo["lon0"], math.radians(geo["bearing"])
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
UX, UY = math.sin(BEAR), math.cos(BEAR); NX_, NY_ = UY, -UX
def g2l(lat, lon):
    e, n = (lon - LON0) * KX, (lat - LAT0) * KY
    return (-(e * UX + n * UY), e * NX_ + n * NY_)

# réutilise les outils matériaux et l'instancieur de build_city (même session Blender, fonctions redéfinies ici)
def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)
def rgba(h): return srgb(h) + (1.0,)
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def new_mat(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = N(nt, "ShaderNodeOutputMaterial"); bs = N(nt, "ShaderNodeBsdfPrincipled"); L(nt, bs.outputs[0], out.inputs[0])
    return m, nt, bs
def img(path, color=True):
    im = bpy.data.images.load(path, check_existing=True)
    if not color: im.colorspace_settings.name = "Non-Color"
    return im
def tex(nt, path, scale, color=True):
    tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(nt, tc.outputs["Object"], mp.inputs[0]); t = N(nt, "ShaderNodeTexImage", projection="BOX", projection_blend=.2)
    t.image = img(path, color); L(nt, mp.outputs[0], t.inputs[0]); return t
def noise(nt, scale, detail=4.0):
    nz = N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    tc = N(nt, "ShaderNodeTexCoord"); L(nt, tc.outputs["Object"], nz.inputs[0]); return nz
def mapr(nt, s, a, b, c=0.0, d=1.0):
    m = N(nt, "ShaderNodeMapRange"); L(nt, s, m.inputs[0]); m.inputs[1].default_value = a; m.inputs[2].default_value = b
    m.inputs[3].default_value = c; m.inputs[4].default_value = d; return m.outputs[0]
def mix(nt, fac, a, b, mode="MIX"):
    m = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type=mode)
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: L(nt, fac, m.inputs[0])
    for i, s_ in ((6, a), (7, b)):
        if isinstance(s_, tuple): m.inputs[i].default_value = s_
        else: L(nt, s_, m.inputs[i])
    return m.outputs[2]
def pbr_ground(name, folder, scale, tint, stains=.35, rough=(.75, .95)):
    m, nt, bs = new_mat(name)
    d = tex(nt, TEXP + folder + "/diff.jpg", scale); r = tex(nt, TEXP + folder + "/rough.jpg", scale, False); n = tex(nt, TEXP + folder + "/nor.jpg", scale, False)
    base = mix(nt, 1.0, d.outputs[0], rgba(tint), "MULTIPLY")
    st = noise(nt, .15, 5.0); base = mix(nt, mapr(nt, st.outputs[0], .45, .75, 0, stains), base, rgba("#3c3833"))
    st2 = noise(nt, .04, 3.0); base = mix(nt, mapr(nt, st2.outputs[0], .3, .7, 0, .25), base, rgba("#c9bba3"))   # poussière
    L(nt, base, bs.inputs["Base Color"])
    L(nt, mapr(nt, r.outputs[0], 0, 1, *rough), bs.inputs["Roughness"])
    nm = N(nt, "ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = .6; L(nt, n.outputs[0], nm.inputs["Color"]); L(nt, nm.outputs[0], bs.inputs["Normal"])
    return m
def plain(name, col, rough=.5, metal=0.0, coat=0.0, var=None):
    m, nt, bs = new_mat(name)
    if var:
        a = N(nt, "ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="var")
        cr = N(nt, "ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
        while len(cr.color_ramp.elements) < len(var): cr.color_ramp.elements.new(.5)
        for i, h in enumerate(var): cr.color_ramp.elements[i].position = i / len(var); cr.color_ramp.elements[i].color = rgba(h)
        L(nt, a.outputs["Fac"], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = rgba(col)
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if coat: bs.inputs["Coat Weight"].default_value = coat; bs.inputs["Coat Roughness"].default_value = .05
    return m

STREET = bpy.data.collections.new("DR_STREET"); sc.collection.children.link(STREET)
LIB = bpy.data.collections.new("DR_LIB"); sc.collection.children.link(LIB)

def instancer(name, coll):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd, lk = ng.nodes, ng.links
    gi = nd.new("NodeGroupInput"); go = nd.new("NodeGroupOutput")
    ci = nd.new("GeometryNodeCollectionInfo"); ci.transform_space = "ORIGINAL"
    ci.inputs["Collection"].default_value = coll; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    io = nd.new("GeometryNodeInstanceOnPoints"); io.inputs["Pick Instance"].default_value = True
    att = {}
    for an, ty in (("mi", "INT"), ("rz", "FLOAT"), ("sc", "FLOAT")):
        a = nd.new("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs["Name"].default_value = an; att[an] = a
    cb = nd.new("ShaderNodeCombineXYZ"); e2r = nd.new("FunctionNodeEulerToRotation"); cs = nd.new("ShaderNodeCombineXYZ")
    lk.new(gi.outputs[0], io.inputs["Points"]); lk.new(ci.outputs[0], io.inputs["Instance"])
    lk.new(att["mi"].outputs["Attribute"], io.inputs["Instance Index"])
    lk.new(att["rz"].outputs["Attribute"], cb.inputs["Z"]); lk.new(cb.outputs[0], e2r.inputs[0]); lk.new(e2r.outputs[0], io.inputs["Rotation"])
    for k in "XYZ": lk.new(att["sc"].outputs["Attribute"], cs.inputs[k])
    lk.new(cs.outputs[0], io.inputs["Scale"]); lk.new(io.outputs["Instances"], go.inputs[0])
    return ng
def scatter_points(name, pts, coll):
    me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set("co", [c for p in pts for c in p[:3]])
    for an, ty, i in (("mi", "INT", 3), ("rz", "FLOAT", 4), ("var", "FLOAT", 5), ("sc", "FLOAT", 6)):
        at = me.attributes.new(an, ty, "POINT"); at.data.foreach_set("value", [p[i] for p in pts])
    ob = bpy.data.objects.new(name, me); STREET.objects.link(ob)
    md = ob.modifiers.new("instances", "NODES"); md.node_group = instancer(name + "_GN", coll); return ob
def hidden(coll):
    lc = bpy.context.view_layer.layer_collection.children.get(coll.name)
    if lc: lc.exclude = True

# ------------------------------------------------------------------ bibliothèque : arbres Poly Haven, palmiers, voitures, lampadaire
def append_blend(path, cname):
    c = bpy.data.collections.new(cname)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    for ob in dst.objects:
        if ob is None: continue
        if ob.type in ("MESH", "CURVE", "EMPTY"): c.objects.link(ob)
    return c

TREES = bpy.data.collections.new("DR_trees"); LIB.children.link(TREES)
tree_files = [("v0_ficus", "island_tree_02"), ("v1_ficus", "island_tree_01"), ("v2_jacaranda", "jacaranda_tree"), ("v3_small", "tree_small_02")]
for cname, aid in tree_files:
    TREES.children.link(append_blend(f"{MODELS}{aid}/{aid}_2k.blend", cname))

# palmier (Phoenix canariensis / dattier) modélisé : stipe à écailles, ~24 palmes pennées, jupe de palmes sèches
M_TRUNK, nt, bs = new_mat("DR_palm_trunk")
vo = N(nt, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9.0
tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 2.2)
L(nt, tc.outputs["Object"], mp.inputs[0]); L(nt, mp.outputs[0], vo.inputs[0])
bu = N(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = .8; L(nt, vo.outputs["Distance"], bu.inputs["Height"]); L(nt, bu.outputs[0], bs.inputs["Normal"])
L(nt, mix(nt, mapr(nt, vo.outputs["Distance"], .1, .5), rgba("#4a3b2c"), rgba("#8a7559")), bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .9
M_FROND, nt, bs = new_mat("DR_palm_frond")
nz = noise(nt, 2.0, 3.0)
L(nt, mix(nt, mapr(nt, nz.outputs[0], .3, .7), rgba("#3f5a26"), rgba("#6b7a35")), bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = .55; bs.inputs["Subsurface Weight"].default_value = .15
bs.inputs["Transmission Weight"].default_value = .1
M_DRY = plain("DR_palm_dry", "#8b7550", .85)
PALMS = bpy.data.collections.new("DR_palms"); LIB.children.link(PALMS)
def make_palm(k, H):
    pr = random.Random(100 + k)
    me = bpy.data.meshes.new(f"palm{k}"); bm = bmesh.new()
    lean = Vector((pr.uniform(-.25, .25), pr.uniform(-.25, .25), 1)).normalized()
    seg, ring = 14, 10; prev = None
    for i in range(seg + 1):
        t = i / seg; z = H * t; r = .42 - .12 * t + (.08 if i == 0 else 0)
        c = Vector((lean.x * z * .35 * t, lean.y * z * .35 * t, z))
        vs = [bm.verts.new(c + Vector((math.cos(a) * r, math.sin(a) * r, 0))) for a in [j / ring * math.tau for j in range(ring)]]
        if prev:
            for j in range(ring): f = bm.faces.new((prev[j], prev[(j + 1) % ring], vs[(j + 1) % ring], vs[j])); f.material_index = 0
        prev = vs
    top = Vector((lean.x * H * .35, lean.y * H * .35, H))
    nf = 26
    for f_ in range(nf):
        az = f_ / nf * math.tau + pr.uniform(-.1, .1)
        dry = f_ % 4 == 0 and pr.random() < .8
        el = (pr.uniform(-75, -55) if dry else pr.uniform(-25, 55)) * math.pi / 180
        Lr = pr.uniform(3.4, 4.6) * (.85 if dry else 1)
        d0 = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        side = Vector((-math.sin(az), math.cos(az), 0))
        pts = []
        p = top.copy(); d = d0.copy()
        for s in range(22):
            pts.append(p.copy()); p += d * (Lr / 22); d = (d + Vector((0, 0, -.06 - (.05 if dry else 0)))).normalized()
        mi = 2 if dry else 1
        for s in range(1, 21):
            q = pts[s]; tng = (pts[s + 1] - pts[s - 1]).normalized()
            ll = .62 * math.sin(math.pi * min(1, s / 21 + .1)) + .12
            for sg in (-1, 1):
                dirl = (side * sg * .85 + tng * .45 + Vector((0, 0, .25 if s % 2 else -.15))).normalized()
                w = tng * .025
                v = [bm.verts.new(q - w), bm.verts.new(q + w), bm.verts.new(q + dirl * ll + w * .3), bm.verts.new(q + dirl * ll - w * .3)]
                fc = bm.faces.new(v); fc.material_index = mi
        for s in range(21):   # rachis
            a_, b_ = pts[s], pts[s + 1]; w = side * .03
            fc = bm.faces.new([bm.verts.new(a_ - w), bm.verts.new(a_ + w), bm.verts.new(b_ + w), bm.verts.new(b_ - w)]); fc.material_index = mi
    bm.to_mesh(me); bm.free()
    for m in (M_TRUNK, M_FROND, M_DRY): me.materials.append(m)
    ob = bpy.data.objects.new(f"v{k}_palm", me); PALMS.objects.link(ob)
for k, H in enumerate((7.5, 9.0, 11.0)): make_palm(k, H)

# voitures : berline, citadine, utilitaire (carrosserie biseautée, vitres, roues, feux), couleur par instance
CARS = bpy.data.collections.new("DR_cars"); LIB.children.link(CARS)
M_PAINT = plain("DR_carpaint", None, .25, .0, 1.0, var=["#f2f2f0", "#f2f2f0", "#c4c6c8", "#9a9da0", "#2b2d30", "#f2f2f0", "#6d1f1f", "#1e3a5f", "#c4c6c8", "#4d5a4a"])
M_CGLASS = plain("DR_carglass", "#0c0f12", .05); M_TYRE = plain("DR_tyre", "#151515", .8); M_RIM = plain("DR_rim", "#9fa3a6", .3, .8)
M_LIGHT = plain("DR_carlight", "#d8d2c4", .2); M_RED = plain("DR_carred", "#7a1010", .3)
def make_car(k, Lc, Wc, Hb, cab, roof_h):
    me = bpy.data.meshes.new(f"car{k}"); bm = bmesh.new()
    def bx(x0, x1, y0, y1, z0, z1, mi, top_shrink=(0, 0)):
        r = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
        for v in r["verts"]:
            if v.co.z > (z0 + z1) / 2:
                v.co.x += -top_shrink[0] if v.co.x > (x0 + x1) / 2 else top_shrink[1]
                v.co.y *= .92
        for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = mi
    bx(-Lc / 2, Lc / 2, -Wc / 2, Wc / 2, .28, Hb, 0, (.25, .2))
    c0, c1 = cab
    bx(c0, c1, -Wc / 2 + .07, Wc / 2 - .07, Hb - .01, Hb + roof_h, 1, (.45, .35))
    bx(c0 + .42, c1 - .3, -Wc / 2 + .12, Wc / 2 - .12, Hb + roof_h - .02, Hb + roof_h + .03, 0)
    for x in (-Lc / 2 + .75, Lc / 2 - .8):
        for y in (-Wc / 2 + .12, Wc / 2 - .12):
            cyl = bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=.31, radius2=.31, depth=.2, matrix=Matrix.Translation((x, y, .31)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            for f in {f for v in cyl["verts"] for f in v.link_faces}: f.material_index = 2
            cyl = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.19, radius2=.19, depth=.21, matrix=Matrix.Translation((x, y, .31)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            for f in {f for v in cyl["verts"] for f in v.link_faces}: f.material_index = 3
    for y in (-Wc / 2 + .25, Wc / 2 - .25):
        bx(Lc / 2 - .02, Lc / 2 + .01, y - .18, y + .18, Hb - .2, Hb - .08, 4)
        bx(-Lc / 2 - .01, -Lc / 2 + .02, y - .16, y + .16, Hb - .2, Hb - .08, 5)
    bm.to_mesh(me); bm.free()
    for m in (M_PAINT, M_CGLASS, M_TYRE, M_RIM, M_LIGHT, M_RED): me.materials.append(m)
    ob = bpy.data.objects.new(f"v{k}_car", me); CARS.objects.link(ob)
    bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = .06; bv.segments = 3; bv.limit_method = "ANGLE"
make_car(0, 4.45, 1.76, .98, (-1.3, 1.05), .5)     # berline
make_car(1, 3.95, 1.7, .95, (-1.55, .95), .55)     # citadine
make_car(2, 4.7, 1.85, 1.05, (-2.2, 1.6), .85)     # utilitaire / monospace
make_car(3, 4.3, 1.8, 1.0, (-1.6, 1.0), .6)        # SUV

LAMPS = bpy.data.collections.new("DR_lamps"); LIB.children.link(LAMPS)
LAMPS.children.link(append_blend(f"{MODELS}street_lamp_01/street_lamp_01_2k.blend", "v0_lamp"))
SHRUBS = bpy.data.collections.new("DR_shrubs"); LIB.children.link(SHRUBS)
for i, aid in enumerate(("shrub_02", "shrub_04")):
    SHRUBS.children.link(append_blend(f"{MODELS}{aid}/{aid}_2k.blend", f"v{i}_{aid}"))
hidden(LIB)

# ------------------------------------------------------------------ chaussées, trottoirs, marquages, jardins
M_ASPH = pbr_ground("DR_asphalt", "asphalt_02", .25, "#8d8a85", .45)
M_WALK = pbr_ground("DR_sidewalk", "patterned_paving", .55, "#cdbfa8", .3)
M_MARK = plain("DR_marking", "#e9e6dc", .6)
M_GRASS, nt, bs = new_mat("DR_grass")
nz = noise(nt, .4, 6.0); L(nt, mix(nt, mapr(nt, nz.outputs[0], .3, .7), rgba("#5b6b2f"), rgba("#9a8b55")), bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .95
WID = {"trunk": 16, "primary": 15, "primary_link": 8, "secondary": 12, "secondary_link": 7, "tertiary": 10, "trunk_link": 8,
       "residential": 7.5, "unclassified": 7, "service": 4.5, "living_street": 5, "pedestrian": 6, "motorway": 20, "motorway_link": 8}
SIDE = {"trunk": 3.5, "primary": 3.5, "secondary": 3.0, "tertiary": 2.6, "residential": 2.2, "unclassified": 2.0}
roads = json.load(open(A.roads, encoding="utf-8"))
bm = bmesh.new()
def ribbon(pts, half, z, mi):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        Lg = math.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / Lg, (x1 - x0) / Lg
        ex, ey = (x1 - x0) / Lg * half * .5, (y1 - y0) / Lg * half * .5   # léger recouvrement aux angles
        v = [bm.verts.new((x0 - ex + nx * half, y0 - ey + ny * half, z)), bm.verts.new((x1 + ex + nx * half, y1 + ey + ny * half, z)),
             bm.verts.new((x1 + ex - nx * half, y1 + ey - ny * half, z)), bm.verts.new((x0 - ex - nx * half, y0 - ey - ny * half, z))]
        f = bm.faces.new(v); f.material_index = mi
import numpy as np, os
TZ_ = np.load(os.path.join(os.path.dirname(A.geo), "terrain_z.npy")); TG_ = geo["terrain"]
def tz_(x, y):
    j = int(round((x - TG_["x0"]) / (TG_["x1"] - TG_["x0"]) * (TZ_.shape[1] - 1))); i = int(round((y - TG_["y0"]) / (TG_["y1"] - TG_["y0"]) * (TZ_.shape[0] - 1)))
    return float(TZ_[i, j])
def flat_(x, y): return abs(tz_(x, y)) < .5
def plateau_runs(pts):
    """Découpe une rue en tronçons posés sur le plateau (hors pentes du port, hors mer)."""
    runs, cur = [], []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        Lg = math.hypot(x1 - x0, y1 - y0); n = max(1, int(Lg / 10))
        for k in range(n):
            a_ = (x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n); b_ = (x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n)
            if flat_(*a_) and flat_(*b_):
                if not cur: cur = [a_]
                cur.append(b_)
            elif cur:
                if len(cur) > 1: runs.append(cur)
                cur = []
    if len(cur) > 1: runs.append(cur)
    return runs
RW = []
ROADS_ = []
for e in roads["elements"]:
    t = e.get("tags", {}); hw = t.get("highway")
    pts0 = [g2l(p["lat"], p["lon"]) for p in e.get("geometry", [])]
    if len(pts0) < 2 or min(math.hypot(*p) for p in pts0) > A.radius: continue
    if hw in WID:
        for run in plateau_runs(pts0): ROADS_.append((t, hw, run))
    elif all(flat_(*p) for p in pts0): ROADS_.append((t, hw, pts0))
for t, hw, pts in ROADS_:
    if hw in WID:
        w = WID[hw]
        try: w = float(t.get("width", w))
        except ValueError: pass
        if hw in SIDE: ribbon(pts, w / 2 + SIDE[hw], -.035, 1)
        ribbon(pts, w / 2, -.02, 0)
        if hw in ("primary", "secondary", "trunk"):
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                Lg = math.hypot(x1 - x0, y1 - y0); k = 0.0
                while k + 3 < Lg:
                    a_ = (x0 + (x1 - x0) * k / Lg, y0 + (y1 - y0) * k / Lg); b_ = (x0 + (x1 - x0) * (k + 3) / Lg, y0 + (y1 - y0) * (k + 3) / Lg)
                    ribbon([a_, b_], .07, -.015, 2); k += 9
        RW.append((pts, w, hw))
    elif t.get("leisure") in ("park", "garden") or t.get("landuse") in ("grass", "recreation_ground"):
        if len(pts) > 3:
            try:
                f = bm.faces.new([bm.verts.new((x, y, -.03)) for x, y in pts[:-1]]); f.material_index = 3
                RW.append((pts, 0, "park"))
            except ValueError: pass
me = bpy.data.meshes.new("DR_streets"); bm.to_mesh(me); bm.free()
for m in (M_ASPH, M_WALK, M_MARK, M_GRASS): me.materials.append(m)
STREET.objects.link(bpy.data.objects.new("DR_streets", me))

# ------------------------------------------------------------------ placements (évite bâtiments et l'axe de la photo de façade)
dg = bpy.context.evaluated_depsgraph_get()
bo = bpy.data.objects.get("DR_buildings")
bvh = BVHTree.FromObject(bo, dg) if bo else None
def free(x, y, r=1.5):
    if not flat_(x, y): return False
    if bvh is None: return True
    for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
        hit = bvh.ray_cast(Vector((x + dx, y + dy, 80)), Vector((0, 0, -1)), 200)
        if hit[0] is not None and hit[0].z > .5: return False
    return True
HERO_KEEP = lambda x, y: -22 < x < 22 and -32 < y < 4      # la façade doit rester dégagée sur la photo
trees, palms, cars, lamps, shrubs = [], [], [], [], []
for pts, w, hw in RW:
    if hw == "park":
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        from_poly = pts[:-1]
        def ins(pt):
            x, y = pt; c = False
            for i in range(len(from_poly)):
                x1, y1 = from_poly[i - 1]; x2, y2 = from_poly[i]
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
            return c
        for _ in range(int(area / 60)):
            pt = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys)))
            if ins(pt) and free(*pt):
                r_ = rnd.random()
                if r_ < .35: palms.append((pt[0], pt[1], 0, rnd.randrange(3), rnd.uniform(0, 6.28), 0, rnd.uniform(.85, 1.15)))
                elif r_ < .75: trees.append((pt[0], pt[1], 0, rnd.choice([0, 1, 2]), rnd.uniform(0, 6.28), 0, rnd.uniform(.8, 1.1)))
                else: shrubs.append((pt[0], pt[1], 0, rnd.randrange(2), rnd.uniform(0, 6.28), 0, rnd.uniform(1.5, 2.5)))
        continue
    big = hw in ("primary", "secondary", "trunk", "tertiary")
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        Lg = math.hypot(x1 - x0, y1 - y0)
        if Lg < 4: continue
        tx, ty = (x1 - x0) / Lg, (y1 - y0) / Lg; nx, ny = -ty, tx; ang = math.atan2(ty, tx)
        # arbres d'alignement
        step = 11.0 if big else 14.0; k = rnd.uniform(2, step)
        while k < Lg - 2:
            for sd in (-1, 1):
                if (big and rnd.random() < .8) or (not big and hw == "residential" and rnd.random() < .3):
                    off = w / 2 + (SIDE.get(hw, 2) * .6)
                    x, y = x0 + tx * k + nx * off * sd, y0 + ty * k + ny * off * sd
                    if not HERO_KEEP(x, y) and free(x, y, 2.0) and math.hypot(x, y) < A.radius:
                        if hw in ("primary", "trunk") and rnd.random() < .45: palms.append((x, y, 0, rnd.randrange(3), rnd.uniform(0, 6.28), 0, rnd.uniform(.9, 1.2)))
                        else: trees.append((x, y, 0, rnd.choice([0, 0, 1, 2, 3]), rnd.uniform(0, 6.28), 0, rnd.uniform(.75, 1.05)))
            k += step * rnd.uniform(.85, 1.15)
        # voitures garées (deux côtés) et en circulation
        if hw in ("primary", "secondary", "tertiary", "residential", "unclassified", "trunk"):
            k = rnd.uniform(1, 6)
            while k < Lg - 3:
                for sd in (-1, 1):
                    if rnd.random() < .55:
                        off = w / 2 - 1.25
                        x, y = x0 + tx * k + nx * off * sd, y0 + ty * k + ny * off * sd
                        if free(x, y, 2.2) and math.hypot(x, y) < A.radius * .8:
                            cars.append((x, y, -.02, rnd.randrange(4), ang + (0 if rnd.random() < .5 else math.pi) + rnd.uniform(-.04, .04), rnd.random(), 1.0))
                k += rnd.uniform(5.3, 6.5)
            if big:
                k = rnd.uniform(5, 40)
                while k < Lg - 3:
                    sd = rnd.choice((-1, 1)); off = w / 4 + rnd.uniform(-.4, .4)
                    x, y = x0 + tx * k + nx * off * sd, y0 + ty * k + ny * off * sd
                    if free(x, y, 2.2): cars.append((x, y, -.02, rnd.randrange(4), ang + (math.pi if sd > 0 else 0), rnd.random(), 1.0))
                    k += rnd.uniform(18, 55)
        # lampadaires
        if big:
            k = rnd.uniform(3, 28)
            while k < Lg - 2:
                off = w / 2 + .6; sd = 1 if int(k / 28) % 2 else -1
                x, y = x0 + tx * k + nx * off * sd, y0 + ty * k + ny * off * sd
                if free(x, y, 1.0) and math.hypot(x, y) < 700: lamps.append((x, y, 0, 0, ang + (math.pi / 2 if sd < 0 else -math.pi / 2), 0, 1.0))
                k += 28
# deux beaux arbres encadrant la façade (hors de l'axe de la photo)
for x in (-25.5, 26.0):
    trees.append((x, -3.0, 0, 0, rnd.uniform(0, 6.28), 0, .9))
o1 = scatter_points("DR_trees_pts", trees, TREES); o2 = scatter_points("DR_palms_pts", palms, PALMS)
o3 = scatter_points("DR_cars_pts", cars, CARS); o4 = scatter_points("DR_lamps_pts", lamps, LAMPS); o5 = scatter_points("DR_shrubs_pts", shrubs, SHRUBS)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"roads": len(RW), "trees": len(trees), "palms": len(palms), "cars": len(cars), "lamps": len(lamps), "shrubs": len(shrubs), "street_faces": len(me.polygons)}))
