"""Monde du vol de drone (Blender 5.3) : relief + image satellite d'Oran, mer, Santa Cruz, pinèdes du Murdjadjo,
nuages en volume et voile de transition, ciel physique doré (skill blender-time-of-day), brume de distance
(sky texture évaluée dans la direction du regard), caméra du vol (aboutit exactement à CAM_hero), réglages Cycles.

Args: --geo scene_geo.json --data DIR(oran) --frames 150 --save out.blend [--sun-elev 8] [--sun-bearing 262]
"""
import bpy, bmesh, sys, os, json, math, random, argparse
import numpy as np
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--geo"); ap.add_argument("--data"); ap.add_argument("--frames", type=int, default=150)
ap.add_argument("--sun-elev", type=float, default=20.0); ap.add_argument("--sun-bearing", type=float, default=245.0)
ap.add_argument("--exposure", type=float, default=0.6); ap.add_argument("--warm", type=float, default=.6)
ap.add_argument("--visibility", type=float, default=9000.0); ap.add_argument("--save")
A = ap.parse_args(argv)
SK = "C:/Users/Adel/.claude/skills/"
sys.path.insert(0, SK + "blender-time-of-day/scripts")
MODELS = "C:/Users/Adel/Desktop/immobillier/blender-assets/models/"
TEXS = "C:/Users/Adel/Desktop/immobillier/blender-assets/textures/"
sc = bpy.context.scene
geo = json.load(open(A.geo, encoding="utf-8")); T = geo["terrain"]
SEA = geo["sea_level_local"]
rnd = random.Random(9)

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
    return m, nt, bs, out
def mapr(nt, s, a, b, c=0.0, d=1.0):
    m = N(nt, "ShaderNodeMapRange"); L(nt, s, m.inputs[0]); m.inputs[1].default_value = a; m.inputs[2].default_value = b
    m.inputs[3].default_value = c; m.inputs[4].default_value = d; return m.outputs[0]
def mixc(nt, fac, a, b, mode="MIX"):
    m = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type=mode)
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: L(nt, fac, m.inputs[0])
    for i, s_ in ((6, a), (7, b)):
        if isinstance(s_, tuple): m.inputs[i].default_value = s_
        else: L(nt, s_, m.inputs[i])
    return m.outputs[2]
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    return c
W = coll("DR_WORLD")

# seule la variante A de la façade
for c in bpy.data.collections:
    if c.name.startswith("VAR_"): c.hide_render = c.name != "VAR_a"; c.hide_viewport = c.hide_render

# ------------------------------------------------------------------ relief
z = np.load(os.path.join(A.data, "terrain_z.npy")).astype(np.float32)
ny, nx = z.shape
xs = np.linspace(T["x0"], T["x1"], nx, dtype=np.float32); ys = np.linspace(T["y0"], T["y1"], ny, dtype=np.float32)
GX, GY = np.meshgrid(xs, ys)
co = np.stack([GX, GY, z], -1).reshape(-1)
ii = np.arange(nx * ny).reshape(ny, nx)
q = np.stack([ii[:-1, :-1], ii[:-1, 1:], ii[1:, 1:], ii[1:, :-1]], -1).reshape(-1)
nf = (nx - 1) * (ny - 1)
me = bpy.data.meshes.new("DR_terrain")
me.vertices.add(nx * ny); me.vertices.foreach_set("co", co)
me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", q.astype(np.int32))
me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
me.update(calc_edges=True)
uv = me.uv_layers.new(name="UVMap")
U = ((co.reshape(-1, 3)[:, 0] - T["x0"]) / (T["x1"] - T["x0"])); V = ((co.reshape(-1, 3)[:, 1] - T["y0"]) / (T["y1"] - T["y0"]))
uvv = np.stack([U[q], V[q]], -1).reshape(-1).astype(np.float32)
uv.data.foreach_set("uv", uvv)
me.polygons.foreach_set("use_smooth", np.ones(nf, dtype=bool))
ter = bpy.data.objects.new("DR_terrain", me); W.objects.link(ter)
def terrain_z(x, y):
    j = (x - T["x0"]) / (T["x1"] - T["x0"]) * (nx - 1); i = (y - T["y0"]) / (T["y1"] - T["y0"]) * (ny - 1)
    j0, i0 = int(j), int(i); fj, fi = j - j0, i - i0
    return float(z[i0, j0] * (1 - fj) * (1 - fi) + z[i0, j0 + 1] * fj * (1 - fi) + z[i0 + 1, j0] * (1 - fj) * fi + z[i0 + 1, j0 + 1] * fj * fi)

m, nt, bs, out = new_mat("DR_terrain")
ti = N(nt, "ShaderNodeTexImage", interpolation="Cubic"); ti.image = bpy.data.images.load(os.path.join(A.data, "sat_local.jpg"), check_existing=True)
uvn = N(nt, "ShaderNodeUVMap", uv_map="UVMap"); L(nt, uvn.outputs[0], ti.inputs[0])
# étalonnage : l'image Sentinel (été, midi) est ramenée vers un albédo plausible, un peu plus chaud
hsv = N(nt, "ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = .78; hsv.inputs["Value"].default_value = 1.06
L(nt, ti.outputs[0], hsv.inputs["Color"])
gam = N(nt, "ShaderNodeGamma"); gam.inputs["Gamma"].default_value = 1.12; L(nt, hsv.outputs[0], gam.inputs[0])
sat = mixc(nt, 1.0, gam.outputs[0], (1.0, .99, .96, 1), "MULTIPLY")
# pentes fortes : l'image satellite s'étire ; on y mêle roche calcaire et garrigue procédurales
gnr = N(nt, "ShaderNodeNewGeometry"); gsp = N(nt, "ShaderNodeSeparateXYZ"); L(nt, gnr.outputs["Normal"], gsp.inputs[0])
steep = mapr(nt, gsp.outputs[2], .9, .62, 0, .75)
rk_ = N(nt, "ShaderNodeTexNoise"); rk_.inputs["Scale"].default_value = .03; rk_.inputs["Detail"].default_value = 10; rk_.inputs["Roughness"].default_value = .7
tcr = N(nt, "ShaderNodeTexCoord"); L(nt, tcr.outputs["Object"], rk_.inputs[0])
rockc = mixc(nt, mapr(nt, rk_.outputs[0], .38, .62), rgba("#8c8270"), rgba("#5c6146"))
sat = mixc(nt, steep, sat, mixc(nt, .45, rockc, sat))
# sol urbain sous le quartier détaillé : asphalte / béton poussiéreux, raccord vers l'image entre 750 et 1 300 m
tc = N(nt, "ShaderNodeTexCoord"); sp = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Object"], sp.inputs[0])
cxy = N(nt, "ShaderNodeCombineXYZ"); L(nt, sp.outputs[0], cxy.inputs[0]); L(nt, sp.outputs[1], cxy.inputs[1])
ln = N(nt, "ShaderNodeVectorMath", operation="LENGTH"); L(nt, cxy.outputs[0], ln.inputs[0])
urb = mapr(nt, ln.outputs["Value"], 1150, 1650, 1, 0)
at = N(nt, "ShaderNodeTexImage", projection="BOX"); at.image = bpy.data.images.load("C:/Users/Adel/Desktop/immobillier/site/public/assets/textures/asphalt_02/diff.jpg", check_existing=True)
mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.2, .2, .2); L(nt, tc.outputs["Object"], mp.inputs[0]); L(nt, mp.outputs[0], at.inputs[0])
nz = N(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = .02; nz.inputs["Detail"].default_value = 6; L(nt, tc.outputs["Object"], nz.inputs[0])
ug = mixc(nt, mapr(nt, nz.outputs[0], .35, .7), mixc(nt, 1.0, at.outputs[0], rgba("#8f8a82"), "MULTIPLY"), rgba("#9c9488"))
base = mixc(nt, urb, sat, ug)
L(nt, base, bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .92; bs.inputs["Specular IOR Level"].default_value = .3
# micro-relief tiré de l'image (toits, rues, ombres) : bosselage léger
bw = N(nt, "ShaderNodeRGBToBW"); L(nt, ti.outputs[0], bw.inputs[0])
bu = N(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = .35; bu.inputs["Distance"].default_value = 3.0
L(nt, bw.outputs[0], bu.inputs["Height"]); L(nt, bu.outputs[0], bs.inputs["Normal"])
me.materials.append(m)

# ------------------------------------------------------------------ mer
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, SEA))
sea = bpy.context.active_object; sea.name = "DR_sea"; sea.scale = (400000, 400000, 1)
for c_ in sea.users_collection: c_.objects.unlink(sea)
W.objects.link(sea)
m, nt, bs, out = new_mat("DR_sea")
bs.inputs["Base Color"].default_value = rgba("#06212c"); bs.inputs["IOR"].default_value = 1.333; bs.inputs["Specular IOR Level"].default_value = .5
tc = N(nt, "ShaderNodeTexCoord")
n1 = N(nt, "ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = .004; n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = .6
mp1 = N(nt, "ShaderNodeMapping"); mp1.inputs["Scale"].default_value = (1, 2.2, 1); L(nt, tc.outputs["Object"], mp1.inputs[0]); L(nt, mp1.outputs[0], n1.inputs[0])
n2 = N(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL"); n2.inputs["Scale"].default_value = .02; n2.inputs["Distortion"].default_value = 18
n2.inputs["Detail"].default_value = 6; L(nt, tc.outputs["Object"], n2.inputs[0])
hm = N(nt, "ShaderNodeMath", operation="ADD"); L(nt, n1.outputs[0], hm.inputs[0]); L(nt, n2.outputs[0], hm.inputs[1])
bu = N(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = .25; bu.inputs["Distance"].default_value = .8; L(nt, hm.outputs[0], bu.inputs["Height"]); L(nt, bu.outputs[0], bs.inputs["Normal"])
L(nt, mapr(nt, n1.outputs[0], .3, .7, .02, .09), bs.inputs["Roughness"])
sea.data.materials.append(m)

# ------------------------------------------------------------------ Santa Cruz : fort, basilique et sa tour, rampes
SCC = coll("DR_SANTACRUZ")
m_st, nt, bs, out = new_mat("DR_stone")
tcs = N(nt, "ShaderNodeTexCoord"); mps = N(nt, "ShaderNodeMapping"); mps.inputs["Scale"].default_value = (.3, .3, .3); L(nt, tcs.outputs["Object"], mps.inputs[0])
ims = N(nt, "ShaderNodeTexImage", projection="BOX"); ims.image = bpy.data.images.load(TEXS + "clay_plaster/clay_plaster_diff_2k.jpg", check_existing=True); L(nt, mps.outputs[0], ims.inputs[0])
L(nt, mixc(nt, 1.0, ims.outputs[0], rgba("#d9c09a"), "MULTIPLY"), bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .9
m_wh = bpy.data.materials.new("DR_chapel_white"); m_wh.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba("#efe9dc")
def prism(name, poly, z0, h, mat):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in poly]
    try: f = bm.faces.new(vs)
    except ValueError: bm.free(); return None
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, h))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free(); me_.materials.append(mat)
    ob = bpy.data.objects.new(name, me_); SCC.objects.link(ob); return ob
for i, f_ in enumerate(geo.get("landmark_buildings", [])):
    p = f_["p"][:-1] if f_["p"][0] == f_["p"][-1] else f_["p"]
    zc = min(terrain_z(x, y) for x, y in p) - 3
    prism(f"DR_sc_{i}", p, zc, 13 if "Fort" in f_["tags"].get("name", "") else 9, m_st)
lm = geo["landmarks"]
fx, fy = lm["fort_santa_cruz"]["x"], lm["fort_santa_cruz"]["y"]; fz = terrain_z(fx, fy)
# fort : enceinte polygonale à bastions
pts = []
for k in range(7):
    a = k / 7 * math.tau; r = 42 if k % 2 else 30
    pts.append((fx + math.cos(a) * r, fy + math.sin(a) * r))
prism("DR_sc_fort", pts, fz - 6, 18, m_st)
prism("DR_sc_keep", [(fx - 10, fy - 8), (fx + 10, fy - 8), (fx + 10, fy + 8), (fx - 10, fy + 8)], fz, 22, m_st)
cx_, cy_ = lm["chapelle_santa_cruz"]["x"], lm["chapelle_santa_cruz"]["y"]; cz = terrain_z(cx_, cy_)
prism("DR_sc_nave", [(cx_ - 15, cy_ - 6), (cx_ + 15, cy_ - 6), (cx_ + 15, cy_ + 6), (cx_ - 15, cy_ + 6)], cz - 2, 14, m_wh)
prism("DR_sc_tower", [(cx_ + 15, cy_ - 4), (cx_ + 23, cy_ - 4), (cx_ + 23, cy_ + 4), (cx_ + 15, cy_ + 4)], cz - 2, 32, m_wh)
prism("DR_sc_tower2", [(cx_ + 16.5, cy_ - 2.5), (cx_ + 21.5, cy_ - 2.5), (cx_ + 21.5, cy_ + 2.5), (cx_ + 16.5, cy_ + 2.5)], cz + 30, 8, m_wh)
prism("DR_sc_statue", [(cx_ + 18.6, cy_ - .7), (cx_ + 19.4, cy_ - .7), (cx_ + 19.4, cy_ + .7), (cx_ + 18.6, cy_ + .7)], cz + 38, 6, m_st)

# ------------------------------------------------------------------ pinèdes (Poly Haven pine_tree_01), deux arbres par point
PINE = bpy.data.collections.new("DR_pine_src")
with bpy.data.libraries.load(MODELS + "pine_tree_01/pine_tree_01_1k.blend", link=False) as (src, dst):
    dst.objects = list(src.objects)
for ob in dst.objects:
    if ob and ob.type == "MESH": PINE.objects.link(ob)
sc.collection.children.link(PINE)
lc = bpy.context.view_layer.layer_collection.children.get(PINE.name)
if lc: lc.exclude = True
P = np.load(os.path.join(A.data, "pines.npy"))
pp = []
for x, y, zz in P:
    for _ in range(2):
        xx, yy = x + rnd.uniform(-4, 4), y + rnd.uniform(-4, 4)
        pp.append((xx, yy, terrain_z(xx, yy) - .3))
pm = bpy.data.meshes.new("DR_pines_pts"); pm.vertices.add(len(pp)); pm.vertices.foreach_set("co", [c for p_ in pp for c in p_])
po = bpy.data.objects.new("DR_pines", pm); W.objects.link(po)
ng = bpy.data.node_groups.new("DR_pines_GN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
ci = ng.nodes.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = PINE; ci.inputs["Reset Children"].default_value = True; ci.transform_space = "ORIGINAL"
io = ng.nodes.new("GeometryNodeInstanceOnPoints")
rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (0, 0, 6.28)
rs = ng.nodes.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; fin = [i for i in rs.inputs if i.type == "VALUE" and i.name in ("Min", "Max")]; fin[0].default_value = .7; fin[1].default_value = 1.25
ng.links.new(gi.outputs[0], io.inputs["Points"]); ng.links.new(ci.outputs[0], io.inputs["Instance"])
ng.links.new(rv.outputs[0], io.inputs["Rotation"]); ng.links.new([o for o in rs.outputs if o.type == "VALUE"][0], io.inputs["Scale"]); ng.links.new(io.outputs[0], go.inputs[0])
po.modifiers.new("pines", "NODES").node_group = ng

# ------------------------------------------------------------------ lumière : ciel physique doré (skill blender-time-of-day)
import scene_mood
heading = (A.sun_bearing - (geo["bearing"] + 90.0)) % 360       # +Y = azimut 81,4°
mood = scene_mood.run(time="golden", elevation=A.sun_elev, heading=heading)
print("mood", json.dumps(mood)[:400])
# lumière de fin d'après-midi oranaise : soleil réchauffé (ambre), le ciel garde son bleu
for ob_ in bpy.data.objects:
    if ob_.type == "LIGHT" and ob_.data.type == "SUN":
        c0 = ob_.data.color; w_ = (1.0, .74, .48)
        ob_.data.color = tuple(c0[i] * (1 - A.warm) + w_[i] * A.warm for i in range(3))
        ob_.data.energy *= 1.0 + .35 * A.warm      # compense la perte de luminance du filtre chaud

# ------------------------------------------------------------------ brume de distance : ciel évalué dans la direction du regard
sky = next((n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY"), None)
def add_haze(mat, vis=A.visibility, near=0.0):
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].links or "DR_haze" in nt.nodes: return False
    src = out.inputs["Surface"].links[0].from_socket
    cam = N(nt, "ShaderNodeCameraData")
    d = N(nt, "ShaderNodeMath", operation="SUBTRACT"); L(nt, cam.outputs["View Distance"], d.inputs[0]); d.inputs[1].default_value = near
    k = N(nt, "ShaderNodeMath", operation="DIVIDE"); L(nt, d.outputs[0], k.inputs[0]); k.inputs[1].default_value = -vis
    e = N(nt, "ShaderNodeMath", operation="EXPONENT"); L(nt, k.outputs[0], e.inputs[0])
    f = N(nt, "ShaderNodeMath", operation="SUBTRACT", use_clamp=True); f.inputs[0].default_value = 1.0; L(nt, e.outputs[0], f.inputs[1])
    f2 = N(nt, "ShaderNodeMath", operation="MULTIPLY", use_clamp=True); L(nt, f.outputs[0], f2.inputs[0]); f2.inputs[1].default_value = .92
    em = N(nt, "ShaderNodeEmission"); em.name = "DR_haze"
    if sky is not None:
        s2 = nt.nodes.new("ShaderNodeTexSky")
        for p_ in ("sky_type", "sun_elevation", "sun_rotation", "altitude", "air_density", "aerosol_density", "ozone_density", "sun_size", "sun_intensity", "sun_disc"):
            if hasattr(sky, p_):
                try: setattr(s2, p_, getattr(sky, p_))
                except Exception: pass
        s2.sun_disc = False
        lp = N(nt, "ShaderNodeNewGeometry"); neg = N(nt, "ShaderNodeVectorMath", operation="SCALE"); neg.inputs["Scale"].default_value = -1
        L(nt, lp.outputs["Incoming"], neg.inputs[0]); L(nt, neg.outputs[0], s2.inputs[0])
        # vers l'horizon : la brume prend la couleur du ciel juste au-dessus de l'horizon
        L(nt, mixc(nt, 1.0, s2.outputs[0], (1.04, .96, .86, 1), "MULTIPLY"), em.inputs["Color"])
        bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
        em.inputs["Strength"].default_value = bg.inputs["Strength"].default_value if bg else 1.0
    else:
        em.inputs["Color"].default_value = rgba("#e8c79a")
    ms = N(nt, "ShaderNodeMixShader"); L(nt, f2.outputs[0], ms.inputs[0]); L(nt, src, ms.inputs[1]); L(nt, em.outputs[0], ms.inputs[2])
    L(nt, ms.outputs[0], out.inputs["Surface"]); return True
hazed = 0
for mt in bpy.data.materials:
    if mt.name.startswith(("DR_glass", "DR_cloud", "DR_veil")) or not mt.node_tree: continue
    hazed += add_haze(mt, near=150.0)

# ------------------------------------------------------------------ nuages : couche marine à l'ouest + voile de transition
def cloud_mat(name, feat_m, cover, dens, zlo, zhi, fade=None):
    """Nuage volumique : bruit en coordonnées monde (formes isotropes, en mètres), base plate, sommets bourgeonnants,
    densité ramenée à zéro sur les bords de la boîte (aucune arête visible)."""
    m = bpy.data.materials.new(name); nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = N(nt, "ShaderNodeOutputMaterial"); pv = N(nt, "ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (1, 1, 1, 1); pv.inputs["Anisotropy"].default_value = .45
    tc = N(nt, "ShaderNodeTexCoord"); sp = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Object"], sp.inputs[0])
    geo_ = N(nt, "ShaderNodeNewGeometry")
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / feat_m, 1 / feat_m, 1.7 / feat_m)
    L(nt, geo_.outputs["Position"], mp.inputs[0])
    n1 = N(nt, "ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.0; n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = .6
    n1.inputs["Lacunarity"].default_value = 2.1; L(nt, mp.outputs[0], n1.inputs[0])
    h = mapr(nt, sp.outputs[2], zlo, zhi)
    hb = mapr(nt, h, 0, .1); ht = mapr(nt, h, .35, 1.0, 1, 0)
    prof = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, hb, prof.inputs[0]); L(nt, ht, prof.inputs[1])
    d = N(nt, "ShaderNodeMath", operation="SUBTRACT"); L(nt, n1.outputs[0], d.inputs[0]); d.inputs[1].default_value = cover
    d2 = N(nt, "ShaderNodeMath", operation="SUBTRACT"); L(nt, d.outputs[0], d2.inputs[0]); L(nt, mapr(nt, prof.outputs[0], 0, 1, .3, 0), d2.inputs[1])
    dd = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, d2.outputs[0], dd.inputs[0]); dd.inputs[1].default_value = dens * 12
    src = dd.outputs[0]
    for ax in (0, 1):   # bords de boîte
        ab = N(nt, "ShaderNodeMath", operation="ABSOLUTE"); L(nt, sp.outputs[ax], ab.inputs[0])
        fm = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, src, fm.inputs[0]); L(nt, mapr(nt, ab.outputs[0], .28, .49, 1, 0), fm.inputs[1]); src = fm.outputs[0]
    if fade:   # extinction de la couche vers l'est (la baie se dégage)
        ax, a0, a1 = fade
        fm = N(nt, "ShaderNodeMath", operation="MULTIPLY"); L(nt, src, fm.inputs[0]); L(nt, mapr(nt, sp.outputs[ax], a0, a1, 1, 0), fm.inputs[1]); src = fm.outputs[0]
    cl = N(nt, "ShaderNodeMath", operation="MINIMUM"); L(nt, src, cl.inputs[0]); cl.inputs[1].default_value = dens
    mx = N(nt, "ShaderNodeMath", operation="MAXIMUM"); L(nt, cl.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = 0
    L(nt, mx.outputs[0], pv.inputs["Density"]); L(nt, pv.outputs[0], out.inputs["Volume"])
    return m
def cloud_box(name, cx, cy, z0, z1, sx, sy, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, (z0 + z1) / 2))
    ob = bpy.context.active_object; ob.name = name; ob.scale = (sx, sy, z1 - z0)
    for c_ in ob.users_collection: c_.objects.unlink(ob)
    W.objects.link(ob); ob.data.materials.append(mat)
    ob.visible_shadow = True
    return ob
# couche marine (en coordonnées objet : le cube unité est mis à l'échelle → coordonnées locales -0,5..0,5)
CL0, CL1 = 1450.0, 2350.0
cm_ = cloud_mat("DR_cloud_deck", 900.0, .5, .045, -.5, .5, fade=(1, .1, .3))
cloud_box("DR_clouds", -2500, -12500, CL0, CL1, 16000, 13000, cm_)
# voile de transition (nuage bas traversé juste avant le quartier)
vm = cloud_mat("DR_veil", 160.0, .5, .010, -.5, .5)
veil = cloud_box("DR_veil", -330, -1350, 120, 620, 900, 1100, vm)
veil.visible_shadow = False   # voile mince : pas d'ombre portée sur le quartier

# ------------------------------------------------------------------ caméra du vol
hero = bpy.data.objects.get("CAM_hero")
H_LOC = Vector((-30.0, -46.0, 15.5)); H_LOOK = Vector((0.6, 7.0, 13.0))
F = A.frames
def ll(bearing, dist, zz):
    h = math.radians(bearing - geo["bearing"] - 90.0)
    return Vector((math.sin(h) * dist, math.cos(h) * dist, zz))
# points de passage : (image, position, point visé, focale)
SCX, SCY = lm["chapelle_santa_cruz"]["x"], lm["chapelle_santa_cruz"]["y"]
KEYS = [
    (1,   ll(281, 16500, 3050), ll(95, 9000, 1500), 30),       # au-dessus de la mer de nuages, vers Oran
    (26,  ll(277, 12800, 2450), ll(95, 6000, 400), 30),        # on plonge vers la couche
    (40,  ll(274, 10800, 1750), ll(92, 3000, 0), 30),          # dans les nuages
    (54,  ll(272, 8800, 1180), Vector((0, 0, -60)), 28),       # sous la couche : la baie apparaît
    (78,  Vector((SCX - 420, SCY - 900, 760)), Vector((60, 120, -40)), 28),   # au nord de Santa Cruz
    (98,  Vector((-520, -2350, 470)), Vector((0, 0, 20)), 28), # vers Haï Seddikia, dans le voile
    (112, Vector((-210, -640, 170)), Vector((0, 4, 18)), 26),  # sortie du voile au-dessus du quartier
    (128, Vector((-90, -190, 62)), Vector((0, 6, 15)), 25),
    (F,   H_LOC.copy(), H_LOOK.copy(), 24),                    # cadrage exact de la photo de façade
]
def catmull(ps, t):
    p0, p1, p2, p3 = ps
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
def sample(frame, idx):
    for k in range(len(KEYS) - 1):
        f0, f1 = KEYS[k][0], KEYS[k + 1][0]
        if f0 <= frame <= f1:
            u = (frame - f0) / max(1, f1 - f0)
            u = u * u * (3 - 2 * u) if k == len(KEYS) - 2 else u      # ralentissement à l'arrivée
            g = lambda j: KEYS[max(0, min(len(KEYS) - 1, j))][idx]
            if idx == 3: return g(k) + (g(k + 1) - g(k)) * u
            return catmull((g(k - 1), g(k), g(k + 1), g(k + 2)), u)
    return KEYS[-1][idx]
cd = bpy.data.cameras.new("DR_cam"); cd.sensor_width = 36; cd.clip_start = .5; cd.clip_end = 250000
cam = bpy.data.objects.new("DR_cam", cd); sc.collection.objects.link(cam)
for fr in range(1, F + 1):
    p = sample(fr, 1); tgt = sample(fr, 2)
    cam.location = p
    cam.rotation_euler = (tgt - p).to_track_quat("-Z", "Y").to_euler()
    cd.lens = sample(fr, 3)
    w = max(0.0, (fr - (F - 22)) / 22.0); cd.shift_y = .05 * w * w * (3 - 2 * w)
    cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_euler", frame=fr)
    cd.keyframe_insert("lens", frame=fr); cd.keyframe_insert("shift_y", frame=fr)
# dernière image = CAM_hero à l'identique
if hero:
    cam.location = hero.location.copy(); cam.rotation_euler = hero.rotation_euler.copy(); cd.lens = hero.data.lens; cd.shift_y = hero.data.shift_y
    cam.keyframe_insert("location", frame=F); cam.keyframe_insert("rotation_euler", frame=F); cd.keyframe_insert("lens", frame=F); cd.keyframe_insert("shift_y", frame=F)
sc.camera = cam; sc.frame_start = 1; sc.frame_end = F

# ------------------------------------------------------------------ rendu (skill blender-rendering)
sc.render.engine = "CYCLES"; cy = sc.cycles
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "ONEAPI"; prefs.refresh_devices()
    for dv in prefs.devices: dv.use = dv.type != "CPU"
    cy.device = "GPU"
except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = 100
cy.samples = 64; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.adaptive_min_samples = 16
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
try: cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
except TypeError: pass
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 4; cy.volume_bounces = 8; cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 8.0; cy.use_light_tree = True
sc.render.use_persistent_data = True
sc.render.film_transparent = False
sc.view_settings.exposure = sc.view_settings.exposure + A.exposure
try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
except TypeError: pass
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"terrain_verts": nx * ny, "pines": len(pp), "hazed_materials": hazed, "frames": F,
                               "cam_start": list(KEYS[0][1]), "sun_heading": heading}))
