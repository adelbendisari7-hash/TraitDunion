# Fichier autonome pour un autre PC : toutes les images embarquées, aucun chemin externe.
import bpy, sys, json
out = sys.argv[sys.argv.index("--") + 1]
missing = []
for im in bpy.data.images:
    if im.source in ("FILE", "SEQUENCE", "TILED") and im.packed_file is None:
        try: im.pack()
        except Exception as e: missing.append((im.name, str(e)[:80]))
libs = [l.filepath for l in bpy.data.libraries]
ext = [im.name for im in bpy.data.images if im.source == "FILE" and im.packed_file is None]
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("@@JSON@@" + json.dumps({"libraries": libs, "not_packed": ext, "errors": missing}))
