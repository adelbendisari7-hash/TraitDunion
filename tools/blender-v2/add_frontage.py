"""Front bâti continu le long du boulevard (immeubles R+3 à R+6 typiques d'Oran), de part et d'autre
de la résidence et de ses deux mitoyens. Réutilise les matériaux M_osm_* de context_osm.py.
Args: --save out.blend"""
import bpy, bmesh, sys, json, random, argparse
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--save"); A = ap.parse_args(argv)
rnd = random.Random(11)
mats = [m for m in bpy.data.materials if m.name.startswith("M_osm_") and m.name[6:].isdigit()]
roof = bpy.data.materials["M_osm_roof"]
bm = bmesh.new()
def block(x0, x1, y0, y1, h, mi):
    r = bmesh.ops.create_cube(bm, size=1)
    vs = r["verts"]
    for v in vs:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = 0 if v.co.z < 0 else h
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = len(mats) if abs(f.normal.z) > .5 else mi
n = 0
# côté résidence : de part et d'autre des mitoyens (x -19.4 et +18.4)
for side in (-1, 1):
    x = -19.6 if side < 0 else 18.6
    while abs(x) < 110:
        w = rnd.uniform(9, 17); h = rnd.choice([10.2, 13.4, 13.4, 16.6, 16.6, 19.8, 23.0])
        a, b = (x - w, x) if side < 0 else (x, x + w)
        block(a, b, rnd.uniform(-.2, .4), rnd.uniform(14, 22), h, rnd.randrange(len(mats)))
        x = a - .05 if side < 0 else b + .05; n += 1
# côté opposé, hors du champ de la caméra
for x0 in range(-130, -45, 14):
    block(x0, x0 + 13.6, -38, -18, rnd.choice([13.4, 16.6, 19.8]), rnd.randrange(len(mats))); n += 1
for x0 in range(26, 130, 14):
    block(x0, x0 + 13.6, -38, -18, rnd.choice([13.4, 16.6, 19.8, 23.0]), rnd.randrange(len(mats))); n += 1
me = bpy.data.meshes.new("Frontage"); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
me.materials.append(roof)
ob = bpy.data.objects.new("Frontage", me)
bpy.data.collections["OSM"].objects.link(ob)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
print("@@JSON@@" + json.dumps({"blocks": n}))
