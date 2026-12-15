# Couronne lointaine (1,4 à 3,5 km) : volumes simples posés sur les zones bâties de l'image satellite,
# à la hauteur réelle du terrain. Vus d'avion et à travers la brume, ils prolongent le tissu urbain jusqu'à l'horizon.
# Usage : run_in_blender.py --blend drone.blend far_city.py -- --data DIR(oran) --r0 1400 --r1 3500 --save drone.blend
import bpy, sys, json, math, random, os, argparse
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--r0", type=float, default=1400.0)
ap.add_argument("--r1", type=float, default=3500.0); ap.add_argument("--save")
A = ap.parse_args(argv)
geo = json.load(open(os.path.join(A.data, "scene_geo.json"), encoding="utf-8"))
T = geo["terrain"]; SEA = geo["sea_level_local"]
Z = np.load(os.path.join(A.data, "terrain_z.npy"))
ny, nx = Z.shape
def tz(x, y):
    j = (x - T["x0"]) / (T["x1"] - T["x0"]) * (nx - 1); i = (y - T["y0"]) / (T["y1"] - T["y0"]) * (ny - 1)
    j0, i0 = int(j), int(i); fj, fi = j - j0, i - i0
    return float(Z[i0, j0] * (1 - fj) * (1 - fi) + Z[i0, j0 + 1] * fj * (1 - fi) + Z[i0 + 1, j0] * (1 - fj) * fi + Z[i0 + 1, j0 + 1] * fj * fi)
img = bpy.data.images.get("sat_local.jpg") or bpy.data.images.load(os.path.join(A.data, "sat_local.jpg"), check_existing=True)
W_, H_ = img.size
px = np.empty(W_ * H_ * img.channels, np.float32); img.pixels.foreach_get(px)
px = px.reshape(H_, W_, img.channels)        # Blender : ligne 0 = bas de l'image = Y min
def sat(x, y):
    u = (x - T["x0"]) / (T["x1"] - T["x0"]); v = (y - T["y0"]) / (T["y1"] - T["y0"])
    if not (0 <= u < 1 and 0 <= v < 1): return None
    # moyenne 3×3 (≈ 20 m) pour juger du caractère bâti
    i = int(v * (H_ - 1)); j = int(u * (W_ - 1))
    return px[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2, :3].reshape(-1, 3).mean(axis=0)

rnd = random.Random(31)
TINTS = ["#f1ece2", "#ece3d2", "#e8dcc4", "#e3d1b2", "#d9c19c", "#efe6dc", "#e6d6c6", "#dcd4c8", "#f3efe8", "#d8c3a5"]
def rgba(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)
verts, faces, mats, tints = [], [], [], []
def box(cx, cy, w, d, ang, z0, z1, tint, mw=0, mr=1, ox=0.0, oy=0.0):
    """Pavé tourné de `ang` autour de (cx, cy) ; (ox, oy) = coin bas-gauche dans le repère local."""
    ca, sa = math.cos(ang), math.sin(ang)
    b_ = len(verts)
    for z_ in (z0, z1):
        for lx, ly in ((ox, oy), (ox + w, oy), (ox + w, oy + d), (ox, oy + d)):
            verts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z_))
    for k in range(4):
        k2 = (k + 1) % 4
        faces.append((b_ + k, b_ + k2, b_ + 4 + k2, b_ + 4 + k)); mats.append(mw); tints.append(tint)
    faces.append((b_ + 4, b_ + 5, b_ + 6, b_ + 7)); mats.append(mr); tints.append(tint)
n = 0
TILE = 350.0; step = 15.0
# quartiers de 350 m, chacun avec sa propre orientation et sa trame d'îlots (pas de rues parallèles sur des kilomètres)
for tx in np.arange(-A.r1, A.r1, TILE):
    for ty in np.arange(-A.r1, A.r1, TILE):
        ang = math.radians(rnd.uniform(-28, 28)); ca, sa = math.cos(ang), math.sin(ang)
        cx0, cy0 = tx + TILE / 2, ty + TILE / 2
        ncell = int(TILE * 1.5 / step)
        cs = set(); k_ = rnd.randrange(5)
        while k_ < 2 * ncell: cs.add(k_); k_ += rnd.choice([3, 4, 5, 5, 6, 7])
        rs = set(); k_ = rnd.randrange(5)
        while k_ < 2 * ncell: rs.add(k_); k_ += rnd.choice([3, 4, 5, 6, 6, 8])
        for i in range(2 * ncell):
            for j in range(2 * ncell):
                if i in cs or j in rs: continue
                lx = (i - ncell) * step + rnd.uniform(-.4, .4); ly = (j - ncell) * step + rnd.uniform(-.4, .4)
                w = rnd.uniform(13.4, 15.2); d = rnd.uniform(13.4, 15.2)
                mx_, my_ = lx + w / 2, ly + d / 2
                x = cx0 + mx_ * ca - my_ * sa; y = cy0 + mx_ * sa + my_ * ca          # centre du bâtiment
                if not (tx <= x < tx + TILE and ty <= y < ty + TILE): continue
                r = math.hypot(x, y)
                if r > A.r1 or r < 60: continue
                if r < A.r0 and abs(tz(x, y)) < .5: continue      # plateau : immeubles détaillés
                c = sat(x, y)
                if c is None: continue
                rr, gg, bb = c; lum = .3 * rr + .59 * gg + .11 * bb
                if (gg > rr * 1.04 and gg > bb * 1.08) or lum < .12 or lum > .9: continue
                z0 = tz(x, y)
                if z0 < SEA + 3: continue
                if abs(tz(x + 8, y) - tz(x - 8, y)) > 6 or abs(tz(x, y + 8) - tz(x, y - 8)) > 6: continue
                if rnd.random() < .07: continue
                edge = min(1.0, (A.r1 - r) / 900.0)
                if rnd.random() > edge: continue
                h = (4.0 + rnd.choice([2, 2, 3, 3, 4, 4, 4, 5, 5, 6, 7]) * 3.06) * (.6 + .4 * edge)
                pt = rgba(rnd.choice(TINTS)); kk = .45 + .3 * (1 - edge)
                sc_ = [min(1.0, float(v) * 1.45) for v in c]
                tint = tuple(pt[q] * (1 - kk) + sc_[q] * kk for q in range(3)) + (1.0,)
                box(x, y, w, d, ang, z0 - 1.5, z0 + h, tint, ox=-w / 2, oy=-d / 2)
                top = z0 + h
                if rnd.random() < .7:
                    box(x, y, 3, 3, ang, top, top + 2.7, tint, ox=rnd.choice([-w / 2 + .6, w / 2 - 3.6]), oy=rnd.choice([-d / 2 + .6, d / 2 - 3.6]))
                for _ in range(rnd.choice([0, 1, 1, 2, 3])):
                    box(x, y, 1.1, 1.1, ang, top, top + 1.3, (.86, .86, .84, 1.0), 2, 2, ox=rnd.uniform(-w / 2 + 1, w / 2 - 2), oy=rnd.uniform(-d / 2 + 1, d / 2 - 2))
                n += 1
me = bpy.data.meshes.new("DR_farcity")
me.from_pydata(verts, [], faces); me.update()
me.polygons.foreach_set("material_index", np.array(mats, dtype=np.int32))
at = me.attributes.new("tint", "FLOAT_COLOR", "FACE")
at.data.foreach_set("color", np.array(tints, dtype=np.float32).ravel())

# façade lointaine : copie de l'enduit (salissures et brume conservées) + fenêtres et volets procéduraux
fw = bpy.data.materials["DR_wall"].copy(); fw.name = "DR_farwall"
nt = fw.node_tree
bsdf = next(n_ for n_ in nt.nodes if n_.type == "BSDF_PRINCIPLED")
src = bsdf.inputs["Base Color"].links[0].from_socket
def M(op, a, b=None, clamp=False):
    m_ = nt.nodes.new("ShaderNodeMath"); m_.operation = op; m_.use_clamp = clamp
    for i_, v_ in enumerate((a, b)):
        if v_ is None: continue
        if isinstance(v_, (int, float)): m_.inputs[i_].default_value = v_
        else: nt.links.new(v_, m_.inputs[i_])
    return m_.outputs[0]
g_ = nt.nodes.new("ShaderNodeNewGeometry")
pp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g_.outputs["Position"], pp.inputs[0])
nn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g_.outputs["Normal"], nn.inputs[0])
fx = M("GREATER_THAN", M("ABSOLUTE", nn.outputs[0]), .5)                 # face tournée vers ±X → coordonnée horizontale = Y
u_ = M("ADD", M("MULTIPLY", pp.outputs[1], fx), M("MULTIPLY", pp.outputs[0], M("SUBTRACT", 1.0, fx)))
cu = M("DIVIDE", u_, 3.3); cz = M("DIVIDE", pp.outputs[2], 3.06)
fu = M("FRACT", cu); fz = M("FRACT", cz)
win = M("MULTIPLY", M("MULTIPLY", M("GREATER_THAN", fu, .27), M("LESS_THAN", fu, .73)),
        M("MULTIPLY", M("GREATER_THAN", fz, .3), M("LESS_THAN", fz, .8)))
win = M("MULTIPLY", win, M("LESS_THAN", M("ABSOLUTE", nn.outputs[2]), .5))   # jamais sur les toits
wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
cxyz = nt.nodes.new("ShaderNodeCombineXYZ")
nt.links.new(M("FLOOR", cu), cxyz.inputs[0]); nt.links.new(M("FLOOR", cz), cxyz.inputs[1])
nt.links.new(M("FLOOR", M("DIVIDE", M("ADD", pp.outputs[0], pp.outputs[1]), 40.0)), cxyz.inputs[2])
nt.links.new(cxyz.outputs[0], wn.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
cols = ["#23282c", "#2e3236", "#b9ab8f", "#d8d2c4", "#6e5038", "#3a3f3a", "#c9bfa9", "#1d2124"]
els = cr.color_ramp.elements
while len(els) < len(cols): els.new(.5)
for i_, h_ in enumerate(cols): els[i_].position = i_ / len(cols); els[i_].color = rgba(h_)
nt.links.new(wn.outputs["Value"], cr.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
nt.links.new(win, mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(cr.outputs[0], mx.inputs[7])
nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
mt = bpy.data.materials.get("DR_tank") or bpy.data.materials.get("DR_roof")
for m_ in (fw, bpy.data.materials.get("DR_roof"), mt):
    me.materials.append(m_)
ob = bpy.data.objects.new("DR_farcity", me)
col = bpy.data.collections.get("DR_CITY") or bpy.context.scene.collection
col.objects.link(ob)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save, compress=False)
print("@@JSON@@" + json.dumps({"far_buildings": n, "faces": len(faces)}))
