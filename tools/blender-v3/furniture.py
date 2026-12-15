"""Mobilier Japandi détaillé (chêne clair, lin, céramique), modélisé pièce par pièce.
Chaque fonction construit l'objet autour de l'origine (avant vers −Y, dessus vers +Z), puis le place
avec parent_group(loc, rot_z). Dimensions en mètres, d'après des meubles réels."""
import bpy, bmesh, math, random
from mathutils import Vector
from jlib import *  # noqa

rnd = random.Random(21)


class Mats:
    def __init__(self):
        self.oak = mat_tex("chene_blanc", "white_oak_veneer", 0.9, tint="#cfae86", mix=.55, contrast=.5, rough=(.38, .6), nstr=.6, coat=.15)
        self.oak_floor = mat_tex("parquet_chene", "wood_floor", 1.6, tint="#c9a47a", mix=.7, contrast=.55, rough=(.3, .5), nstr=.8, coat=.2)
        self.oak_dark = mat_tex("chene_fonce", "black_oak_veneer", 0.9, tint="#3b3631", mix=.6, contrast=.6, rough=(.4, .6), nstr=.6)
        self.linen = mat_tex("lin_avoine", "rough_linen", 0.35, tint="#d7c9b2", mix=1.0, contrast=.35, rough=(.82, .95), nstr=1.2, sheen=.6, sheen_tint="#ffffff")
        self.linen_white = mat_tex("lin_blanc", "rough_linen", 0.35, tint="#efe9df", mix=1.0, contrast=.25, rough=(.85, .95), nstr=1.0, sheen=.5)
        self.linen_sage = mat_tex("lin_sauge", "rough_linen", 0.35, tint="#9ea38f", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)
        self.linen_rust = mat_tex("lin_terre", "rough_linen", 0.35, tint="#b0846a", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)
        self.sheer = mat_tex("voilage", "rough_linen", 0.25, tint="#f3eee5", mix=1.0, contrast=.2, rough=(.9, 1.0), nstr=.6, trans=.55)
        self.wool = mat_tex("laine_tapis", "rough_linen", 0.12, tint="#d9cdb9", mix=1.0, contrast=.6, rough=(.9, 1.0), nstr=2.5, sheen=.9)
        self.wool_border = mat_tex("laine_bord", "rough_linen", 0.12, tint="#8d8070", mix=1.0, contrast=.6, rough=(.9, 1.0), nstr=2.5, sheen=.9)
        self.plaster = mat_tex("enduit_argile", "clay_plaster", 3.0, tint="#efe9df", mix=1.0, contrast=.1, rough=(.82, .95), nstr=.12)
        self.ceiling = mat_plain("plafond", "#f3f0ea", .9)
        self.terrazzo = mat_tex("terrazzo_clair", "terrazzo_tiles", 2.4, tint="#e8e2d8", mix=.85, contrast=.5, rough=(.2, .4), nstr=.5, coat=.3)
        self.counter = mat_tex("plan_quartz", "terrazzo_tiles", 0.9, tint="#efebe4", mix=.92, contrast=.35, rough=(.15, .3), nstr=.2, coat=.5)
        self.zellige = mat_zellige("zellige_blanc", "#ece6da", 0.1)
        self.paper = mat_plain("papier_lanterne", "#f5eee2", .85, trans=.35, thin=True, emit="#ffd8a8", emit_s=.05)
        self.paper_shade = mat_plain("abat_jour_lin", "#eee6d8", .9, trans=.5, thin=True, emit="#ffd8a8", emit_s=.1)
        self.black = mat_plain("metal_noir_mat", "#1d1d1c", .45, metal=1.0)
        self.black_paint = mat_plain("noir_mat", "#222120", .55)
        self.steel = mat_plain("inox_brosse", "#c9c9c6", .28, metal=1.0)
        self.glass_black = mat_plain("verre_noir", "#0b0b0c", .05, coat=1.0)
        self.screen = mat_plain("ecran", "#050607", .08, coat=.6)
        self.ceramic = mat_plain("ceramique_blanche", "#f2efe8", .2, coat=.5)
        self.ceramic_sand = mat_plain("gres_sable", "#c8b49a", .6)
        self.ceramic_dark = mat_plain("gres_brun", "#4f4339", .5)
        self.pages = mat_plain("pages", "#f1ebdd", .8)
        self.cord = self._paper_cord()
        self.glass = mat_plain("verre_clair", "#f4f8f8", .0, trans=1.0, ior=1.5)
        self.led = mat_plain("led_chaude", "#ffe2b8", .5, emit="#ffd7a3", emit_s=12)
        self.felt = mat_plain("feutre_anthracite", "#2a2826", .95)
        self.book_cols = [mat_plain(f"couverture_{i}", c, .6) for i, c in enumerate(["#c9b9a0", "#7d7466", "#a6623f", "#3e4a46", "#d8d2c6", "#8a8d7a", "#2e2b29"])]

    def _paper_cord(self):
        """Assise en corde de papier tressée : deux trames croisées en relief."""
        m = bpy.data.materials.get("corde_papier")
        if m: return m
        m = bpy.data.materials.new("corde_papier"); nt = m.node_tree; L = nt.links.new
        m["jp"] = '{"kind": "cord"}'
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = srgb("#c7ae86"); b.inputs["Roughness"].default_value = .75
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w1 = nt.nodes.new("ShaderNodeTexWave"); w1.wave_type = "BANDS"; w1.bands_direction = "X"; w1.inputs["Scale"].default_value = 90
        w2 = nt.nodes.new("ShaderNodeTexWave"); w2.wave_type = "BANDS"; w2.bands_direction = "Y"; w2.inputs["Scale"].default_value = 90
        L(tc.outputs["UV"], w1.inputs["Vector"]); L(tc.outputs["UV"], w2.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L(w1.outputs["Fac"], mx.inputs[0]); L(w2.outputs["Fac"], mx.inputs[1])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .8; bp.inputs["Distance"].default_value = .003
        L(mx.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
        return m


M = None


def mats():
    global M
    if M is None: M = Mats()
    return M


# ------------------------------------------------------------------ éléments rembourrés
def cushion(name, w, d, h, mat, crown=0.018, pinch=0.0, piping=True, wrinkle=0.004):
    """Coussin bombé (subdivision), coins légèrement pincés, passepoil sur l'arête supérieure."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2          # -1..1
        bulge = (1 - x * x) * (1 - y * y)
        v.co.x *= w; v.co.y *= d
        v.co.z = (z * h / 2) * (1 - pinch * (1 - bulge)) + (crown * bulge * (1 if z > 0 else -0.4)) + h / 2
    ob = obj_from_bm(name, bm, mat, "y", 0, uv=True)
    ob.modifiers.clear()
    soft(ob, 2, 2)
    displace_noise(ob, wrinkle, .05)
    w2 = ob.modifiers.new("Normales", "WEIGHTED_NORMAL"); w2.keep_sharp = False
    objs = [ob]
    if piping:
        cu = bpy.data.curves.new(name + "_passepoil", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("POLY"); r = .015
        pts = [(-w / 2 + r, -d / 2), (w / 2 - r, -d / 2), (w / 2, -d / 2 + r), (w / 2, d / 2 - r), (w / 2 - r, d / 2), (-w / 2 + r, d / 2), (-w / 2, d / 2 - r), (-w / 2, -d / 2 + r)]
        sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts): p.co = (x * .985, y * .985, h - .012, 1)
        sp.use_cyclic_u = True; cu.bevel_depth = .0045; cu.bevel_resolution = 3
        cu.materials.append(mat)
        pc = link(bpy.data.objects.new(name + "_passepoil", cu)); objs.append(pc)
    return objs


def pillow(name, s, t, mat):
    """Coussin déco : épais au centre, aminci et pincé aux coins."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2
        k = (1 - x * x * .9) * (1 - y * y * .9)
        v.co.x *= s * (1 - .06 * (1 - abs(y))); v.co.y *= s * (1 - .06 * (1 - abs(x)))
        v.co.z = z * t / 2 * max(.12, k)
    ob = obj_from_bm(name, bm, mat, "y", 0)
    ob.modifiers.clear(); soft(ob, 2, 2); displace_noise(ob, .004, .04)
    return ob


# ------------------------------------------------------------------ séjour
def sofa(name, L=2.4, D=0.98, loc=(0, 0, 0), rot=0.0, throw=True):
    m = mats(); objs = []
    arm = .17; seat_h = .42; base_h = .22
    # socle en chêne sur pieds effilés
    bm = bmesh.new()
    bm_box(bm, -L / 2, -D / 2 + .03, .11, L / 2, D / 2 - .03, base_h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            taper_leg(bm, sx * (L / 2 - .09), sy * (D / 2 - .11), 0, .11, .055, .04)
    objs.append(obj_from_bm(name + "_socle", bm, m.oak, "x", .004))
    # accoudoirs et dossier rembourrés
    for sx in (-1, 1):
        ob = cushion(name + f"_accoudoir{sx}", arm, D - .02, .34, m.linen, crown=.012, pinch=.18, piping=True, wrinkle=.0012)[0]
        ob.location = (sx * (L / 2 - arm / 2), 0, base_h); objs.append(ob)
    back = cushion(name + "_dossier", L - 2 * arm, .16, .36, m.linen, crown=.008, piping=False, wrinkle=.0012)[0]
    back.location = (0, D / 2 - .08, base_h); objs.append(back)
    # assises (3) et coussins de dos inclinés
    n = 3 if L > 2 else 2
    cw = (L - 2 * arm) / n
    for i in range(n):
        x = -L / 2 + arm + cw * (i + .5)
        for o in cushion(name + f"_assise{i}", cw - .01, D - .2, seat_h - base_h, m.linen, crown=.022, wrinkle=.0015):
            o.location = (x, -.08, base_h); objs.append(o)
        for o in cushion(name + f"_dos{i}", cw - .02, .17, .44, m.linen, crown=.03, pinch=.22, wrinkle=.0018):
            o.location = (x, D / 2 - .23, seat_h - .02); o.rotation_euler = (math.radians(-14), 0, 0); objs.append(o)
    # coussins déco
    for k, (x, mt, rz) in enumerate(((-L / 2 + arm + .28, m.linen_rust, .25), (-L / 2 + arm + .62, m.linen_sage, -.1), (L / 2 - arm - .3, m.linen_white, -.3))):
        p = pillow(name + f"_coussin{k}", .45, .16, mt)
        p.location = (x, D / 2 - .42, seat_h + .2); p.rotation_euler = (math.radians(-62), 0, rz); objs.append(p)
    g = parent_group(name, objs, loc, rot)
    if throw:
        # plaid drapé sur l'accoudoir droit (simulation de tissu)
        bpy.context.view_layer.update()
        mw = g.matrix_world
        cl = grid(name + "_plaid", -.55, -.65, .55, .65, 0, 44, 52, m.linen_sage)
        cl.matrix_world = mw @ cl.matrix_world
        cl.location = mw @ Vector((L / 2 - .25, -.1, .9)); cl.rotation_euler = (0, math.radians(8), rot + .4)
        col = [o for o in objs if "accoudoir" in o.name or "assise" in o.name and o.type == "MESH"]
        for o in col:
            for md in o.modifiers: md.show_viewport = True
        sol = cl.modifiers.new("Epaisseur", "SOLIDIFY"); sol.thickness = .004
        cloth_sim(cl, [o for o in col if o.type == "MESH"], frames=45, mass=.3, stiff=6)
        sol = cl.modifiers.new("Epaisseur", "SOLIDIFY"); sol.thickness = .005
        soft(cl, 1, 2)
    return g


def coffee_table(name, r=0.45, h=0.38, loc=(0, 0, 0)):
    """Table basse ronde : plateau en chêne au chant arrondi, piètement cannelé."""
    m = mats(); objs = []
    objs.append(cyl(name + "_plateau", 0, 0, h - .035, h, r, m.oak, 96, .012))
    bm = bmesh.new(); n = 64; rb = r * .62
    ring = []
    for z in (0.0, h - .035):
        ring.append([bm.verts.new((math.cos(2 * math.pi * i / n) * (rb if i % 2 else rb - .012), math.sin(2 * math.pi * i / n) * (rb if i % 2 else rb - .012), z)) for i in range(n)])
    a, t = ring
    bm.faces.new(a[::-1]); bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((a[i], a[j], t[j], t[i]))
    objs.append(obj_from_bm(name + "_pied", bm, m.oak, "z", 0))
    return parent_group(name, objs, loc, 0)


def books(name, x, y, z, n, mats_list, rot=0.0, standing=False):
    """Pile (ou rangée) de livres : couverture rigide aux chants arrondis, bloc de pages en retrait."""
    m = mats(); objs = []; off = 0
    for i in range(n):
        w = rnd.uniform(.15, .24); d = rnd.uniform(.21, .29); t = rnd.uniform(.018, .042)
        mc = rnd.choice(mats_list)
        if standing:
            cov = box(name + f"_c{i}", off, 0, 0, off + t, d, w + .1, mc, .002)
            pg = box(name + f"_p{i}", off + .002, .004, .004, off + t - .002, d - .002, w + .1 - .004, m.pages, .0)
            off += t + .002
        else:
            cov = box(name + f"_c{i}", -w / 2, -d / 2, off, w / 2, d / 2, off + t, mc, .002)
            pg = box(name + f"_p{i}", -w / 2 + .004, -d / 2 + .002, off + .003, w / 2 - .002, d / 2 - .004, off + t - .003, m.pages, 0)
            cov.rotation_euler = (0, 0, rnd.uniform(-.12, .12)); pg.rotation_euler = cov.rotation_euler
            off += t
        objs += [cov, pg]
    return parent_group(name, objs, (x, y, z), rot)


def media_console(name, L=1.8, D=0.42, H=0.5, loc=(0, 0, 0), rot=0.0):
    """Meuble TV bas en chêne : caisson, socle en retrait, portes à lattes verticales, jours de 3 mm."""
    m = mats(); objs = []
    objs.append(box(name + "_caisson", -L / 2, -D / 2, .08, L / 2, D / 2, H, m.oak, .003, grain="x"))
    objs.append(box(name + "_socle", -L / 2 + .05, -D / 2 + .05, 0, L / 2 - .05, D / 2 - .03, .08, m.black_paint, .002))
    nd = 3; dw = (L - .04) / nd
    for k in range(nd):
        x0 = -L / 2 + .02 + k * dw + .0015; x1 = x0 + dw - .003
        lat = []
        nl = int((x1 - x0) / .026)
        for i in range(nl):
            a = x0 + i * (x1 - x0) / nl
            lat.append((a + .002, -D / 2 - .018, .1, a + (x1 - x0) / nl - .002, -D / 2 - .002, H - .02))
        objs.append(boxes(name + f"_lattes{k}", lat, m.oak, .0025, 2, grain="z"))
    return parent_group(name, objs, loc, rot)


def slat_wall(name, y0, y1, z0, z1, x_face, depth=.022):
    """Panneau acoustique : lattes de chêne foncé sur feutre anthracite, posé contre un mur (x = x_face)."""
    m = mats()
    felt = box(name + "_feutre", x_face, y0, z0, x_face + .008, y1, z1, m.felt, 0)
    n = int((y1 - y0) / .04); lat = []
    for i in range(n):
        a = y0 + i * (y1 - y0) / n
        lat.append((x_face + .008, a + .006, z0 + .005, x_face + .008 + depth, a + (y1 - y0) / n - .006, z1 - .005))
    return [felt, boxes(name + "_lattes", lat, m.oak_dark, .002, 2, grain="z")]


def tv(name, loc, rot=0.0, w=1.23, h=.71):
    m = mats()
    body = box(name + "_corps", -w / 2, 0, 0, w / 2, .03, h, m.black_paint, .004)
    scr = box(name + "_ecran", -w / 2 + .008, -.001, .008, w / 2 - .008, .0, h - .008, m.screen, 0)
    return parent_group(name, [body, scr], loc, rot)


def rug(name, x0, y0, x1, y1, border=.06):
    """Tapis en laine épaisse : relief de la laine, bordure tissée plus foncée, coins arrondis."""
    m = mats(); objs = []
    for nm, (a, b, c, d), mt, z in ((name + "_bord", (x0, y0, x1, y1), m.wool_border, .012), (name + "_champ", (x0 + border, y0 + border, x1 - border, y1 - border), m.wool, .016)):
        ob = box(nm, a, b, 0, c, d, z, mt, .006, 3, grain="y")
        displace_noise(ob, .0015, .02, "Laine")
        objs.append(ob)
    return objs


def floor_lamp(name, loc):
    """Lampadaire : trépied en chêne, abat-jour tambour en lin, ampoule chaude."""
    m = mats(); objs = []
    bm = bmesh.new()
    for k in range(3):
        a = 2 * math.pi * k / 3
        base = Vector((math.cos(a) * .26, math.sin(a) * .26, 0)); top = Vector((0, 0, 1.35))
        d = (top - base).normalized()
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=.014, radius2=.011, depth=(top - base).length)
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=r["verts"])
        bmesh.ops.translate(bm, verts=r["verts"], vec=(base + top) / 2)
    objs.append(obj_from_bm(name + "_trepied", bm, m.oak, "z", 0))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=.22, radius2=.2, depth=.3)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.45))
    sh = obj_from_bm(name + "_abatjour", bm, m.paper_shade, "z", 0)
    s = sh.modifiers.new("Ep", "SOLIDIFY"); s.thickness = .002
    objs.append(sh)
    L_ = bpy.data.lights.new(name + "_lumiere", "POINT"); L_.energy = 35; L_.color = (1, .78, .55); L_.shadow_soft_size = .08
    lo = link(bpy.data.objects.new(name + "_lumiere", L_)); lo.location = (0, 0, 1.45); objs.append(lo)
    return parent_group(name, objs, loc, 0)


def paper_lantern(name, loc, r=.3, energy=25):
    """Suspension en papier côtelée (lanterne), câble textile."""
    m = mats(); objs = []
    bm = bmesh.new()
    prof = []
    nz = 48
    for i in range(nz + 1):
        t = i / nz; ang = math.pi * (t - .5)
        rr = math.cos(ang) * r * (1 - .025 * (math.sin(t * math.pi * 16) ** 2))
        prof.append((rr, math.sin(ang) * r * .82))
    segs = 64
    rings = []
    for (rr, z) in prof:
        rings.append([bm.verts.new((math.cos(2 * math.pi * k / segs) * rr, math.sin(2 * math.pi * k / segs) * rr, z)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs; bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    objs.append(obj_from_bm(name + "_papier", bm, m.paper, "z", 0))
    objs.append(cyl(name + "_cable", 0, 0, r * .8, 1.2, .003, m.black_paint, 8, 0))
    objs.append(cyl(name + "_monture", 0, 0, r * .78, r * .84, .03, m.black, 24, .002))
    L_ = bpy.data.lights.new(name + "_lumiere", "POINT"); L_.energy = energy * .3; L_.color = (1, .82, .62); L_.shadow_soft_size = r * .6
    lo = link(bpy.data.objects.new(name + "_lumiere", L_)); objs.append(lo)
    return parent_group(name, objs, loc, 0)


def curtain(name, x0, x1, y, z0, z1, side="both", inward=-1, gather=.42):
    """Voilages en lin : plis réguliers à 12 cm, ourlet bas, tringle noire avec embouts."""
    m = mats(); objs = []
    panels = [(x0 - .1, x0 + (x1 - x0) * gather * .5), (x1 - (x1 - x0) * gather * .5, x1 + .1)] if side == "both" else [(x0, x1)]
    for k, (a, b) in enumerate(panels):
        nx = max(8, int((b - a) / .012)); nz = 36
        bm = bmesh.new(); rows = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            row = []
            for i in range(nx + 1):
                x = a + (b - a) * i / nx
                amp = .035 * (1 + .25 * math.sin(i * .7 + j * .2))
                yy = y + inward * (.12 + amp * math.sin(2 * math.pi * (x - a) / .12))
                row.append(bm.verts.new((x, yy, z)))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(nx): bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
        ob = obj_from_bm(name + f"_voile{k}", bm, m.sheer, "z", 0)
        s = ob.modifiers.new("Ep", "SOLIDIFY"); s.thickness = .0015
        objs.append(ob)
    rod = cyl(name + "_tringle", 0, 0, 0, 1, .011, m.black, 16, 0)
    rod.data.transform(__import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "Y"))
    rod.scale = (1, 1, 1); rod.location = (x0 - .2, y + inward * .12, z1 + .04)
    rod.dimensions = (x1 - x0 + .4, .022, .022)
    objs.append(rod)
    for xx in (x0 - .22, x1 + .22):
        objs.append(cyl(name + f"_embout{xx:.2f}", xx, y + inward * .12, z1 + .025, z1 + .055, .018, m.black, 16, .003))
    return objs


# ------------------------------------------------------------------ repas
def dining_table(name, L=2.0, W=0.95, H=0.75, loc=(0, 0, 0), rot=0.0):
    m = mats(); objs = []
    objs.append(box(name + "_plateau", -L / 2, -W / 2, H - .032, L / 2, W / 2, H, m.oak, .004, 4, grain="x"))
    objs.append(boxes(name + "_ceinture", [(-L / 2 + .1, -W / 2 + .08, H - .12, L / 2 - .1, -W / 2 + .1, H - .032), (-L / 2 + .1, W / 2 - .1, H - .12, L / 2 - .1, W / 2 - .08, H - .032),
                                             (-L / 2 + .1, -W / 2 + .1, H - .12, -L / 2 + .12, W / 2 - .1, H - .032), (L / 2 - .12, -W / 2 + .1, H - .12, L / 2 - .1, W / 2 - .1, H - .032)], m.oak, .002))
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1): taper_leg(bm, sx * (L / 2 - .12), sy * (W / 2 - .1), 0, H - .032, .065, .045)
    objs.append(obj_from_bm(name + "_pieds", bm, m.oak, "z", .004))
    return parent_group(name, objs, loc, rot)


def chair(name, loc=(0, 0, 0), rot=0.0):
    """Chaise de repas en chêne : pieds effilés, entretoises, assise en corde de papier tressée,
    dossier cintré (barrette courbe) et dosseret central."""
    m = mats(); objs = []
    sw, sd, sh = .46, .44, .45
    bm = bmesh.new()
    for sx in (-1, 1):
        taper_leg(bm, sx * (sw / 2 - .025), -sd / 2 + .025, 0, sh, .032, .026)
    objs.append(obj_from_bm(name + "_pieds_av", bm, m.oak, "z", .003))
    # pieds arrière prolongés jusqu'au dossier, légèrement inclinés
    for sx in (-1, 1):
        lg = box(name + f"_pied_ar{sx}", -.014, -.014, 0, .014, .014, .8, m.oak, .003, grain="z")
        lg.location = (sx * (sw / 2 - .025), sd / 2 - .03, 0); lg.rotation_euler = (math.radians(-6), 0, 0); objs.append(lg)
    objs.append(boxes(name + "_ceinture", [(-sw / 2, -sd / 2, sh - .05, sw / 2, -sd / 2 + .025, sh - .015), (-sw / 2, sd / 2 - .05, sh - .05, sw / 2, sd / 2 - .025, sh - .015),
                                             (-sw / 2, -sd / 2, sh - .05, -sw / 2 + .025, sd / 2 - .025, sh - .015), (sw / 2 - .025, -sd / 2, sh - .05, sw / 2, sd / 2 - .025, sh - .015),
                                             (-sw / 2 + .02, -sd / 2 + .02, .14, sw / 2 - .02, -sd / 2 + .035, .16), (-sw / 2 + .02, sd / 2 - .05, .14, sw / 2 - .02, sd / 2 - .035, .16)], m.oak, .002))
    seat = box(name + "_assise", -sw / 2 + .02, -sd / 2 + .02, sh - .02, sw / 2 - .02, sd / 2 - .04, sh + .005, m.cord, .006)
    objs.append(seat)
    # barrette de dossier cintrée
    bm = bmesh.new(); n = 24; rr = .55
    for i in range(n):
        a0 = -.42 + .84 * i / n; a1 = -.42 + .84 * (i + 1) / n
        pts = []
        for a in (a0, a1):
            for rad in (rr, rr + .022):
                pts.append((math.sin(a) * rad, math.cos(a) * rad - rr + sd / 2 - .05))
        vs = []
        for z in (.68, .76):
            vs.append([bm.verts.new((x, y, z)) for x, y in pts])
        b0, t0 = vs
        for f in ((0, 1, 3, 2),):
            bm.faces.new([b0[i_] for i_ in f][::-1]); bm.faces.new([t0[i_] for i_ in f])
        for (i_, j_) in ((0, 2), (2, 3), (3, 1), (1, 0)):
            bm.faces.new((b0[i_], b0[j_], t0[j_], t0[i_]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    br = obj_from_bm(name + "_barrette", bm, m.oak, "x", .003)
    objs.append(br)
    objs.append(box(name + "_dosseret", -.03, sd / 2 - .055, sh + .03, .03, sd / 2 - .035, .68, m.oak, .003, grain="z"))
    return parent_group(name, objs, loc, rot)


# ------------------------------------------------------------------ cuisine
def kitchen_run(name, x0, x1, y_wall, side, uppers=True, sink_at=None, hob_at=None, tall=None, shelf=False, top_h=.9, c=None, splash=True, bar=0.0):
    """Linéaire de cuisine contre un mur horizontal (en plan) à y = y_wall ; `side` = +1 si le linéaire
    est du côté y > y_wall. Coordonnées Blender. Meubles bas en chêne sans poignées (rainure de prise
    de main noire), socle en retrait, plan de travail clair, crédence zellige, meubles hauts ou étagère."""
    m = mats(); objs = []
    D = .6; yb = y_wall; yf = y_wall + side * D           # fond et façade
    ya, yz = min(yb, yf), max(yb, yf)
    front = yf
    # socle en retrait de 6 cm
    objs.append(box(name + "_socle", x0, min(yb, yf - side * .06), 0, x1, max(yb, yf - side * .06), .1, m.black_paint, .002))
    objs.append(box(name + "_caissons", x0, ya + (.02 if side < 0 else 0), .1, x1, yz - (.02 if side > 0 else 0), top_h - .04, m.oak, .002, grain="z"))
    # façades : tiroirs ou portes, jours de 3 mm, rainure noire sous le plan
    t_fr = .019
    xs = [x0]; w = .6
    while xs[-1] + w < x1 - .2: xs.append(xs[-1] + w)
    xs.append(x1)
    fronts = []
    for a, b in zip(xs, xs[1:]):
        is_drawers = sink_at is None or not (a <= sink_at <= b)
        if hob_at is not None and a <= hob_at <= b: is_drawers = True
        rows = [(.12, .32), (.33, .56), (.57, top_h - .085)] if is_drawers else [(.12, top_h - .085)]
        for z0, z1 in rows:
            fronts.append((a + .0015, front + side * .002 if side < 0 else front, z0, b - .0015, front + side * t_fr, z1))
    fixed = []
    for f in fronts:
        xa, ya_, za, xb, yb_, zb = f
        fixed.append((xa, min(ya_, yb_), za, xb, max(ya_, yb_), zb))
    objs.append(boxes(name + "_facades", fixed, m.oak, .0018, 2, grain="z"))
    objs.append(box(name + "_rainure", x0, min(front, front + side * .015), top_h - .085, x1, max(front, front + side * .015), top_h - .04, m.black, .001))
    # plan de travail 3 cm, débord 2 cm (et débord de bar côté séjour pour une presqu'île)
    ct_y0, ct_y1 = min(yb - side * bar, yf + side * .02), max(yb - side * bar, yf + side * .02)
    if bar:
        objs.append(box(name + "_dos", x0, min(yb, yb + side * .02), .0, x1, max(yb, yb + side * .02), top_h - .04, m.oak, .002, grain="z"))
    ct = box(name + "_plan", x0, ct_y0, top_h - .04, x1, ct_y1, top_h - .01, m.counter, .003, 3, grain="x")
    objs.append(ct)
    if sink_at is not None:
        # évier sous plan (découpe booléenne), cuve en inox, robinet col de cygne noir
        cx = sink_at; cy = y_wall + side * .32
        cut = box(name + "_decoupe", cx - .3, cy - .2, top_h - .3, cx + .3, cy + .2, top_h + .05, None, 0)
        cut.hide_render = True; cut.display_type = "WIRE"; objs.append(cut)
        bo = ct.modifiers.new("Evier", "BOOLEAN"); bo.object = cut; bo.solver = "EXACT"
        ct.modifiers.move(len(ct.modifiers) - 1, 0)
        car = next(o for o in objs if o.name.endswith("_caissons"))
        bc = car.modifiers.new("Evier", "BOOLEAN"); bc.object = cut; bc.solver = "EXACT"; car.modifiers.move(len(car.modifiers) - 1, 0)
        bm = bmesh.new(); bm_box(bm, cx - .3, cy - .2, top_h - .24, cx + .3, cy + .2, top_h - .04)
        top = [f for f in bm.faces if f.normal.z > .9]; bmesh.ops.delete(bm, geom=top, context="FACES")
        sink = obj_from_bm(name + "_cuve", bm, m.steel, "x", .02, 4)
        s = sink.modifiers.new("Ep", "SOLIDIFY"); s.thickness = .0015; sink.modifiers.move(len(sink.modifiers) - 1, 0)
        objs.append(sink)
        objs.append(cyl(name + "_bonde", cx, cy, top_h - .239, top_h - .236, .045, m.steel, 32, 0))
        tx, ty = cx, y_wall + side * .07
        objs.append(cyl(name + "_robinet_pied", tx, ty, top_h - .01, top_h + .05, .025, m.black, 32, .002))
        cu = bpy.data.curves.new(name + "_col_de_cygne", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
        pts = [(tx, ty, top_h + .05), (tx, ty, top_h + .36), (tx, ty + side * .2, top_h + .28)]
        hs = [((tx, ty, top_h), (tx, ty, top_h + .15)), ((tx, ty - side * .0, top_h + .3), (tx, ty + side * .09, top_h + .42)), ((tx, ty + side * .2, top_h + .36), (tx, ty + side * .2, top_h + .22))]
        for bp, p, (h1, h2) in zip(sp.bezier_points, pts, hs):
            bp.co = p; bp.handle_left = h1; bp.handle_right = h2
        cu.bevel_depth = .011; cu.bevel_resolution = 4; cu.materials.append(m.black)
        objs.append(link(bpy.data.objects.new(name + "_col_de_cygne", cu)))
        lev = box(name + "_mitigeur", tx - .006, ty - .006, top_h + .1, tx + .006, ty + side * .09, top_h + .115, m.black, .003)
        objs.append(lev)
    if hob_at is not None:
        cx = hob_at; cy = y_wall + side * .31
        objs.append(box(name + "_plaque", cx - .29, cy - .26, top_h - .012, cx + .29, cy + .26, top_h - .006, m.glass_black, .002))
        for (dx, dy, r) in ((-.14, -.1, .09), (.14, -.1, .1), (-.14, .12, .08), (.14, .12, .11)):
            cu = bpy.data.curves.new(name + "_zonec", "CURVE"); sp = cu.splines.new("POLY"); sp.points.add(63)
            for k, p in enumerate(sp.points): p.co = (math.cos(2 * math.pi * k / 64) * r, math.sin(2 * math.pi * k / 64) * r, 0, 1)
            sp.use_cyclic_u = True; cu.bevel_depth = .0012; cu.materials.append(mat_plain("serigraphie", "#8d8d8a", .4))
            zc = link(bpy.data.objects.new(name + "_zone", cu)); zc.location = (cx + dx, cy + dy, top_h - .0055)
            objs.append(zc)
    # crédence zellige et meubles hauts / étagère
    bz0, bz1 = top_h - .01, 1.5 if uppers else 1.6
    if splash:
        objs.append(box(name + "_credence", x0, min(yb, yb + side * .008), bz0, x1, max(yb, yb + side * .008), bz1, m.zellige, .0, grain="x"))
    if uppers:
        ud = .36; uy0, uy1 = min(yb, yb + side * ud), max(yb, yb + side * ud)
        objs.append(box(name + "_hauts", x0, uy0, 1.5, x1, uy1, 2.38, m.oak, .002, grain="z"))
        fr = []
        for a, b in zip(xs, xs[1:]):
            fr.append((a + .0015, min(yb + side * ud, yb + side * (ud + t_fr)), 1.5, b - .0015, max(yb + side * ud, yb + side * (ud + t_fr)), 2.38))
        objs.append(boxes(name + "_portes_hautes", fr, m.oak, .0018, 2, grain="z"))
        objs.append(box(name + "_led", x0 + .02, min(yb + side * .03, yb + side * .05), 1.494, x1 - .02, max(yb + side * .03, yb + side * .05), 1.5, m.led, 0))
        if hob_at is not None:
            objs.append(box(name + "_hotte", hob_at - .3, min(yb + side * .05, yb + side * .34), 1.47, hob_at + .3, max(yb + side * .05, yb + side * .34), 1.5, m.steel, .002))
    if shelf:
        objs.append(box(name + "_etagere", x0 + .1, min(yb, yb + side * .26), 1.56, x1 - .1, max(yb, yb + side * .26), 1.6, m.oak, .003, grain="x"))
    if tall:
        tx0, tx1, kind = tall
        objs.append(box(name + "_colonne", tx0, ya, 0.1, tx1, yz, 2.38, m.oak, .002, grain="z"))
        objs.append(box(name + "_colonne_socle", tx0, min(yb, yf - side * .06), 0, tx1, max(yb, yf - side * .06), .1, m.black_paint, .002))
        if kind == "four":
            oy = (front, front + side * .02)
            objs.append(box(name + "_four", tx0 + .02, min(oy), .8, tx1 - .02, max(oy), 1.4, m.glass_black, .004))
            objs.append(box(name + "_four_poignee", tx0 + .08, min(front + side * .03, front + side * .05), 1.33, tx1 - .08, max(front + side * .03, front + side * .05), 1.345, m.steel, .004))
            objs.append(box(name + "_micro", tx0 + .02, min(oy), 1.42, tx1 - .02, max(oy), 1.78, m.glass_black, .004))
            for z0, z1 in ((.12, .78), (1.8, 2.36)):
                objs.append(box(name + f"_porte_col{z0}", tx0 + .0015, min(oy), z0, tx1 - .0015, max(front, front + side * t_fr), z1, m.oak, .0018, grain="z"))
        else:
            for z0, z1 in ((.12, 1.45), (1.453, 2.36)):
                objs.append(box(name + f"_porte_frigo{z0}", tx0 + .0015, min(front, front + side * t_fr), z0, tx1 - .0015, max(front, front + side * t_fr), z1, m.oak, .0018, grain="z"))
    return objs


def enso_art(name, loc, rot=0.0, w=.8, h=1.0):
    """Œuvre murale : cercle zen (ensō) à l'encre sur papier coton, cadre fin en chêne, passe-partout."""
    m = mats(); objs = []
    art = bpy.data.materials.get("enso") or bpy.data.materials.new("enso")
    art["jp"] = '{"kind": "enso"}'
    if not art.node_tree.nodes.get("Ring"):
        nt = art.node_tree; L = nt.links.new
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .9
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sep.inputs[0])
        def mathn(op, a=None, bb=None, v=None):
            n = nt.nodes.new("ShaderNodeMath"); n.operation = op
            if a is not None: L(a, n.inputs[0])
            if bb is not None: L(bb, n.inputs[1])
            if v is not None: n.inputs[1].default_value = v
            return n
        cx = mathn("SUBTRACT", sep.outputs[0], v=w / 2); cy = mathn("SUBTRACT", sep.outputs[1], v=h / 2)
        vec = nt.nodes.new("ShaderNodeCombineXYZ"); L(cx.outputs[0], vec.inputs[0]); L(cy.outputs[0], vec.inputs[1])
        ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(vec.outputs[0], ln.inputs[0])
        no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 30; no.inputs["Detail"].default_value = 6; L(tc.outputs["UV"], no.inputs["Vector"])
        dist = mathn("SUBTRACT", ln.outputs["Value"], v=w * .3); ad = mathn("ABSOLUTE", dist.outputs[0])
        jit = mathn("MULTIPLY", no.outputs["Fac"], v=.03)
        thick = mathn("SUBTRACT", ad.outputs[0], jit.outputs[0])
        ring = nt.nodes.new("ShaderNodeMapRange"); ring.name = "Ring"; L(thick.outputs[0], ring.inputs["Value"])
        ring.inputs["From Min"].default_value = .025; ring.inputs["From Max"].default_value = .045
        gap = mathn("GREATER_THAN", sep.outputs[0], v=w * .62)
        gap2 = mathn("GREATER_THAN", sep.outputs[1], v=h * .55)
        g3 = mathn("MULTIPLY", gap.outputs[0], gap2.outputs[0])
        mx = mathn("MAXIMUM", ring.outputs["Result"], g3.outputs[0])
        col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"
        col.inputs[6].default_value = srgb("#1c1a18"); col.inputs[7].default_value = srgb("#efe8da")
        L(mx.outputs[0], col.inputs[0]); L(col.outputs[2], b.inputs["Base Color"])
    objs.append(box(name + "_cadre", -w / 2 - .03, 0, -h / 2 - .03, w / 2 + .03, .03, h / 2 + .03, m.oak, .002))
    bm = bmesh.new(); bm_box(bm, 0, -.001, 0, w, 0, h)
    me = bpy.data.meshes.new(name + "_oeuvre"); bm.to_mesh(me); bm.free()
    uvl = me.uv_layers.new()
    for lp in me.loops:
        v = me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (v.x, v.z)
    me.materials.append(art)
    ob = link(bpy.data.objects.new(name + "_oeuvre", me)); ob.location = (-w / 2, -.002, -h / 2)
    objs.append(ob)
    return parent_group(name, objs, loc, rot)


# ------------------------------------------------------------------ chambres
HEAD_ROT = {"y1": 0.0, "y0": math.pi, "x0": math.pi / 2, "x1": -math.pi / 2}


def bed(name, cx, cy, W=1.6, Lm=2.0, head="y1", duvet_mat=None, single=False):
    """Lit plateforme en chêne : pieds en retrait, tête de lit à lattes, matelas avec passepoil, couette
    en lin drapée (simulation de tissu), oreillers et plaid plié au pied. Tête vers `head` (côté du plan)."""
    m = mats(); objs = []
    FW, FL = W + .12, Lm + .1
    # structure
    bm = bmesh.new()
    bm_box(bm, -FW / 2, -FL / 2, .1, FW / 2, FL / 2, .3)
    objs.append(obj_from_bm(name + "_cadre", bm, m.oak, "y", .006, 3))
    objs.append(box(name + "_socle", -FW / 2 + .12, -FL / 2 + .15, 0, FW / 2 - .12, FL / 2 - .15, .1, m.black_paint, .003))
    # tête de lit : panneau à lattes verticales sur fond chêne
    hb_h = .95 if not single else .8
    objs.append(box(name + "_tete_fond", -FW / 2, FL / 2, .1, FW / 2, FL / 2 + .03, hb_h, m.oak, .004, grain="z"))
    lat = []; n = int(FW / .045)
    for i in range(n):
        a = -FW / 2 + i * FW / n
        lat.append((a + .006, FL / 2 - .022, .32, a + FW / n - .006, FL / 2, hb_h - .02))
    objs.append(boxes(name + "_tete_lattes", lat, m.oak, .003, 2, grain="z"))
    # matelas (drap housse en lin blanc)
    mt = cushion(name + "_matelas", W, Lm, .22, m.linen_white, crown=.008, piping=True, wrinkle=.002)
    for o in mt: o.location = (0, -.02, .3)
    objs += mt
    # oreillers : deux grands à plat, deux carrés redressés contre la tête, un petit coussin
    pls = []
    nps = 1 if single else 2
    for k in range(nps):
        x = 0 if single else (-W / 4 + k * W / 2)
        p = pillow(name + f"_oreiller{k}", .62, .16, m.linen_white)
        p.scale = (1, .78, 1); p.location = (x, Lm / 2 - .33, .58); p.rotation_euler = (math.radians(-8), 0, rnd.uniform(-.05, .05)); pls.append(p)
        q = pillow(name + f"_carre{k}", .6, .17, m.linen if k == 0 else m.linen_white)
        q.location = (x, Lm / 2 - .12, .78); q.rotation_euler = (math.radians(-72), 0, rnd.uniform(-.06, .06)); pls.append(q)
    if not single:
        c = pillow(name + "_coussin", .42, .14, m.linen_rust)
        c.location = (0, Lm / 2 - .5, .7); c.rotation_euler = (math.radians(-55), 0, .08); pls.append(c)
    objs += pls
    g = parent_group(name, objs, (cx, cy, 0), HEAD_ROT[head])
    bpy.context.view_layer.update()
    mw = g.matrix_world
    # couette drapée : grille posée au-dessus, simulée sur le matelas et les oreillers plats
    dw, dl = W + .5, Lm * .78
    cl = grid(name + "_couette", -dw / 2, -dl / 2, dw / 2, dl / 2, 0, 46, 40, duvet_mat or m.linen_white)
    cl.location = mw @ Vector((0, -Lm / 2 + dl / 2 - .02, .62)); cl.rotation_euler = (0, 0, HEAD_ROT[head])
    col = [o for o in mt if o.type == "MESH"] + [objs[0]]
    cloth_sim(cl, col, frames=35, mass=.4, stiff=10)
    s1 = cl.modifiers.new("Epaisseur", "SOLIDIFY"); s1.thickness = .03; s1.offset = 1
    soft(cl, 1, 2); displace_noise(cl, .006, .09, "Plis")
    # plaid plié au pied du lit
    pl = cushion(name + "_plaid", W + .1, .42, .035, m.linen_sage, crown=.004, piping=False, wrinkle=.003)[0]
    pl.parent = g; pl.location = (0, -Lm / 2 + .3, .54)
    return g


def nightstand(name, cx, cy, rot=0.0, lamp=True):
    """Chevet en chêne : tiroir (jours, prise de main creusée), niche ouverte, lampe céramique et lin."""
    m = mats(); objs = []
    W, D, H = .45, .38, .48
    objs.append(box(name + "_corps", -W / 2, -D / 2, .06, W / 2, D / 2, H, m.oak, .004, grain="x"))
    objs.append(box(name + "_niche", -W / 2 + .02, -D / 2 - .001, .08, W / 2 - .02, D / 2 - .02, .26, m.black_paint, 0))
    objs.append(box(name + "_tiroir", -W / 2 + .003, -D / 2 - .019, .285, W / 2 - .003, -D / 2, H - .02, m.oak, .002, grain="x"))
    objs.append(box(name + "_prise", -.06, -D / 2 - .02, H - .045, .06, -D / 2 - .008, H - .02, m.black_paint, .004))
    for sx in (-1, 1):
        objs.append(box(name + f"_pied{sx}", sx * (W / 2 - .05) - .02, -D / 2 + .05, 0, sx * (W / 2 - .05) + .02, D / 2 - .05, .06, m.oak, .003))
    if lamp:
        bm = bmesh.new(); prof = [(0, 0), (.06, 0), (.085, .05), (.09, .13), (.07, .2), (.03, .24), (.012, .26), (0, .26)]
        segs = 48; rings = []
        for r_, z in prof:
            rings.append([bm.verts.new((math.cos(2 * math.pi * k / segs) * r_, math.sin(2 * math.pi * k / segs) * r_, H + z)) for k in range(segs)])
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                j = (k + 1) % segs; bm.faces.new((a[k], a[j], b[j], b[k]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        objs.append(obj_from_bm(name + "_lampe_pied", bm, m.ceramic_sand, "z", 0))
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=.17, radius2=.11, depth=.2)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, H + .36))
        sh = obj_from_bm(name + "_lampe_abatjour", bm, m.paper_shade, "z", 0); s = sh.modifiers.new("Ep", "SOLIDIFY"); s.thickness = .002
        objs.append(sh)
        L_ = bpy.data.lights.new(name + "_ampoule", "POINT"); L_.energy = 8; L_.color = (1, .78, .55); L_.shadow_soft_size = .04
        lo = link(bpy.data.objects.new(name + "_ampoule", L_)); lo.location = (0, 0, H + .34); objs.append(lo)
        # livre et verre d'eau
        objs.append(box(name + "_livre", .06, -.15, H, .2, .05, H + .025, m.book_cols[1], .002))
        gl = cyl(name + "_verre", -.13, -.1, H, H + .1, .033, m.glass, 32, .001)
        objs.append(gl)
    return parent_group(name, objs, (cx, cy, 0), rot)


def wardrobe(name, x0, y0, x1, y1, front, H=2.4):
    """Armoire en chêne toute hauteur : portes de 50 cm environ, jours de 3 mm, rainure verticale de
    prise de main entre deux portes, socle noir en retrait. `front` : côté ouvrant ('x0','x1','y0','y1')."""
    m = mats(); objs = []
    alongx = front in ("y0", "y1")
    objs.append(box(name + "_caisson", x0, y0, .08, x1, y1, H, m.oak, .002, grain="z"))
    inset = .05
    sb = {"y0": (x0, y0 + inset, x1, y1), "y1": (x0, y0, x1, y1 - inset), "x0": (x0 + inset, y0, x1, y1), "x1": (x0, y0, x1 - inset, y1)}[front]
    objs.append(box(name + "_socle", sb[0], sb[1], 0, sb[2], sb[3], .08, m.black_paint, .002))
    L_ = (x1 - x0) if alongx else (y1 - y0)
    n = max(2, round(L_ / .5)); w = L_ / n
    doors = []; grooves = []
    for i in range(n):
        a = (x0 if alongx else y0) + i * w + .0015; b = a + w - .003
        if front == "y0": doors.append((a, y0 - .019, .085, b, y0, H - .003))
        elif front == "y1": doors.append((a, y1, .085, b, y1 + .019, H - .003))
        elif front == "x0": doors.append((x0 - .019, a, .085, x0, b, H - .003))
        else: doors.append((x1, a, .085, x1 + .019, b, H - .003))
        if i % 2 == 1:
            c = a - .0015
            if front == "y0": grooves.append((c - .012, y0 - .021, .9, c + .012, y0 - .012, 1.3))
            elif front == "y1": grooves.append((c - .012, y1 + .012, .9, c + .012, y1 + .021, 1.3))
            elif front == "x0": grooves.append((x0 - .021, c - .012, .9, x0 - .012, c + .012, 1.3))
            else: grooves.append((x1 + .012, c - .012, .9, x1 + .021, c + .012, 1.3))
    objs.append(boxes(name + "_portes", doors, m.oak, .0018, 2, grain="z"))
    if grooves: objs.append(boxes(name + "_prises", grooves, m.black_paint, .002))
    return objs


# ------------------------------------------------------------------ salles de bain
def vanity(name, cx, cy, rot=0.0, W=.8):
    """Meuble vasque suspendu en chêne, vasque à poser en céramique, robinet mural noir, miroir rond
    rétroéclairé, serviettes."""
    m = mats(); objs = []
    D = .46
    objs.append(box(name + "_meuble", -W / 2, -D, .42, W / 2, 0, .82, m.oak, .003, grain="x"))
    objs.append(box(name + "_tiroir_jour", -W / 2 + .01, -D - .001, .6, W / 2 - .01, -D + .001, .603, m.black_paint, 0))
    objs.append(box(name + "_plan", -W / 2, -D - .01, .82, W / 2, 0, .84, m.counter, .003))
    bm = bmesh.new(); prof = [(0, 0), (.08, 0), (.16, .03), (.2, .09), (.205, .13), (.19, .13), (.18, .095), (.14, .045), (.06, .022), (0, .022)]
    segs = 64; rings = []
    for r_, z in prof:
        rings.append([bm.verts.new((math.cos(2 * math.pi * k / segs) * r_ * 1.25, math.sin(2 * math.pi * k / segs) * r_, .84 + z)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs; bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    vs = obj_from_bm(name + "_vasque", bm, m.ceramic, "z", 0); vs.location = (0, -D / 2, 0); objs.append(vs)
    objs.append(cyl(name + "_robinet", 0, -.02, 1.08, 1.1, .025, m.black, 32, .002))
    sp = box(name + "_bec", -.012, -.2, 1.08, .012, -.02, 1.1, m.black, .005); objs.append(sp)
    objs.append(cyl(name + "_mitigeur", .09, -.02, 1.05, 1.13, .018, m.black, 24, .002))
    # miroir rond rétroéclairé
    mir = mat_plain("miroir", "#e8ecec", .02, metal=1.0)
    m_ = cyl(name + "_miroir", 0, 0, 0, .02, .36, mir, 96, .004)
    m_.rotation_euler = (math.radians(90), 0, 0); m_.location = (0, -.04, 1.62); objs.append(m_)
    led = cyl(name + "_led", 0, 0, 0, .01, .355, m.led, 96, 0)
    led.rotation_euler = (math.radians(90), 0, 0); led.location = (0, -.015, 1.62); objs.append(led)
    # serviettes pliées sur le meuble
    for k in range(2):
        t = cushion(name + f"_serviette{k}", .3, .22, .05, m.linen_white if k == 0 else m.linen, crown=.006, piping=False, wrinkle=.002)[0]
        t.location = (W / 2 - .2, -D / 2, .84 + k * .052); objs.append(t)
    return parent_group(name, objs, (cx, cy, 0), rot)


def towel_radiator(name, cx, cy, rot=0.0):
    m = mats(); objs = []
    for sx in (-1, 1): objs.append(cyl(name + f"_montant{sx}", sx * .25, 0, .15, 1.35, .014, m.black, 16, .002))
    bars = []
    for k in range(9): bars.append((-.25, -.01, .2 + k * .13, .25, .01, .22 + k * .13))
    objs.append(boxes(name + "_barreaux", bars, m.black, .004))
    t = cushion(name + "_serviette", .42, .04, .55, m.linen_white, crown=.005, piping=False, wrinkle=.003)[0]
    t.location = (0, -.04, .62); objs.append(t)
    return parent_group(name, objs, (cx, cy, 0), rot)


def bathtub(name, x0, y0, x1, y1, open_side, glass=True):
    """Baignoire encastrée : tablier en carreaux, cuve en céramique, pare-baignoire vitré à profilé noir,
    mitigeur et douchette noirs."""
    m = mats(); objs = []
    t = .06  # épaisseur du tablier et du rebord
    objs.append(boxes(name + "_tablier", [(x0, y0, 0, x1, y0 + t, .55), (x0, y1 - t, 0, x1, y1, .55), (x0, y0 + t, 0, x0 + t, y1 - t, .55), (x1 - t, y0 + t, 0, x1, y1 - t, .55)], m.zellige, .002))
    bm = bmesh.new(); bm_box(bm, x0 + t, y0 + t, .14, x1 - t, y1 - t, .56)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9], context="FACES")
    cv = obj_from_bm(name + "_cuve", bm, m.ceramic, "x", .05, 6)
    s_ = cv.modifiers.new("Ep", "SOLIDIFY"); s_.thickness = .008; s_.offset = 1; cv.modifiers.move(len(cv.modifiers) - 1, 0)
    objs.append(cv)
    objs.append(boxes(name + "_rebord", [(x0, y0, .55, x1, y0 + t, .57), (x0, y1 - t, .55, x1, y1, .57), (x0, y0 + t, .55, x0 + t, y1 - t, .57), (x1 - t, y0 + t, .55, x1, y1 - t, .57)], m.counter, .003))
    # mitigeur bain-douche et douchette noirs
    objs.append(cyl(name + "_mitigeur", (x0 + x1) / 2 if (x1 - x0) > (y1 - y0) else x0 + .02, y0 + .02 if (x1 - x0) > (y1 - y0) else (y0 + y1) / 2, .75, .8, .03, m.black, 24, .003))
    if glass:
        alongx = (x1 - x0) > (y1 - y0)
        if alongx:
            yy = y1 if open_side == "y1" else y0
            objs.append(box(name + "_paroi", x0 + .05, yy - .005, .57, x0 + .9, yy + .005, 2.0, m.glass, .001))
            objs.append(box(name + "_profil", x0 + .05, yy - .008, 1.98, x0 + .9, yy + .008, 2.0, m.black, .001))
        else:
            xx = x1 if open_side == "x1" else x0
            objs.append(box(name + "_paroi", xx - .005, y0 + .05, .57, xx + .005, y0 + .9, 2.0, m.glass, .001))
            objs.append(box(name + "_profil", xx - .008, y0 + .05, 1.98, xx + .008, y0 + .9, 2.0, m.black, .001))
    return objs


def shower(name, x0, y0, x1, y1, open_side):
    """Douche à l'italienne : receveur extra-plat, caniveau inox, paroi fixe vitrée, ciel de pluie noir."""
    m = mats(); objs = []
    objs.append(box(name + "_receveur", x0, y0, 0, x1, y1, .02, m.terrazzo, .003))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    alongx = (x1 - x0) > (y1 - y0)
    if alongx: objs.append(box(name + "_caniveau", x0 + .1, y0 + .06, .02, x1 - .1, y0 + .12, .022, m.steel, 0))
    else: objs.append(box(name + "_caniveau", x0 + .06, y0 + .1, .02, x0 + .12, y1 - .1, .022, m.steel, 0))
    if open_side in ("y0", "y1"):
        yy = y0 if open_side == "y0" else y1
        objs.append(box(name + "_paroi", x0, yy - .005, .02, x0 + (x1 - x0) * .6, yy + .005, 2.0, m.glass, .001))
        objs.append(box(name + "_profil", x0, yy - .008, 1.98, x0 + (x1 - x0) * .6, yy + .008, 2.0, m.black, .001))
    else:
        xx = x0 if open_side == "x0" else x1
        objs.append(box(name + "_paroi", xx - .005, y0, .02, xx + .005, y0 + (y1 - y0) * .6, 2.0, m.glass, .001))
        objs.append(box(name + "_profil", xx - .008, y0, 1.98, xx + .008, y0 + (y1 - y0) * .6, 2.0, m.black, .001))
    objs.append(cyl(name + "_pluie", cx, cy, 2.2, 2.215, .15, m.black, 48, .003))
    objs.append(cyl(name + "_bras", cx, cy, 2.215, 2.6, .01, m.black, 12, 0))
    return objs


def _loft(bm, rings, cyclic_rings=False, cap_first=False, cap_last=False):
    """Relie des anneaux de sommets (même nombre de points) par des quadrilatères ; bouchons en n-gones."""
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    pairs = list(zip(vs, vs[1:])) + ([(vs[-1], vs[0])] if cyclic_rings else [])
    for a, b in pairs:
        for k in range(n):
            j = (k + 1) % n; bm.faces.new((a[k], a[j], b[j], b[k]))
    if cap_first: bm.faces.new(list(reversed(vs[0])))
    if cap_last: bm.faces.new(vs[-1])
    return vs


def _egg(z, sx, sy, shift=0.0, w=.18, l=.27, segs=48, back=-.002):
    """Contour de cuvette : ovale plus étroit à l'avant (−y), dos plaqué au mur (y = 0)."""
    pts = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        c, s_ = math.cos(a), math.sin(a)
        x = w * sx * s_ * (1 + .1 * c)
        y = min(-l + l * sy * c + shift, back)
        pts.append((x, y, z))
    return pts


def wc(name, cx, cy, rot=0.0, paper=1):
    """WC suspendu : cuvette galbée en céramique (dos plaqué au mur, dessous dégagé), abattant fin
    fermé, plaque de commande noire à deux touches, porte-rouleau et balayette noirs."""
    m = mats(); objs = []
    # cuvette : anneaux du haut vers le bas, rentrant vers le mur
    prof = [(.400, 1.0, 1.0, 0), (.388, 1.0, 1.0, 0), (.34, .95, .96, .005), (.29, .84, .9, .02),
            (.25, .68, .8, .05), (.225, .5, .68, .08), (.212, .34, .56, .1)]
    bm = bmesh.new()
    _loft(bm, [_egg(z, sx, sy, sh) for z, sx, sy, sh in prof], cap_first=True, cap_last=True)
    ob = obj_from_bm(name + "_cuvette", bm, m.ceramic, None, 0, uv=False); ob.modifiers.clear(); soft(ob, 2, 3); objs.append(ob)
    # abattant : lunette (anneau épais) + couvercle fermé
    bm = bmesh.new()
    _loft(bm, [_egg(.401, 1.01, 1.01), _egg(.417, 1.0, 1.0), _egg(.417, .62, .66, -.012), _egg(.401, .63, .67, -.012)], cyclic_rings=True)
    ob = obj_from_bm(name + "_lunette", bm, m.ceramic, None, 0, uv=False); ob.modifiers.clear(); soft(ob, 1, 2); objs.append(ob)
    bm = bmesh.new()
    _loft(bm, [_egg(.418, .99, .99), _egg(.43, .985, .985), _egg(.436, .8, .82, -.01), _egg(.4385, .4, .45, -.02)], cap_first=True, cap_last=True)
    ob = obj_from_bm(name + "_couvercle", bm, m.ceramic, None, 0, uv=False); ob.modifiers.clear(); soft(ob, 1, 2); objs.append(ob)
    for sx in (-1, 1): objs.append(box(name + f"_charniere{sx}", sx * .07 - .015, -.05, .405, sx * .07 + .015, -.02, .43, m.steel, .006))
    # plaque de commande à deux touches (verre noir, touches métal noir)
    objs.append(box(name + "_plaque", -.125, -.008, .98, .125, 0, 1.145, m.glass_black, .004))
    objs.append(box(name + "_touche_a", -.108, -.011, 1.0, -.006, -.007, 1.125, m.black, .003))
    objs.append(box(name + "_touche_b", .006, -.011, 1.0, .108, -.007, 1.125, m.black, .003))
    # porte-rouleau mural (bras noir, rouleau de papier)
    xs = paper * .34
    objs.append(box(name + "_pr_platine", xs - .025, -.01, .69, xs + .025, 0, .73, m.black, .003))
    objs.append(box(name + "_pr_bras", xs - .006, -.1, .704, xs + .006, -.008, .716, m.black, .003))
    tp = mat_plain("papier_toilette", "#f7f5f0", .92)
    roll = cyl(name + "_rouleau", 0, 0, -.05, .05, .056, tp, 48, .004); roll.rotation_euler = (0, math.pi / 2, 0)
    roll.location = (xs - paper * .055, -.075, .71); objs.append(roll)
    core = cyl(name + "_mandrin", 0, 0, -.06, .06, .008, m.black, 16, .001); core.rotation_euler = (0, math.pi / 2, 0)
    core.location = (xs - paper * .055, -.075, .71); objs.append(core)
    # balayette noire au sol, de l'autre côté
    xb = -paper * .33
    objs.append(cyl(name + "_balayette", xb, -.14, 0, .3, .045, m.black_paint, 40, .004))
    objs.append(cyl(name + "_balayette_manche", xb, -.14, .3, .43, .008, m.black, 16, .002))
    objs.append(cyl(name + "_balayette_bouton", xb, -.14, .43, .445, .016, m.black, 24, .004))
    return parent_group(name, objs, (cx, cy, 0), rot)


def kitchen_at(name, loc, rot, length, **kw):
    """Linéaire de cuisine construit le long d'un mur local (y = 0, ouvert vers +y), puis placé et orienté."""
    objs = kitchen_run(name, 0, length, 0, +1, **kw)
    return parent_group(name, objs, loc, rot)


def stool(name, loc, rot=0.0, h=.66):
    """Tabouret de bar en chêne : assise ronde légèrement creusée, quatre pieds évasés, repose-pieds."""
    m = mats(); objs = []
    objs.append(cyl(name + "_assise", 0, 0, h - .035, h, .19, m.oak, 64, .008))
    bm = bmesh.new()
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        top = Vector((math.cos(a) * .12, math.sin(a) * .12, h - .035)); base = Vector((math.cos(a) * .2, math.sin(a) * .2, 0))
        d = top - base
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=.016, radius2=.014, depth=d.length)
        bmesh.ops.transform(bm, matrix=d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=r["verts"])
        bmesh.ops.translate(bm, verts=r["verts"], vec=(top + base) / 2)
    objs.append(obj_from_bm(name + "_pieds", bm, m.oak, "z", 0))
    rg = bmesh.new(); bmesh.ops.create_circle(rg, cap_ends=False, segments=48, radius=.165)
    cu = bpy.data.curves.new(name + "_repose", "CURVE"); sp = cu.splines.new("POLY"); sp.points.add(47)
    for k, p in enumerate(sp.points): p.co = (math.cos(2 * math.pi * k / 48) * .165, math.sin(2 * math.pi * k / 48) * .165, .25, 1)
    sp.use_cyclic_u = True; cu.bevel_depth = .009; cu.materials.append(m.black); rg.free()
    objs.append(link(bpy.data.objects.new(name + "_repose", cu)))
    return parent_group(name, objs, loc, rot)


def entry_console(name, loc, rot=0.0, L=1.1):
    """Entrée : console en chêne sur pieds fins, miroir rond à cadre chêne, céramique et plateau à clés,
    patères noires."""
    m = mats(); objs = []
    objs.append(box(name + "_plateau", -L / 2, -.32, .78, L / 2, 0, .81, m.oak, .004, grain="x"))
    objs.append(box(name + "_tablette", -L / 2 + .04, -.3, .18, L / 2 - .04, -.02, .2, m.oak, .003, grain="x"))
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-.29, -.03): taper_leg(bm, sx * (L / 2 - .03), sy, 0, .78, .03, .024)
    objs.append(obj_from_bm(name + "_pieds", bm, m.oak, "z", .002))
    fr = cyl(name + "_miroir_cadre", 0, 0, 0, .025, .36, m.oak, 96, .004); fr.rotation_euler = (math.radians(90), 0, 0); fr.location = (0, -.002, 1.55); objs.append(fr)
    mi = cyl(name + "_miroir", 0, 0, 0, .006, .33, mat_plain("miroir", "#e8ecec", .02, metal=1.0), 96, .001); mi.rotation_euler = (math.radians(90), 0, 0); mi.location = (0, -.027, 1.55); objs.append(mi)
    for k in range(3):
        h = cyl(name + f"_patere{k}", 0, 0, 0, .07, .009, m.black, 16, .002); h.rotation_euler = (math.radians(90), 0, 0)
        h.location = (L / 2 + .25 + k * .16, 0, 1.75); objs.append(h)
    objs.append(cyl(name + "_vide_poche", -.28, -.16, .81, .835, .09, m.ceramic_dark, 48, .004))
    books_ = books(name + "_livres", .25, -.16, .2, 3, m.book_cols[:3], .1)
    books_.parent = None
    g = parent_group(name, objs, loc, rot)
    books_.parent = g; books_.matrix_parent_inverse.identity()
    return g


def open_shelves(name, x0, x1, y_wall, side, z_list=(.45, .9, 1.35, 1.8), d=.35):
    """Étagères murales en chêne (dressing, rangement) avec paniers et boîtes."""
    m = mats(); objs = []
    ya, yb = min(y_wall, y_wall + side * d), max(y_wall, y_wall + side * d)
    for z in z_list:
        objs.append(box(name + f"_planche{z}", x0, ya, z, x1, yb, z + .025, m.oak, .003, grain="x"))
    return objs
