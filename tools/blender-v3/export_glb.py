"""Export web (glTF + textures partagées) du mobilier détaillé d'un étage, pour la marche du site.
- modificateurs figés (biseaux, subdivision, tissu), courbes converties en maillages ;
- matières « tex » reteintées et précalculées en textures 1024 px (couleur, rugosité) + normales ;
- matières procédurales (zellige, corde tressée, ensō) générées en images ;
- maillages trop lourds allégés (Decimate) au-delà de MAXTRI triangles.
Args : --name L|F4 --out <dossier site public/assets/interieurs> [--maxtri 25000]"""
import bpy, bmesh, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
import argparse
ap = argparse.ArgumentParser(); ap.add_argument("--name"); ap.add_argument("--out"); ap.add_argument("--maxtri", type=int, default=3000)
A = ap.parse_args(argv)
TEXD = os.path.join(A.out, "tex"); os.makedirs(TEXD, exist_ok=True)
SZ = 1024
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()


def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb_(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - .055)
def hexlin(h):
    h = h.lstrip("#"); return lin(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))


def load_px(path, size=SZ):
    im = bpy.data.images.load(path, check_existing=False); im.scale(size, size)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(size, size, 4)
    bpy.data.images.remove(im)
    return a


def save_img(name, rgb, size=SZ, color=True):
    """Écrit une image (tableau HxWx3 en valeurs d'affichage 0..1) dans tex/ et la recharge pour l'export."""
    path = os.path.join(TEXD, name + ".png")
    im = bpy.data.images.new(name, size, size, alpha=False)
    px = np.ones((size, size, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels[:] = px.ravel()
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return im


TEX = "C:/Users/Adel/Desktop/immobillier/blender-assets/textures/"
cache = {}


def export_material(m):
    """Matière équivalente exportable (images -> BSDF, transformation de texture)."""
    if m.name in cache: return cache[m.name]
    jp = json.loads(m["jp"]) if "jp" in m else None
    if jp is None:
        cache[m.name] = m; return m            # matières des modèles Poly Haven : déjà exportables
    x = bpy.data.materials.new("W_" + m.name); nt = x.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); L = nt.links.new
    def tex_chain(img, size, non_color=False):
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1); L(tc.outputs["UV"], mp.inputs["Vector"])
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; L(mp.outputs[0], t.inputs[0])
        return t
    k = jp["kind"]
    if k == "tex":
        base = f"{TEX}{jp['tex']}/{jp['tex']}"
        d = load_px(base + "_diff_2k.jpg")[..., :3]
        dl = lin(d)
        if jp["tint"]:
            bw = dl @ np.array([.2126, .7152, .0722])
            c = jp["contrast"]; lum = np.clip((bw - .1) / .8, 0, 1) * c + (1 - c / 2)
            tinted = lum[..., None] * hexlin(jp["tint"])[None, None, :]
            dl = dl * (1 - jp["mix"]) + tinted * jp["mix"]
        dl = dl * jp.get("bright", 1.0)
        ci = save_img("c_" + m.name, srgb_(dl))
        r = load_px(base + "_rough_2k.jpg")[..., 0]
        rr = jp["rough"][0] + r * (jp["rough"][1] - jp["rough"][0])
        ri = save_img("r_" + m.name, np.repeat(rr[..., None], 3, 2), color=False)
        L(tex_chain(ci, jp["size"]).outputs["Color"], b.inputs["Base Color"])
        L(tex_chain(ri, jp["size"], True).outputs["Color"], b.inputs["Roughness"])
        nf = base + "_nor_gl_2k.png"
        if not os.path.exists(nf): nf = base + "_nor_gl_2k.jpg"
        if os.path.exists(nf) and jp["nstr"] > 0:
            npx = load_px(nf)[..., :3]
            ni = save_img("n_" + jp["tex"], npx, color=False)
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = min(2.0, jp["nstr"])
            L(tex_chain(ni, jp["size"], True).outputs["Color"], nm.inputs["Color"]); L(nm.outputs["Normal"], b.inputs["Normal"])
        if jp.get("trans"):                     # voilages : transparence plutôt que transmission
            b.inputs["Alpha"].default_value = .62; x.surface_render_method = "BLENDED"
        if jp.get("coat"): b.inputs["Coat Weight"].default_value = jp["coat"]
        if jp.get("sheen"): b.inputs["Sheen Weight"].default_value = jp["sheen"]
    elif k == "plain":
        b.inputs["Base Color"].default_value = tuple(hexlin(jp["hexc"])) + (1,)
        b.inputs["Roughness"].default_value = jp["rough"]; b.inputs["Metallic"].default_value = jp["metal"]
        if jp.get("coat"): b.inputs["Coat Weight"].default_value = jp["coat"]
        if jp.get("emit"):
            b.inputs["Emission Color"].default_value = tuple(hexlin(jp["emit"])) + (1,); b.inputs["Emission Strength"].default_value = min(jp["emit_s"], 4)
        if jp.get("trans") or jp.get("alpha", 1) < 1:
            b.inputs["Alpha"].default_value = .22 if jp.get("trans", 0) >= .99 else .7; x.surface_render_method = "BLENDED"
    elif k == "zellige":
        n = SZ; t = int(n * jp["tile"]); rng = np.random.default_rng(3)
        yy, xx = np.mgrid[0:n, 0:n]
        ti, tj = xx // t, yy // t
        var = rng.uniform(-.07, .07, (n // t + 2, n // t + 2))[tj, ti]
        base_c = hexlin(jp["hexc"]) * (1 + var[..., None])
        wav = .03 * np.sin(xx / 9.0 + tj) * np.sin(yy / 11.0 + ti)
        col = base_c * (1 + wav[..., None])
        grout = ((xx % t) < 3) | ((yy % t) < 3)
        col[grout] = hexlin(jp["grout"])
        ci = save_img("c_" + m.name, srgb_(col))
        rr = np.where(grout, .85, .12 + .05 * np.abs(wav * 10)); ri = save_img("r_" + m.name, np.repeat(rr[..., None], 3, 2), color=False)
        L(tex_chain(ci, 1.0).outputs["Color"], b.inputs["Base Color"]); L(tex_chain(ri, 1.0, True).outputs["Color"], b.inputs["Roughness"])
        b.inputs["Coat Weight"].default_value = .3
    elif k == "cord":
        n = SZ; yy, xx = np.mgrid[0:n, 0:n]
        w1 = .5 + .5 * np.sin(xx / n * 2 * math.pi * 90); w2 = .5 + .5 * np.sin(yy / n * 2 * math.pi * 90)
        chk = ((xx // (n // 45)) + (yy // (n // 45))) % 2
        f = np.where(chk == 0, w1, w2)
        col = hexlin("#c7ae86")[None, None, :] * (.75 + .35 * f[..., None])
        ci = save_img("c_corde", srgb_(col)); L(tex_chain(ci, 1.0).outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .75
    elif k == "enso":
        n = SZ; yy, xx = np.mgrid[0:n, 0:n] / n
        d = np.hypot(xx - .4, (1 - yy) - .5); rng = np.random.default_rng(5)
        noise = rng.normal(0, .004, (n, n))
        ring = np.abs(d - .24 + noise) < .035
        gap = (xx > .62 * .8 / 1.0) & ((1 - yy) > .55)
        col = np.where((ring & ~gap)[..., None], hexlin("#1c1a18"), hexlin("#efe8da"))
        ci = save_img("c_enso", srgb_(col)); L(tex_chain(ci, 1.0).outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .9
    cache[m.name] = x
    return x


# ------------------------------------------------------------------ objets à exporter
srcs = [o for c in bpy.data.collections if c.name.startswith("Mobilier") for o in c.all_objects]
# version web : subdivision réduite des tissus et coussins (le rendu Blender garde la sienne)
for o in srcs:
    for md in getattr(o, "modifiers", []):
        if md.type == "SUBSURF": md.levels = 0 if ("couette" in o.name or "plaid" in o.name) else 1
dg = bpy.context.evaluated_depsgraph_get()
exp = bpy.data.collections.new("EXPORT"); sc.collection.children.link(exp)
tris = 0; n = 0
for o in srcs:
    if o.type not in ("MESH", "CURVE") or o.hide_render: continue
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    if not me.polygons: continue
    ob = bpy.data.objects.new("E_" + o.name, me); exp.objects.link(ob)
    ob.matrix_world = o.matrix_world.copy()
    for i, slot in enumerate(me.materials):
        if slot: me.materials[i] = export_material(slot)
    t = sum(len(p.vertices) - 2 for p in me.polygons)
    target = A.maxtri if t > A.maxtri else (int(t * .55) if t > 1500 else t)
    if target < t:
        d = ob.modifiers.new("Allègement", "DECIMATE"); d.ratio = target / t
        ev2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me2 = bpy.data.meshes.new_from_object(ev2)
        ob.modifiers.clear(); ob.data = me2; t = target
    tris += t; n += 1
# images des modèles Poly Haven : 1024 px
for im in bpy.data.images:
    if im.size[0] > 1024 and not im.name.startswith(("c_", "r_", "n_")):
        try: im.scale(1024, 1024)
        except Exception: pass
for o in list(sc.objects): o.select_set(False)
for o in exp.objects: o.select_set(True)
bpy.context.view_layer.objects.active = exp.objects[0]
path = os.path.join(A.out, f"mobilier_{A.name}.gltf")
bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", export_texture_dir="tex", use_selection=True,
                          export_apply=False, export_lights=False, export_cameras=False, export_yup=True,
                          export_image_format="WEBP", export_image_quality=78, export_materials="EXPORT",
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                          export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12)
# emprises au sol du mobilier (collisions de la marche), en coordonnées du plan
SKIPN = ("Tapis", "Voilage", "Lanterne", "cable", "tringle", "embout", "Rideau", "Spot", "Planche", "lumiere", "abatjour", "led", "miroir", "Art", "Enso", "TV", "ecran", "corps", "MurLattes", "MurTerre", "patere", "credence", "hauts", "portes_hautes", "hotte", "etagere", "plaque", "zone", "col_de_cygne", "robinet", "mitigeur", "bec", "Livres", "livre", "verre", "vide_poche")
foot = []
from mathutils import Vector
for ob in exp.objects:
    if any(k.lower() in ob.name.lower() for k in SKIPN): continue
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    z0, z1 = min(v.z for v in bb), max(v.z for v in bb)
    if z0 > .45 or z1 - z0 < .2: continue
    x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
    if (x1 - x0) * (y1 - y0) < .01: continue
    foot.append([round(x0 + 7.4, 3), round(y0, 3), round(x1 + 7.4, 3), round(y1, 3)])
fp = "C:/Users/Adel/Desktop/immobillier/site/src/three/"
allf = json.load(open(fp + "obstacles-v3.json")) if os.path.exists(fp + "obstacles-v3.json") else {}
allf[A.name] = foot; json.dump(allf, open(fp + "obstacles-v3.json", "w"))
for f in os.listdir(TEXD):
    if f.endswith(".png"): os.remove(os.path.join(TEXD, f))   # images intermédiaires (l'export écrit des WebP)
size = sum(os.path.getsize(os.path.join(A.out, f)) for f in os.listdir(A.out) if f.startswith(f"mobilier_{A.name}"))
print("@@JSON@@" + json.dumps({"objets": n, "triangles": tris, "fichier": path, "taille_mo": round(size / 1e6, 2)}))
