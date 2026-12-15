"""Vidéo de visite d'un appartement à partir des panoramas photoréalistes (Cycles) du site.
Pour chaque pièce : tour complet à 360° avec léger mouvement vertical (sol, plafond, recoins),
mini-plan avec le point de vue et le cône de regard, nom et surface de la pièce, fondus enchaînés.

  python make_tour.py prepare <apt> <travail>            -> <travail>/<apt>/plan.json (lu par overlays.mjs)
  python make_tour.py render  <apt> <travail> <sortie.mp4> [--fps 60] [--test SECONDES]
apt : L2 (F3 sur rue), L1 (F3 traversant), F4 (6e-7e)."""
import sys, os, json, math, subprocess, argparse
import numpy as np, cv2

IMM = "C:/Users/Adel/Desktop/immobillier"
SITE = IMM + "/site"
PANOS = IMM + "/blender-assets/scenes/panos"
PANOS_IMG = os.environ.get("PANOS_IMG", PANOS)  # panos_hd pour la très haute définition
W, H = 1920, 1080

APTS = {
    "L2": dict(type="F3", titre="F3 sur rue · étages 1 à 5", sous="Appartement sur rue, étages 1 à 5", pre="l_", kind="L", lg=2, rooms_key="rooms",
               order=["l2-entree", "l2-sejour", "l2-cuisine-ouverte", "l2-ch-1", "l2-ch-2", "l2-sdb", "l2-wc"],
               sheet="1 - F3 (étages 1 à 5)/Plan F3 - etages 1 a 5.png"),
    "L1": dict(type="F3", titre="F3 traversant · étages 1 à 5", sous="Appartement traversant, étages 1 à 5", pre="l_", kind="L", lg=1, rooms_key="rooms",
               order=["l1-sejour", "l1-repas", "l1-cuisine", "l1-degagement", "l1-ch-2", "l1-rangement", "l1-wc", "l1-salle-de-bain", "l1-ch-1"],
               sheet="2 - F3 traversant (étages 1 à 5)/Plan F3 traversant - etages 1 a 5.png"),
    "F4": dict(type="F4", titre="F4 en attique · 6e et 7e étages", sous="Appartement en attique, 6e et 7e étages", pre="f4_", kind="F4", lg=1, rooms_key="f4rooms",
               order=["l1-hall", "l1-salon", "l1-ch-3", "l1-degagement", "l1-cuisine", "l1-balcon", "l1-sdb", "l1-wc", "l1-ch-1",
                      "l1-ch-2", "l1-couloir", "l1-sdb-parentale"],
               sheet="3 - F4 (6e et 7e étages)/Plan F4 - 6e et 7e etages.png"),
}
NOMS = {"Ch. 1": "Chambre 1", "Ch. 2": "Chambre 2", "Ch. 3": "Chambre 3", "SdB": "Salle de bain", "SdB 2": "Salle de bain 2",
        "SdB parentale": "Salle de bain parentale", "Repas": "Coin repas", "Hall": "Hall d'entrée"}
SMALL = ("wc", "rangement", "dressing", "couloir", "degagement")
WET = ("wc", "sdb", "salle-de-bain")  # appareils bas : caméra plongeante et champ large


def load_plan(apt):
    cfg = APTS[apt]
    pano = json.load(open(SITE + "/public/img/360/pano.json", encoding="utf-8"))["logements"][apt]["pieces"]
    byid = {p["id"]: p for p in pano}
    assert set(cfg["order"]) == set(byid), (set(byid) ^ set(cfg["order"]))
    pf = f"{PANOS_IMG}/positions_{cfg['kind']}.json"
    pos = json.load(open(pf if os.path.exists(pf) else f"{PANOS}/positions_{cfg['kind']}.json", encoding="utf-8"))
    model = json.load(open(SITE + "/src/three/maquette-v2.json", encoding="utf-8"))
    surf = {r[0]: r[1] for r in model[cfg["rooms_key"]] if r[4] == cfg["lg"]}
    rooms = []
    for rid in cfg["order"]:
        p = byid[rid]
        rooms.append(dict(id=rid, nom=NOMS.get(p["nom"], p["nom"]), surface=surf.get(p["nom"], ""), regard=p["regard"],
                          pos=pos[rid]["p"], yaw=pos[rid]["yaw"], img=f"{PANOS_IMG}/{cfg['pre']}{rid}.png",
                          dur=10.0 if any(k in rid for k in SMALL) else 13.0, **CAM))
        wet = any(k in rid for k in WET)
        if wet:
            rooms[-1].update(fov=104.0, pitch0=-30.0, amp=9.0, dur=13.0)
        if pos[rid].get("moved") == -1:  # point de vue imposé (WC) : face à la cuvette, balayage au lieu du tour
            rooms[-1].update(regard=0.5, sweep=0.17, pitch0=-33.0, amp=3.0, dur=11.0)
    return dict(type=cfg["type"], titre=cfg["titre"], sous=cfg["sous"], rooms=rooms)


CAM = dict(fov=86.0, pitch0=-7.0, amp=6.0)


# ---------- projection équirectangulaire -> perspective ----------
xs, ys = np.meshgrid(np.arange(W) - W / 2 + .5, H / 2 - np.arange(H) - .5)
_cache = {}


def rays_q(pitch_q, fov):
    """Tangage en demi-degrés : décalage en u et ordonnée v de chaque pixel (mis en cache)."""
    if _cache.get("fov") != fov:
        _cache.clear(); _cache["fov"] = fov
    if pitch_q not in _cache:
        f = (W / 2) / math.tan(math.radians(fov) / 2)
        t = math.radians(pitch_q / 2)
        n = np.sqrt(xs ** 2 + ys ** 2 + f ** 2)
        x, y, z = xs / n, ys / n, f / n
        y2 = y * math.cos(t) + z * math.sin(t)
        z2 = -y * math.sin(t) + z * math.cos(t)
        du = (np.arctan2(x, z2) / (2 * math.pi)).astype(np.float32)
        v = (0.5 - np.arcsin(np.clip(y2, -1, 1)) / math.pi).astype(np.float32)
        _cache[pitch_q] = (du, v)
    return _cache[pitch_q]


def rays(pitch_deg, fov):
    """Interpolation entre les deux demi-degrés voisins : tangage continu, sans à-coups."""
    q = pitch_deg * 2; q0 = math.floor(q); w = np.float32(q - q0)
    a, b = rays_q(q0, fov), rays_q(q0 + 1, fov)
    return a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w


PAD = 16


def load_pano(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    return np.ascontiguousarray(np.hstack([im[:, -PAD:], im, im[:, :PAD]])), im.shape[1], im.shape[0]


def view(pano, u_c, pitch_deg, fov=86.0):
    img, pw, ph = pano
    du, v = rays(pitch_deg, fov)
    mx = (np.mod(u_c + du, 1.0) * pw - .5 + PAD).astype(np.float32)
    my = v * ph - .5
    out = cv2.remap(img, mx, my, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    k = 0.3 if pw < 4000 else 0.12  # moins d'accentuation pour les panoramas HD
    blur = cv2.GaussianBlur(out, (0, 0), 1.1)
    return cv2.addWeighted(out, 1 + k, blur, -k, 0)


# ---------- étalonnage par pièce ----------
LIN = (np.arange(256) / 255.0) ** 2.2


def grade_lut(img, target=52.0, gmax=6.0):
    """Exposition et température par pièce : les rendus Cycles des pièces éclairées par les seules fenêtres
    sont sombres et très orangés. On vise une luminance médiane L* ≈ 52 sur la bande des murs, un blanc
    légèrement chaud (R/B ≈ 1,3, correction plafonnée), avec un écrêtage doux des fenêtres."""
    h, w = img.shape[:2]
    band = cv2.resize(img, (1024, 512), interpolation=cv2.INTER_AREA)[128:384]
    L = LIN[band]
    mean = L.reshape(-1, 3).mean(0)  # B, G, R
    f = float(np.clip((1.3 / (mean[2] / mean[0])) ** 0.5, 0.82, 1.0))
    wb = np.array([min(1 / f, 1.25), 1.0, f])
    med = np.median((L * wb).mean(2))
    tY = ((target + 16) / 116) ** 3
    g = min(gmax, max(1.0, tY / max(med, 1e-5)))
    W = 2.2 * g
    lut = []
    for c in range(3):
        v = LIN * g * wb[c]
        v = v * (1 + v / (W * W)) / (1 + v) * 1.22 ** 2.2
        lut.append(np.clip(v ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8))
    return np.stack(lut, 1)


def apply_lut(fr, lut):
    return np.dstack([cv2.LUT(fr[..., c], lut[:, c]) for c in range(3)])


# ---------- calques ----------
def load_rgba(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    return im


def over(dst, rgba, x=0, y=0, alpha=1.0):
    h, w = rgba.shape[:2]
    a = rgba[:, :, 3:4].astype(np.float32) / 255 * alpha
    roi = dst[y:y + h, x:x + w].astype(np.float32)
    dst[y:y + h, x:x + w] = (roi * (1 - a) + rgba[:, :, :3].astype(np.float32) * a).astype(np.uint8)


class MiniMap:
    def __init__(self, apt, work):
        info = json.load(open(f"{work}/mini/mini.json", encoding="utf-8"))[apt]
        src = load_rgba(f"{work}/mini/{apt}.png")
        self.bbox = info["bbox"]
        box = 300
        k = min(box / info["w"], box / info["h"])  # px vidéo par px CSS
        self.k = k * info["ppm"]  # px vidéo par mètre
        mw, mh = int(round(info["w"] * k)), int(round(info["h"] * k))
        self.map = cv2.resize(src, (mw, mh), interpolation=cv2.INTER_AREA)
        pad = 16
        self.pw, self.ph = mw + 2 * pad, mh + 2 * pad
        self.x0, self.y0 = W - 64 - self.pw, 52
        self.pad = pad

    def draw(self, frame, room, u_c, alpha=1.0):
        panel = np.zeros((self.ph, self.pw, 4), np.uint8)
        cv2.rectangle(panel, (0, 0), (self.pw - 1, self.ph - 1), (247, 250, 251, 236), -1)
        over_rgba(panel, self.map, self.pad, self.pad)
        bx0, by0, bx1, by1 = self.bbox
        cx = self.pad + (room["pos"][0] - bx0) * self.k
        cy = self.pad + (by1 - room["pos"][1]) * self.k
        th = (room["yaw"] + math.pi / 2) - (u_c - 0.5) * 2 * math.pi
        R = 58
        pts = [(cx, cy)]
        hf = math.radians(room["fov"])
        for a in np.linspace(th - hf / 2, th + hf / 2, 24):
            pts.append((cx + R * math.cos(a), cy - R * math.sin(a)))
        cone = np.zeros_like(panel)
        cv2.fillPoly(cone, [np.int32(np.round(np.array(pts) * 4))], (79, 123, 169, 150), cv2.LINE_AA, shift=2)
        over_rgba(panel, cone, 0, 0)
        c = (int(round(cx * 4)), int(round(cy * 4)))
        cv2.circle(panel, c, 9 * 4, (255, 255, 255, 255), -1, cv2.LINE_AA, shift=2)
        cv2.circle(panel, c, 6 * 4, (53, 48, 44, 255), -1, cv2.LINE_AA, shift=2)
        over(frame, panel, self.x0, self.y0, alpha)


def over_rgba(dst, src, x, y):
    h, w = src.shape[:2]
    a = src[:, :, 3:4].astype(np.float32) / 255
    d = dst[y:y + h, x:x + w].astype(np.float32)
    da = d[:, :, 3:4] / 255
    oa = a + da * (1 - a)
    rgb = (src[:, :, :3] * a + d[:, :, :3] * da * (1 - a)) / np.maximum(oa, 1e-6)
    dst[y:y + h, x:x + w] = np.dstack([rgb, oa * 255]).astype(np.uint8)


# ---------- mouvement ----------
def progress(t, T, ramp=1.6):
    """Avancement 0..1 à vitesse constante avec démarrage et arrêt adoucis."""
    v = 1.0 / (T - ramp)
    if t <= 0: return 0.0
    if t >= T: return 1.0
    if t < ramp: return v * t * t / (2 * ramp)
    if t > T - ramp: return 1.0 - v * (T - t) ** 2 / (2 * ramp)
    return v * (t - ramp / 2)


def pitch_at(s, r):
    # plongeant, descend vers le sol puis remonte au fil du tour
    return r["pitch0"] + r["amp"] * math.sin(2 * math.pi * s - 0.4)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def render(apt, work, out, fps, test=None):
    plan = load_plan(apt)
    d = f"{work}/{apt}"
    mini = MiniMap(apt, work)
    ovl = [load_rgba(f"{d}/room-{i}.png") for i in range(len(plan["rooms"]))]
    wm = load_rgba(os.path.join(os.path.dirname(os.path.abspath(__file__)), "filigrane.png"))  # logo Bendi en filigrane : blanc 30 % + ombre 16 %
    sheet = cv2.imdecode(np.fromfile(f"{IMM}/Appartements/{APTS[apt]['sheet']}", np.uint8), cv2.IMREAD_COLOR)
    sw = int(round(sheet.shape[1] * H / sheet.shape[0]))
    sheet = cv2.resize(sheet, (sw, H), interpolation=cv2.INTER_AREA)
    outro = cv2.imread(f"{d}/outro.png", cv2.IMREAD_COLOR)
    XF, INTRO, OUTRO = 0.9, 5.0, 4.5

    # programme : [(début, durée, quoi)]
    segs, t = [("intro", 0.0, INTRO)], INTRO - XF
    for i, r in enumerate(plan["rooms"]):
        segs.append((i, t, r["dur"]))
        t += r["dur"] - XF
    segs.append(("outro", t, OUTRO))
    total = t + OUTRO
    if test: total = min(total, test)

    panos, luts = {}, {}

    def frame_of(seg, lt):
        kind, _, T = seg
        if kind == "intro":
            z = 1.0 + 0.035 * lt / T
            fr = np.empty((H, W, 3), np.uint8); fr[:, :W // 2] = (247, 250, 251); fr[:, W // 2:] = (238, 241, 241)
            s = cv2.resize(sheet, None, fx=z, fy=z, interpolation=cv2.INTER_AREA)
            sh, sww = s.shape[:2]; oy, ox = (sh - H) // 2, (sww - sw) // 2
            s = s[oy:oy + H, ox:ox + sw]
            x = (W - sw) // 2; fr[:, x:x + sw] = s
            return fr
        if kind == "outro":
            return outro.copy()
        r = plan["rooms"][kind]
        if kind not in panos:
            panos.clear(); panos[kind] = load_pano(r["img"])
            luts[kind] = grade_lut(panos[kind][0][:, PAD:-PAD])
        s = progress(lt, T)
        u = r["regard"] + (r["sweep"] * math.sin(2 * math.pi * s) if r.get("sweep") else s)
        fr = apply_lut(view(panos[kind], u, pitch_at(s, r), r["fov"]), luts[kind])
        a = ease((lt - 0.3) / 0.7) * ease((T - lt - 0.2) / 0.5)
        over(fr, wm, 0, 0, ease(lt / 0.5) * ease((T - lt) / 0.5))
        over(fr, ovl[kind], 0, 0, a)
        mini.draw(fr, r, u % 1.0, a)
        return fr

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    n = int(round(total * fps))
    cache = {}
    for k in range(n):
        tt = k / fps
        act = [sg for sg in segs if sg[1] <= tt < sg[1] + sg[2]]
        frames = []
        for sg in act:
            frames.append((sg, frame_of(sg, tt - sg[1])))
        if len(frames) == 1:
            fr = frames[0][1]
        else:
            (sa, fa), (sb, fb) = frames[0], frames[-1]
            w = ease((tt - sb[1]) / XF)
            fr = cv2.addWeighted(fa, 1 - w, fb, w, 0)
        if tt < 0.6: fr = (fr * ease(tt / 0.6)).astype(np.uint8)
        if tt > total - 0.8: fr = (fr * ease((total - tt) / 0.8)).astype(np.uint8)
        ff.stdin.write(fr.tobytes())
        if k % (fps * 10) == 0: print(f"{apt} {tt:6.1f}/{total:.1f} s", flush=True)
    ff.stdin.close(); ff.wait()
    print("ok", out, f"{total:.1f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode"); ap.add_argument("apt"); ap.add_argument("work"); ap.add_argument("out", nargs="?")
    ap.add_argument("--fps", type=int, default=60); ap.add_argument("--test", type=float)
    A = ap.parse_args()
    if A.mode == "prepare":
        os.makedirs(f"{A.work}/{A.apt}", exist_ok=True)
        json.dump(load_plan(A.apt), open(f"{A.work}/{A.apt}/plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("plan", A.apt)
    else:
        render(A.apt, A.work, A.out, A.fps, A.test)
