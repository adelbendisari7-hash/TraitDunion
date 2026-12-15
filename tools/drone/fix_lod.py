# Allège la scène pour la mémoire du GPU intégré : un seul niveau de détail par arbre, textures d'arbres en 8 bits 1k.
import bpy, re, json, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
save = argv[argv.index("--save") + 1] if "--save" in argv else bpy.data.filepath
rep = {"removed": [], "kept": [], "img": 0}
pat = re.compile(r"^(.*)_LOD(\d+)(\.\d+)?$")
groups = {}
for o in bpy.data.objects:
    m = pat.match(o.name)
    if m: groups.setdefault(m.group(1), []).append((int(m.group(2)), o))
for base, lst in groups.items():
    lods = sorted(set(l for l, _ in lst))
    if base.startswith("pine_tree"):        # vus à plus d'1 km : niveau le plus léger
        keep = lods[-1]
    else:                                   # arbres de rue, vus à 30 m et plus
        keep = 1 if 1 in lods else lods[0]
    for l, o in lst:
        if l == keep: rep["kept"].append((o.name, len(o.data.polygons) if o.type == "MESH" else 0))
        else:
            rep["removed"].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
for im in list(bpy.data.images):
    fp = im.filepath.replace("\\", "/")
    if "/models/" not in fp or im.packed_file is not None: continue
    f = 2 if im.size[0] >= 1500 else 1
    if f == 1 and not im.is_float: continue
    w, h = im.size; c = im.channels
    a = np.empty(w * h * c, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h // f, f, w // f, f, c).mean(axis=(1, 3))
    nw = bpy.data.images.new(im.name + "_8", w // f, h // f, alpha=True, float_buffer=False)
    nw.colorspace_settings.name = im.colorspace_settings.name
    nw.alpha_mode = im.alpha_mode
    if c == 3: a = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], axis=2)
    nw.pixels.foreach_set(a.ravel()); nw.pack()
    im.user_remap(nw); bpy.data.images.remove(im); rep["img"] += 1
bpy.data.orphans_purge(do_recursive=True)
rep["faces_lib"] = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
rep["removed"] = len(rep["removed"])
bpy.ops.wm.save_as_mainfile(filepath=save, compress=False)
print("@@JSON@@" + json.dumps(rep))
