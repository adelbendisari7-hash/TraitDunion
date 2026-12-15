"""Ajoute le quartier réel (OpenStreetMap, quartier.json du site) autour de la résidence :
bâtiments extrudés, enduits clairs avec grille de fenêtres procédurale, voies, arbres du boulevard.
Args: --json quartier.json --save out.blend"""
import bpy, bmesh, sys, json, math, random, argparse

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--json"); ap.add_argument("--save")
A = ap.parse_args(argv)
data = json.load(open(A.json, encoding="utf-8"))
rnd = random.Random(5)

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1.0,)

def facade_mat(name, wall, win):
    m = bpy.data.materials.new(name); nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    br = nt.nodes.new("ShaderNodeTexBrick")
    L = nt.links.new
    L(tc.outputs["Object"], sep.inputs[0]); L(sep.outputs[0], add.inputs[0]); L(sep.outputs[1], add.inputs[1])
    L(add.outputs[0], comb.inputs[0]); L(sep.outputs[2], comb.inputs[1]); L(comb.outputs[0], br.inputs["Vector"])
    br.offset = 0.0; br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.85
    br.inputs["Brick Width"].default_value = 3.2
    br.inputs["Row Height"].default_value = 3.1
    br.inputs["Color1"].default_value = srgb(win); br.inputs["Color2"].default_value = srgb(win)
    br.inputs["Mortar"].default_value = srgb(wall)
    L(br.outputs["Color"], bs.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange"); L(br.outputs["Fac"], rough.inputs[0])
    rough.inputs[3].default_value = 0.25; rough.inputs[4].default_value = 0.85  # vitres brillantes, enduit mat
    L(rough.outputs[0], bs.inputs["Roughness"])
    L(bs.outputs[0], out.inputs[0])
    return m

WALLS = ["#ece6da", "#e6dccb", "#f1ede6", "#dcd2c0", "#e9e1d3", "#d8cbb5"]
MATS = [facade_mat(f"M_osm_{i}", w, rnd.choice(["#3c444b", "#4a4f52", "#5a5449"])) for i, w in enumerate(WALLS)]
roof = bpy.data.materials.new("M_osm_roof"); roof.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#cfc8bb")

col = bpy.data.collections.new("OSM"); bpy.context.scene.collection.children.link(col)
bm = bmesh.new()
nb = 0
for b in data["buildings"]:
    pts = [(x, -z) for x, z in b["p"]]
    if len(pts) > 2 and pts[0] == pts[-1]: pts = pts[:-1]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    # parcelle et mitoyens immédiats : déjà modélisés dans la scène
    if max(xs) > -24 and min(xs) < 24 and max(ys) > -3 and min(ys) < 42: continue
    if len(pts) < 3: continue
    h = float(b.get("h", 12))
    try:
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
        f = bm.faces.new(vs)
    except ValueError:
        continue
    f.material_index = 0
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, h))
    k = rnd.randrange(len(MATS))
    for fc in bm.faces:
        if fc.material_index == 0 and fc.tag is False:
            pass
    for e in r["geom"]:
        if isinstance(e, bmesh.types.BMFace): e.material_index = len(MATS)  # toit
    nb += 1
# matériaux de façade répartis par bâtiment : faces latérales selon un tirage par îlot
bm.faces.ensure_lookup_table()
for fc in bm.faces:
    if abs(fc.normal.z) > .5: fc.material_index = len(MATS)
    else:
        c = fc.calc_center_median()
        fc.material_index = int(abs(math.sin(c.x * .031 + c.y * .017) * 9973)) % len(MATS)
me = bpy.data.meshes.new("OSM_buildings"); bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
me.materials.append(roof)
ob = bpy.data.objects.new("OSM_buildings", me); col.objects.link(ob)

# voies du quartier (le boulevard devant la résidence est déjà modélisé)
asph = bpy.data.materials.new("M_osm_road"); asph.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#4f5256")
asph.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
side = bpy.data.materials.new("M_osm_walk"); side.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#bdb5a8")
bm = bmesh.new()
for r in data["roads"]:
    hw = r.get("w", 8) / 2
    p = [(x, -z) for x, z in r["p"]]
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        L_ = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L_, (x1 - x0) / L_
        for w, z, mi in ((hw + 2.2, -.015, 1), (hw, -.005, 0)):
            v = [bm.verts.new((x0 + nx * w, y0 + ny * w, z)), bm.verts.new((x1 + nx * w, y1 + ny * w, z)),
                 bm.verts.new((x1 - nx * w, y1 - ny * w, z)), bm.verts.new((x0 - nx * w, y0 - ny * w, z))]
            f = bm.faces.new(v); f.material_index = mi
me = bpy.data.meshes.new("OSM_roads"); bm.to_mesh(me); bm.free()
me.materials.append(asph); me.materials.append(side)
col.objects.link(bpy.data.objects.new("OSM_roads", me))

# arbres d'alignement : copies du premier arbre (tronc + houppier à feuilles) le long du boulevard
cyls = sorted([o for o in bpy.data.objects if o.name.startswith("Cylinder")], key=lambda o: o.location.x)
icos = sorted([o for o in bpy.data.objects if o.name.startswith("Icosphere")], key=lambda o: o.location.x)
added = 0
if cyls and icos:
    tc, ti = cyls[0], icos[0]
    for x in list(range(-86, -16, 10)) + list(range(22, 92, 10)) + [-14, 3.5]:
        for y in ((-2.3, -25.0) if abs(x) > 15 else (-25.0,)):
            dx, dy = x + rnd.uniform(-1, 1) - tc.location.x, y - tc.location.y
            for src in (tc, ti):
                d = src.copy(); d.location = (src.location.x + dx, src.location.y + dy, src.location.z)
                s_ = rnd.uniform(.85, 1.15); d.scale = tuple(v * s_ for v in src.scale)
                for c in src.users_collection: c.objects.link(d)
            added += 1
roots = cyls
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"buildings": nb, "trees_added": added, "tree_sources": [o.name for o in roots][:4]}))
