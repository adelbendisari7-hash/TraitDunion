"""Bibliothèque des intérieurs détaillés (Blender 5.3, Cycles).
Repère : plan (px de 0 à 14,80 depuis le mitoyen gauche, py vers l'arrière depuis la rue, h altitude)
-> Blender X = px − 7,40, Y = py, Z = h. Toutes les pièces sont modélisées à l'échelle réelle (mètres).
"""
import bpy, bmesh, math, os, random, json
from mathutils import Vector, Matrix, Euler

ASSETS = "C:/Users/Adel/Desktop/immobillier/blender-assets/"
TEX = ASSETS + "textures/"
MOD = ASSETS + "models/"
rnd = random.Random(7)
HALF = 7.4


def P(px, py, h=0.0):
    return Vector((px - HALF, py, h))


def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1.0,)


# ------------------------------------------------------------------ collections
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


CUR = {"coll": None}


def link(ob, c=None):
    (c or CUR["coll"] or bpy.context.scene.collection).objects.link(ob)
    return ob


# ------------------------------------------------------------------ matières
_IM = {}


def img(path, color=True):
    k = (path, color)
    if k not in _IM:
        im = bpy.data.images.load(path, check_existing=True)
        im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        _IM[k] = im
    return _IM[k]


def _N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def mat_tex(name, tex, size=1.0, tint=None, mix=1.0, contrast=0.45, rough=(0.45, 0.75), nstr=1.0, rot=0.0,
            coat=0.0, sheen=0.0, sheen_tint=None, bright=1.0, trans=0.0, disp_bump=0.0):
    """Matière PBR (textures 2K Poly Haven) sur UV en mètres : couleur (originale ou reteintée par la
    luminance), rugosité remappée, carte de normales OpenGL."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = m.node_tree
    m["jp"] = json.dumps(dict(kind="tex", tex=tex, size=size, tint=tint, mix=mix, contrast=contrast, rough=list(rough), nstr=nstr, bright=bright, trans=trans, coat=coat, sheen=sheen))
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    L = nt.links.new
    base = f"{TEX}{tex}/{tex}"
    tc = _N(nt, "ShaderNodeTexCoord")
    mp = _N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1)
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    d = _N(nt, "ShaderNodeTexImage", image=img(base + "_diff_2k.jpg")); L(mp.outputs[0], d.inputs[0])
    col = d.outputs["Color"]
    if tint:
        bw = _N(nt, "ShaderNodeRGBToBW"); L(d.outputs["Color"], bw.inputs[0])
        lum = _N(nt, "ShaderNodeMapRange"); L(bw.outputs[0], lum.inputs["Value"])
        lum.inputs["From Min"].default_value = .1; lum.inputs["From Max"].default_value = .9
        lum.inputs["To Min"].default_value = 1 - contrast / 2; lum.inputs["To Max"].default_value = 1 + contrast / 2
        tm = _N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); tm.inputs[0].default_value = 1
        tm.inputs[6].default_value = srgb(tint); L(lum.outputs["Result"], tm.inputs[7])
        mx = _N(nt, "ShaderNodeMix", data_type="RGBA"); mx.inputs[0].default_value = mix
        L(d.outputs["Color"], mx.inputs[6]); L(tm.outputs[2], mx.inputs[7]); col = mx.outputs[2]
    if bright != 1.0:
        hs = _N(nt, "ShaderNodeHueSaturation"); hs.inputs["Value"].default_value = bright; L(col, hs.inputs["Color"]); col = hs.outputs[0]
    L(col, b.inputs["Base Color"])
    r = _N(nt, "ShaderNodeTexImage", image=img(base + "_rough_2k.jpg", False)); L(mp.outputs[0], r.inputs[0])
    rr = _N(nt, "ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough[0]; rr.inputs["To Max"].default_value = rough[1]
    L(r.outputs["Color"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    nf = base + "_nor_gl_2k.png"
    if not os.path.exists(nf): nf = base + "_nor_gl_2k.jpg"
    if os.path.exists(nf) and nstr > 0:
        n = _N(nt, "ShaderNodeTexImage", image=img(nf, False)); L(mp.outputs[0], n.inputs[0])
        nm = _N(nt, "ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr
        L(n.outputs["Color"], nm.inputs["Color"]); L(nm.outputs["Normal"], b.inputs["Normal"])
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .25
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .5
        if sheen_tint: b.inputs["Sheen Tint"].default_value = srgb(sheen_tint)
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        if "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    return m


def mat_plain(name, hexc, rough=0.5, metal=0.0, coat=0.0, trans=0.0, emit=None, emit_s=0.0, thin=False, alpha=1.0, ior=1.5):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    m["jp"] = json.dumps(dict(kind="plain", hexc=hexc, rough=rough, metal=metal, coat=coat, trans=trans, emit=emit, emit_s=emit_s, alpha=alpha))
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["IOR"].default_value = ior
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .08
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        if thin and "Thin Wall" in b.inputs: b.inputs["Thin Wall"].default_value = True
    if emit:
        b.inputs["Emission Color"].default_value = srgb(emit); b.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1: b.inputs["Alpha"].default_value = alpha; m.surface_render_method = "BLENDED"
    return m


def mat_zellige(name, hexc, tile=0.1, grout="#d9d2c5"):
    """Carreaux artisanaux émaillés : teinte et planéité légèrement différentes d'un carreau à l'autre,
    joints mats en retrait."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = m.node_tree; L = nt.links.new
    m["jp"] = json.dumps(dict(kind="zellige", hexc=hexc, tile=tile, grout=grout))
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = _N(nt, "ShaderNodeTexCoord")
    br = _N(nt, "ShaderNodeTexBrick", offset=0.0, squash=1.0)
    br.inputs["Scale"].default_value = 1 / tile; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = .03; br.inputs["Mortar Smooth"].default_value = .3
    br.inputs["Bias"].default_value = 0
    c = srgb(hexc)
    br.inputs["Color1"].default_value = tuple(min(1, v * 1.08) for v in c[:3]) + (1,)
    br.inputs["Color2"].default_value = tuple(v * .86 for v in c[:3]) + (1,)
    br.inputs["Mortar"].default_value = srgb(grout)
    L(tc.outputs["UV"], br.inputs["Vector"])
    # ondulation de l'émail et variations de ton
    no = _N(nt, "ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 18; no.inputs["Detail"].default_value = 4
    L(tc.outputs["UV"], no.inputs["Vector"])
    mixc = _N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="OVERLAY"); mixc.inputs[0].default_value = .25
    L(br.outputs["Color"], mixc.inputs[6]); L(no.outputs["Color"], mixc.inputs[7])
    L(mixc.outputs[2], b.inputs["Base Color"])
    rg = _N(nt, "ShaderNodeMapRange"); rg.inputs["To Min"].default_value = .08; rg.inputs["To Max"].default_value = .85
    L(br.outputs["Fac"], rg.inputs["Value"]); L(rg.outputs["Result"], b.inputs["Roughness"])
    hb = _N(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); hb.inputs[1].default_value = -1; hb.inputs[2].default_value = 1
    L(br.outputs["Fac"], hb.inputs[0])
    h2 = _N(nt, "ShaderNodeMath", operation="ADD"); L(hb.outputs[0], h2.inputs[0])
    nf = _N(nt, "ShaderNodeMath", operation="MULTIPLY"); nf.inputs[1].default_value = .15; L(no.outputs["Fac"], nf.inputs[0]); L(nf.outputs[0], h2.inputs[1])
    bp = _N(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = .6; bp.inputs["Distance"].default_value = .002
    L(h2.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = .3; b.inputs["Coat Roughness"].default_value = .05
    return m


# ------------------------------------------------------------------ UV en mètres, fil du bois
def uv_box(me, grain=None):
    """Coordonnées de texture à l'échelle réelle (1 unité = 1 m). Pour le bois, le fil (axe V de la
    texture) suit `grain` ('x', 'y', 'z') ou, par défaut, la plus grande dimension de l'objet."""
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    if grain is None:
        xs = [v.co for v in bm.verts]
        if xs:
            dims = [max(c[i] for c in xs) - min(c[i] for c in xs) for i in range(3)]
            g = dims.index(max(dims))
        else:
            g = 0
    else:
        g = "xyz".index(grain)
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        ax = [i for i in range(3) if i != a]
        if g in ax:
            v_ax = g; u_ax = ax[0] if ax[1] == g else ax[1]
        else:
            u_ax, v_ax = ax
        for l in f.loops:
            l[uvl].uv = (l.vert.co[u_ax], l.vert.co[v_ax])
    bm.to_mesh(me); bm.free()


# ------------------------------------------------------------------ maillages
def finish(ob, bevel=0.0, seg=3, wn=True, smooth=True, angle=35):
    me = ob.data
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if bevel:
        bv = ob.modifiers.new("Biseau", "BEVEL"); bv.width = bevel; bv.segments = seg
        bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(angle); bv.use_clamp_overlap = True
        bv.harden_normals = True; bv.miter_outer = "MITER_ARC"
    if wn:
        w = ob.modifiers.new("Normales", "WEIGHTED_NORMAL"); w.keep_sharp = True; w.weight = 50
    return ob


def obj_from_bm(name, bm, mat, grain=None, bevel=0.0, seg=3, uv=True, smooth=True, c=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if uv: uv_box(me, grain)
    if isinstance(mat, (list, tuple)):
        for mm in mat: me.materials.append(mm)
    elif mat: me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me), c)
    return finish(ob, bevel, seg, smooth=smooth)


def bm_box(bm, x0, y0, z0, x1, y1, z1):
    r = bmesh.ops.create_cube(bm, size=1)
    for v in r["verts"]:
        v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    return r["verts"]


def box(name, x0, y0, z0, x1, y1, z1, mat, bevel=0.003, seg=3, grain=None, c=None):
    """Boîte en coordonnées Blender (déjà converties), biseautée."""
    bm = bmesh.new(); bm_box(bm, x0, y0, z0, x1, y1, z1)
    return obj_from_bm(name, bm, mat, grain, bevel, seg, c=c)


def boxes(name, lst, mat, bevel=0.003, seg=3, grain=None, c=None):
    bm = bmesh.new()
    for b in lst: bm_box(bm, *b)
    return obj_from_bm(name, bm, mat, grain, bevel, seg, c=c)


def taper_leg(bm, x, y, z0, z1, w0, w1):
    """Pied carré effilé (w0 en haut, w1 en bas), centré en (x, y)."""
    vs = []
    for z, w in ((z0, w1), (z1, w0)):
        h = w / 2
        vs.append([bm.verts.new((x + dx * h, y + dy * h, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    a, t = vs
    bm.faces.new(a[::-1]); bm.faces.new(t)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((a[i], a[j], t[j], t[i]))


def cyl(name, x, y, z0, z1, r, mat, seg=48, bevel=0.002, r_top=None, c=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r_top if r_top is not None else r, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, (z0 + z1) / 2))
    return obj_from_bm(name, bm, mat, "z", bevel, 2, c=c)


def soft(ob, level=2, render=3):
    s = ob.modifiers.new("Subdiv", "SUBSURF"); s.levels = level; s.render_levels = render
    return ob


def displace_noise(ob, strength=0.006, size=0.08, name="Froissé"):
    t = bpy.data.textures.get(name) or bpy.data.textures.new(name, "CLOUDS")
    t.noise_scale = size; t.noise_depth = 2
    d = ob.modifiers.new("Relief", "DISPLACE"); d.texture = t; d.strength = strength; d.mid_level = .5
    return ob


def parent_group(name, objs, loc=(0, 0, 0), rot_z=0.0, c=None):
    """Regroupe des objets construits autour de l'origine, puis place et oriente l'ensemble."""
    e = link(bpy.data.objects.new(name, None), c)
    e.empty_display_size = .2
    for o in objs:
        o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, rot_z)
    return e


# ------------------------------------------------------------------ modèles Poly Haven
def gltf(mid, loc, rot_z=0.0, scale=1.0, c=None):
    d = MOD + mid + "/"
    f = next((d + x for x in os.listdir(d) if x.endswith(".gltf")), None)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    tops = [o for o in new if o.parent is None or o.parent not in new]
    e = link(bpy.data.objects.new("M_" + mid, None), c)
    for o in new:
        for cc in list(o.users_collection): cc.objects.unlink(o)
        link(o, c)
    for o in tops: o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (scale,) * 3
    return e


# ------------------------------------------------------------------ tissu simulé
def cloth_sim(ob, colliders, frames=40, mass=0.25, stiff=8, quality=6, pin_group=None, shrink=0.0, pressure=0.0, self_col=False):
    """Simule le drapé d'un tissu sur des objets de collision, puis fige le résultat."""
    sc = bpy.context.scene
    for o in colliders:
        if not any(m.type == "COLLISION" for m in o.modifiers):
            cm = o.modifiers.new("Collision", "COLLISION")
            o.collision.thickness_outer = .004; o.collision.cloth_friction = 8
    cl = ob.modifiers.new("Tissu", "CLOTH"); s = cl.settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = stiff; s.compression_stiffness = stiff
    s.shear_stiffness = stiff * .6; s.bending_stiffness = .4
    s.air_damping = 1.5
    if shrink: s.shrink_min = shrink
    if pressure:
        s.use_pressure = True; s.uniform_pressure_force = pressure
    if pin_group: s.vertex_group_mass = pin_group
    cl.collision_settings.distance_min = .004
    cl.collision_settings.use_self_collision = self_col
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    ob.modifiers.clear()
    old = ob.data; ob.data = me; bpy.data.meshes.remove(old)
    sc.frame_set(1)
    for o in colliders:
        for m in [m for m in o.modifiers if m.type == "COLLISION"]: o.modifiers.remove(m)
    return ob


def grid(name, x0, y0, x1, y1, z, nx, ny, mat, c=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=.5)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + .5) * (x1 - x0); v.co.y = y0 + (v.co.y + .5) * (y1 - y0); v.co.z = z
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    uv_box(me, "y")
    me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me), c)
    for p in me.polygons: p.use_smooth = True
    return ob
