"""Précalcul de l'éclairage du F6 (Blender / Cycles).

Usage :
  blender -b --factory-startup -P tools/bake_f6.py -- <dossier export> <dossier sortie> <résolution> <échantillons> <hdr jour> [force soleil]

Entrées (produites par tools/export-bake.mjs) : shell.glb, occluders.glb, sun.json
Sorties : f6-shell.glb (coque avec 2e jeu d'UV), lightmap.png (8 bits sRGB), lightmap.exr, bake.json
"""
import bpy, bmesh, sys, os, math, json, time
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, RES, SPP, HDR = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
SUN_STRENGTH = float(argv[5]) if len(argv) > 5 else None
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
log = lambda *a: print('[bake %5.0fs]' % (time.time() - t0), *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
vl = bpy.context.view_layer
scene.render.engine = 'CYCLES'

# ---------- périphérique de calcul ----------
device = 'CPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == t]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == t
                device = 'GPU'
                log('GPU', t, [d.name for d in gpus])
                break
        except Exception:
            pass
except Exception as e:
    log('préférences cycles indisponibles', e)
scene.cycles.device = device
scene.cycles.samples = SPP
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 1
scene.cycles.transmission_bounces = 2
scene.cycles.use_denoising = False
log('périphérique', device)

# ---------- import ----------
def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

shell_objs = imp(os.path.join(SRC, 'shell.glb'))
imp(os.path.join(SRC, 'occluders.glb'))
log('import', len(shell_objs), 'objets coque')

def join(objs, name):
    meshes = [o for o in objs if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    vl.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = vl.objects.active
    o.name = name
    o.data.name = name
    return o

shell_list = [o for o in shell_objs if o.name.startswith('Shell')]
ceil_list = [o for o in shell_objs if o.name.startswith('Ceiling')]
shell = join(shell_list, 'Shell')
ceil = join(ceil_list, 'Ceiling')

def clean(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    bm.normal_update()
    # faces jamais vues : dessous de la dalle, dessus du plafond
    kill = [f for f in bm.faces if (f.normal.z < -0.9 and f.calc_center_median().z < -0.3)
            or (f.normal.z > 0.9 and f.calc_center_median().z > 3.0)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = False
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    vl.objects.active = o
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception:
        pass

clean(shell)
clean(ceil)
log('coque', len(shell.data.polygons), 'faces ; plafond', len(ceil.data.polygons))

# ---------- UV de lumière (atlas commun) ----------
for o in (shell, ceil):
    uv = o.data.uv_layers.new(name='Lightmap')
    o.data.uv_layers.active = uv
    o.data.uv_layers[0].active_render = True
bpy.ops.object.select_all(action='DESELECT')
shell.select_set(True)
ceil.select_set(True)
vl.objects.active = shell
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
margin = 4.0 / RES
try:
    bpy.ops.uv.pack_islands(rotate=True, margin=margin)
except TypeError:
    bpy.ops.uv.pack_islands(margin=margin)
bpy.ops.object.mode_set(mode='OBJECT')
log('UV de lumière dépliées')

# ---------- image cible ----------
img = bpy.data.images.new('Lightmap', RES, RES, alpha=False, float_buffer=True)
mats = {m for o in (shell, ceil) for m in o.data.materials if m}
for m in mats:
    m.use_nodes = True
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    n.name = 'BAKE'
    m.node_tree.nodes.active = n

# ---------- ciel (soleil retiré) + soleil orienté comme dans le site ----------
world = bpy.data.worlds.new('Ciel')
scene.world = world
world.use_nodes = True
nt = world.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(HDR)
px = np.empty(env.image.size[0] * env.image.size[1] * 4, np.float32)
env.image.pixels.foreach_get(px)
px = px.reshape(-1, 4)
lum = px[:, :3].max(axis=1)
cap = max(float(np.percentile(lum, 99.6)), 1.0) * 1.5
px[:, :3] *= np.minimum(1.0, cap / np.maximum(lum, 1e-6))[:, None]
env.image.pixels.foreach_set(px.ravel())
tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Rotation'].default_value[2] = math.pi  # même orientation que three.js
nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
bg = nt.nodes['Background']
nt.links.new(env.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.0
log('ciel : soleil écrêté à', round(cap, 2))

sun_meta = json.load(open(os.path.join(SRC, 'sun.json')))
sx, sy, sz = sun_meta['dir']
light = bpy.data.lights.new('Soleil', 'SUN')
light.energy = SUN_STRENGTH if SUN_STRENGTH is not None else float(sun_meta['intensity'])
light.angle = math.radians(0.6)
light.color = (1.0, 0.94, 0.86)
sun = bpy.data.objects.new('Soleil', light)
scene.collection.objects.link(sun)
d = Vector((sx, -sz, sy)).normalized()  # repère three (Y haut) → Blender (Z haut)
sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
log('soleil', light.energy, tuple(round(v, 3) for v in d))

# plafonniers des pièces sans fenêtre (lumière chaude, comme lors d'une visite réelle)
LAMP_W = float(os.environ.get('LAMP_W_PER_M2', '0.8'))
for lp in sun_meta.get('lamps', []):
    area = lp['w'] * lp['d']
    n = 2 if area > 18 else 1
    for k in range(n):
        ld = bpy.data.lights.new('Plafonnier', 'AREA')
        ld.shape = 'DISK'
        ld.size = 0.35
        ld.energy = LAMP_W * area / n
        ld.color = (1.0, 0.86, 0.68)
        lo = bpy.data.objects.new('Plafonnier', ld)
        off = (k - (n - 1) / 2) * (lp['d'] / n if lp['d'] > lp['w'] else 0)
        offx = (k - (n - 1) / 2) * (lp['w'] / n if lp['w'] >= lp['d'] else 0)
        lo.location = (lp['x'] + offx, -(lp['z'] + off), 2.8)  # repère Blender (Z haut)
        scene.collection.objects.link(lo)
log('plafonniers', len(sun_meta.get('lamps', [])))

# ---------- calcul ----------
bpy.ops.object.select_all(action='DESELECT')
shell.select_set(True)
ceil.select_set(True)
vl.objects.active = shell
scene.render.bake.margin = 6
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6, use_clear=True)
log('calcul terminé')

img.filepath_raw = os.path.join(OUT, 'lightmap-brut.exr')
img.file_format = 'OPEN_EXR'
img.save()

# ---------- débruitage Intel Open Image Denoise (compositeur de Blender) ----------
def denoise(src_img):
    ng = bpy.data.node_groups.new('Debruitage', 'CompositorNodeTree')
    ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    n_in = ng.nodes.new('CompositorNodeImage')
    n_in.image = src_img
    dn = ng.nodes.new('CompositorNodeDenoise')
    for k, v in (('HDR', True), ('Prefilter', 'Accurate'), ('Quality', 'High')):
        try:
            dn.inputs[k].default_value = v
        except Exception as e:
            log('option débruitage ignorée', k, e)
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(n_in.outputs['Image'], dn.inputs['Image'])
    ng.links.new(dn.outputs['Image'], out.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    for o in scene.objects:
        o.hide_render = o.type != 'CAMERA'
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = scene.render.resolution_y = RES
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    path = os.path.join(OUT, 'lightmap-debruitee.exr')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return bpy.data.images.load(path)

try:
    clean_img = denoise(img)
    log('débruitage terminé')
except Exception as e:
    log('débruitage impossible, image brute conservée :', e)
    clean_img = img

# ---------- lissage sans débordement + encodage ----------
a = np.empty(RES * RES * 4, np.float32)
clean_img.pixels.foreach_get(a)
a = a.reshape(RES, RES, 4)[:, :, :3]
mask = (a.max(axis=2) > 1e-5).astype(np.float32)

def blur(x, sigma):
    r = int(sigma * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    y = np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 0, x)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 1, y)

sig = 0.7 if clean_img is not img else max(0.8, RES / 2048 * 1.2)
num = np.stack([blur(a[:, :, c] * mask, sig) for c in range(3)], axis=2)
den = blur(mask, sig)[:, :, None]
sm = np.where(den > 1e-4, num / np.maximum(den, 1e-4), 0.0)
sm = np.where(mask[:, :, None] > 0, sm, num / np.maximum(den, 1e-4))  # remplit les marges
l = sm.max(axis=2)[mask > 0]
p = float(np.percentile(l, 99.3))
scale = 0.92 / max(p, 1e-6)
v = np.clip(sm * scale, 0, 1)
enc = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)

out = bpy.data.images.new('LM8', RES, RES, alpha=False)
out.colorspace_settings.name = 'Non-Color'
rgba = np.concatenate([enc, np.ones((RES, RES, 1), np.float32)], axis=2).astype(np.float32)
out.pixels.foreach_set(rgba.ravel())
out.filepath_raw = os.path.join(OUT, 'lightmap.png')
out.file_format = 'PNG'
out.save()
log('carte de lumière enregistrée, échelle', round(scale, 4))

# ---------- export de la coque ----------
for m in mats:
    nd = m.node_tree.nodes.get('BAKE')
    if nd:
        m.node_tree.nodes.remove(nd)
bpy.ops.object.select_all(action='DESELECT')
shell.select_set(True)
ceil.select_set(True)
kw = dict(filepath=os.path.join(OUT, 'f6-shell.glb'), export_format='GLB', use_selection=True,
          export_texcoords=True, export_normals=True, export_materials='EXPORT', export_yup=True, export_apply=True)
for fmt in ('NONE', 'JPEG'):
    try:
        bpy.ops.export_scene.gltf(**kw, export_image_format=fmt)
        break
    except TypeError:
        continue
json.dump({'scale': scale, 'res': RES, 'spp': SPP, 'device': device, 'seconds': round(time.time() - t0)},
          open(os.path.join(OUT, 'bake.json'), 'w'))
log('terminé')
