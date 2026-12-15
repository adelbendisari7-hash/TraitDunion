"""Rendu du vol, image par image, dans un ordre qui garantit un vol complet même si le temps manque
(1 image sur 8, puis 1 sur 4, 1 sur 2, puis toutes). Les images déjà faites sont sautées (reprise après coupure).
Arrêt avant l'heure limite. Skill blender-rendering (Cycles, adaptatif + OIDN, données persistantes).

Args: --out DIR --deadline HH:MM [--frames a-b] [--percent 100] [--samples N] [--only 1,40,80]
Écrit DIR/progress.json après chaque image (durées, prévision de fin).
"""
import bpy, sys, os, json, time, argparse, datetime

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out"); ap.add_argument("--deadline", default="none"); ap.add_argument("--frames", default=None)
ap.add_argument("--percent", type=int, default=100); ap.add_argument("--samples", type=int, default=None); ap.add_argument("--only", default=None)
A = ap.parse_args(argv)
sc = bpy.context.scene
os.makedirs(A.out, exist_ok=True)
f0, f1 = (map(int, A.frames.split("-")) if A.frames else (sc.frame_start, sc.frame_end))
if A.only:
    order = [int(x) for x in A.only.split(",")]
else:
    order, seen = [], set()
    for step in (8, 4, 2, 1):
        for f in range(f0, f1 + 1, step):
            if f not in seen: seen.add(f); order.append(f)
    if f1 not in seen: order.insert(1, f1)
    else: order.remove(f1); order.insert(1, f1)
now = datetime.datetime.now()
if A.deadline == "none":
    dl = now + datetime.timedelta(days=30)          # sans heure limite : jusqu'à la dernière image (ou arrêt demandé)
else:
    hh, mm = map(int, A.deadline.split(":"))
    dl = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if dl < now: dl += datetime.timedelta(days=1)
sc.render.resolution_percentage = A.percent
if A.samples: sc.cycles.samples = A.samples
prefs = bpy.context.preferences.addons["cycles"].preferences
# carte NVIDIA (OptiX, sinon CUDA) si présente, sinon puce Intel (oneAPI), sinon processeur
dev_used = "CPU"
for kind in ("OPTIX", "CUDA", "ONEAPI"):
    try:
        prefs.compute_device_type = kind; prefs.refresh_devices()
        gpus = [dv for dv in prefs.devices if dv.type == kind]
        if not gpus: continue
        for dv in prefs.devices: dv.use = dv.type == kind
        sc.cycles.device = "GPU"; dev_used = kind + " : " + ", ".join(dv.name for dv in gpus); break
    except TypeError: continue
print("calcul sur", dev_used, flush=True)
done, times = [], []
for f in order:
    fp = os.path.join(A.out, f"f{f:04d}.png")
    if os.path.exists(fp) and os.path.getsize(fp) > 1000: continue
    avg = sum(times[-6:]) / len(times[-6:]) if times else 0
    if datetime.datetime.now() + datetime.timedelta(seconds=avg * 1.1) > dl:
        print("heure limite atteinte"); break
    t = time.time()
    sc.frame_set(f); sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t; times.append(dt); done.append(f)
    left = [g for g in order if not os.path.exists(os.path.join(A.out, f"g{g:04d}.png")) and not os.path.exists(os.path.join(A.out, f"f{g:04d}.png"))]
    json.dump({"last": f, "seconds": round(dt, 1), "avg": round(sum(times) / len(times), 1), "done": len(done), "left": len(left),
               "eta": (datetime.datetime.now() + datetime.timedelta(seconds=len(left) * sum(times[-6:]) / len(times[-6:]))).strftime("%H:%M"),
               "deadline": A.deadline}, open(os.path.join(A.out, "progress.json"), "w"))
    print(f"image {f} : {dt:.0f} s", flush=True)
print("@@JSON@@" + json.dumps({"rendered": done, "avg_s": round(sum(times) / max(1, len(times)), 1)}))
