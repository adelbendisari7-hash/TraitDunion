"""Remplace le WC d'une scène déjà construite par le modèle actuel de furniture.wc, puis enregistre sous --save.
Args : --kind L|F4 --save out.blend"""
import bpy, sys, os, argparse
argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--kind"); ap.add_argument("--save"); A = ap.parse_args(argv)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib, furniture as F
X = lambda px: px - 7.4
WCS = {"L": [("WC_L1", X(2.55), 8.3, 0.0, 1), ("WC_L2", X(12.05), 6.85, 0.0, 1)], "F4": [("WC_F4", X(1.42), 8.25, 0.0, -1)]}[A.kind]
for name, x, y, rot, side in WCS:
    old = bpy.data.objects[name]
    jlib.CUR["coll"] = old.users_collection[0]
    for o in [old] + list(old.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
    F.wc(name, x, y, rot, paper=side)
    print("WC remplacé", name)
if A.kind == "L":  # battant ouvert qui barre le WC du F3 : retiré pour la prise de vue (porte rabattue)
    for o in [o for o in bpy.data.objects if o.name == "Porte0" or o.name.startswith("Porte0_")]:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=A.save)
