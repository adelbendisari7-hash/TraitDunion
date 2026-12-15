"""Textures du restaurant Arabesque (voisin de gauche de la résidence), dessinées d'après les photos du 15/12/2026.
Usage : python -I textures_arabesque.py DOSSIER_SORTIE"""
import sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FONTS = "C:/Windows/Fonts/"
GOLD = (201, 164, 92)
rnd = random.Random(9)


def rosette(d, cx, cy, r, col=GOLD, w=6):
    """Rosace à huit pointes : deux carrés croisés, cercle et étoile intérieure (motif du logo)."""
    for k in range(2):
        pts = [(cx + r * math.cos(math.radians(45 * k + 90 * i)), cy + r * math.sin(math.radians(45 * k + 90 * i))) for i in range(4)]
        d.polygon(pts, outline=col, width=w)
    for rr in (r * .72, r * .38):
        star = []
        for i in range(16):
            a = math.radians(22.5 * i)
            q = rr if i % 2 == 0 else rr * .62
            star.append((cx + q * math.cos(a), cy + q * math.sin(a)))
        d.polygon(star, outline=col, width=max(2, w - 2))
    d.ellipse((cx - r * .16, cy - r * .16, cx + r * .16, cy + r * .16), outline=col, width=max(2, w - 2))


# 1. Bandeau d'enseigne : 17,2 m x 1,4 m
W, H = 6144, 500
im = Image.new("RGB", (W, H), (240, 238, 232)); d = ImageDraw.Draw(im)
fb = ImageFont.truetype(FONTS + "arialbd.ttf", 250)
fs = ImageFont.truetype(FONTS + "arial.ttf", 66)
fa = ImageFont.truetype(FONTS + "arialbd.ttf", 270)
rosette(d, int(W * .13), H // 2, 170, w=9)
rosette(d, int(W * .60), H // 2, 170, w=9)
d.text((int(W * .24), 70), "Arabesque", font=fb, fill=(28, 26, 26))
d.text((int(W * .245), 345), "RESTAURANT", font=fs, fill=(40, 38, 38))
# « أرابيسك » en formes de présentation, ordre visuel de gauche à droite
d.text((int(W * .70), 40), "\ufeda\ufeb4\ufef4\ufe91\ufe8d\ufead\ufe83", font=fa, fill=(28, 26, 26))
d.line((0, H - 6, W, H - 6), fill=(30, 30, 30), width=12)
im.save(os.path.join(OUT, "bandeau.png"))

# 2. Vitrine : verre sombre, intérieur chaud, grande rosace dorée et résille
W = H = 1024
im = Image.new("RGB", (W, H)); px = im.load()
for y in range(H):
    for x in range(W):
        t = y / H
        px[x, y] = (int(46 + 40 * (1 - t)), int(34 + 26 * (1 - t)), int(24 + 10 * (1 - t)))
d = ImageDraw.Draw(im)
for k in range(5):   # lustres et spots
    x = rnd.randint(120, 900); y = rnd.randint(80, 300)
    d.ellipse((x - 20, y - 8, x + 20, y + 8), fill=(255, 214, 150))
im = im.filter(ImageFilter.GaussianBlur(10)); d = ImageDraw.Draw(im)
for gx in range(0, W, 128):   # résille dorée fine
    for gy in range(0, H, 128):
        rosette(d, gx + 64, gy + 64, 46, col=(150, 120, 70), w=2)
rosette(d, W // 2, H // 2, 360, w=10)
im.save(os.path.join(OUT, "vitrine.png"))

# 3. Porte : fer forgé doré sur fond noir (deux vantaux)
W, H = 512, 1024
im = Image.new("RGB", (W, H), (14, 14, 15)); d = ImageDraw.Draw(im)
for vx in (0, W // 2):
    d.rectangle((vx + 14, 14, vx + W // 2 - 14, H - 14), outline=GOLD, width=8)
    for k in range(6):
        cy = 110 + k * 160
        d.arc((vx + 30, cy - 70, vx + W // 2 - 30, cy + 70), 180, 360, fill=GOLD, width=6)
        d.arc((vx + 60, cy - 40, vx + W // 2 - 60, cy + 90), 0, 180, fill=GOLD, width=5)
        d.line((vx + W // 4, cy - 70, vx + W // 4, cy + 90), fill=GOLD, width=4)
im.save(os.path.join(OUT, "porte.png"))

# 4. Garde-corps en fer forgé : volutes noires, fond transparent (motif d'1,2 m x 1 m)
W, H = 768, 640
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
BK = (16, 16, 17, 255)
d.rectangle((0, 0, W, 22), fill=BK); d.rectangle((0, H - 26, W, H), fill=BK)
for cx in (W // 4, 3 * W // 4):
    for s in (-1, 1):
        for k, r in enumerate((150, 110, 72, 38)):
            x0 = cx + s * 40
            d.arc((x0 - r, 140 - r // 2, x0 + r, 140 + r * 1.2), 180 if s < 0 else 270, 90 if s < 0 else 180, fill=BK, width=14)
            d.arc((x0 - r, 420 - r, x0 + r, 420 + r // 2 * 2), 0 if s < 0 else 90, 270 if s < 0 else 360, fill=BK, width=14)
    d.ellipse((cx - 46, 270, cx + 46, 362), outline=BK, width=14)
    d.line((cx, 22, cx, H - 26), fill=BK, width=12)
d.line((0, 0, 0, H), fill=BK, width=18); d.line((W - 1, 0, W - 1, H), fill=BK, width=18)
im.save(os.path.join(OUT, "ferronnerie.png"))

# 5. Pierre crème à joints (2,4 m x 2,4 m) : plaques de 1,2 m x 0,6 m, nuances et coulures
W = H = 1024
base = Image.effect_noise((W, H), 22).convert("L").filter(ImageFilter.GaussianBlur(3))
big = Image.effect_noise((W // 16, H // 16), 40).convert("L").resize((W, H), Image.BICUBIC)
im = Image.new("RGB", (W, H)); px = im.load(); b1 = base.load(); b2 = big.load()
for y in range(H):
    for x in range(W):
        n = (b1[x, y] - 128) * .10 + (b2[x, y] - 128) * .12
        px[x, y] = (int(231 + n), int(216 + n), int(192 + n * .9))
d = ImageDraw.Draw(im)
JC = (196, 180, 156)
for r in range(4):
    y = r * 256; d.line((0, y, W, y), fill=JC, width=3)
    off = 0 if r % 2 == 0 else 256
    for c in range(3):
        x = (off + c * 512) % W; d.line((x, y, x, y + 256), fill=JC, width=3)
for k in range(14):   # coulures légères sous les appuis
    x = rnd.randint(0, W); y = rnd.randint(0, H // 2); L = rnd.randint(120, 400)
    for j in range(L):
        a = (1 - j / L) * .12
        if y + j < H:
            for dx in range(-3, 4):
                if 0 <= x + dx < W:
                    r_, g_, b_ = px[x + dx, y + j]; px[x + dx, y + j] = (int(r_ * (1 - a)), int(g_ * (1 - a)), int(b_ * (1 - a * .8)))
im.save(os.path.join(OUT, "pierre.png"))

# 6. Enseigne verticale « Arabesque · Oran » (0,55 m x 2,6 m)
W, H = 300, 1400
im = Image.new("RGB", (W, H), (244, 243, 240)); d = ImageDraw.Draw(im)
rosette(d, W // 2, 150, 95, w=6)
d.text((W // 2 - 50, 250), "Oran", font=ImageFont.truetype(FONTS + "arial.ttf", 52), fill=(50, 50, 50))
txt = Image.new("RGBA", (1000, 220), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
td.text((10, 10), "Arabesque", font=ImageFont.truetype(FONTS + "arialbd.ttf", 170), fill=(28, 26, 26, 255))
txt = txt.rotate(90, expand=True)
im.paste(txt, (W // 2 - 110, 360), txt)
im.save(os.path.join(OUT, "enseigne.png"))

# 7. Balustres blancs (immeuble colonial de droite) : motif d'1 m x 0,9 m, fond transparent
W, H = 512, 460
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
WH = (238, 236, 230, 255)
d.rectangle((0, 0, W, 50), fill=WH); d.rectangle((0, H - 50, W, H), fill=WH)
for k in range(8):
    cx = 32 + k * 64
    d.ellipse((cx - 22, 150, cx + 22, 300), fill=WH)
    d.rectangle((cx - 9, 50, cx + 9, H - 50), fill=WH)
im.save(os.path.join(OUT, "balustres.png"))
print("ok", sorted(os.listdir(OUT)))
