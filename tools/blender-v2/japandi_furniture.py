p = r'C:/Users/Adel/AppData/Local/Temp/claude/s/830713238029/scratchpad/blend/build_interior.py'
s = open(p, encoding='utf-8').read()
i = s.index("# ================= L2 : séjour + cuisine ouverte")
j = s.index("# window light portals")
NEW = r'''# ---------------- Japandi furniture (procedural, low, oak + linen) ----------------
def cyl(name, x, y, r, h0, h1, mat, verts=48, bevel=.004):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h1 - h0, location=(x - 7.4, y, (h0 + h1) / 2))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"
    for pg in o.data.polygons: pg.use_smooth = True
    return o
def rot_rect(cx, cy, dx0, dy0, dx1, dy1, facing):
    """local rect (dx along width, dy along depth, +dy = back) rotated so the front faces `facing`."""
    if facing == "-y": return (cx + dx0, cy + dy0, cx + dx1, cy + dy1)
    if facing == "+y": return (cx - dx1, cy - dy1, cx - dx0, cy - dy0)
    if facing == "-x": return (cx + dy0, cy - dx1, cx + dy1, cy - dx0)
    return (cx - dy1, cy + dx0, cx - dy0, cy + dx1)  # +x
def R(cx, cy, dx0, dy0, dx1, dy1, facing, h0, h1):
    a, b, c, d = rot_rect(cx, cy, dx0, dy0, dx1, dy1, facing); return B(a, b, c, d, h0, h1)
def sofa(cx, cy, length, facing, depth=.95):
    hw, hd = length / 2, depth / 2
    box_mesh("Sofa_socle", [R(cx, cy, -hw + .06, -hd + .06, hw - .06, hd - .06, facing, 0, .1)], OAK, .004)
    box_mesh("Sofa_assise", [R(cx, cy, -hw + .18, -hd, hw - .18, hd, facing, .1, .3)], LINEN, .03)
    n = 3 if length > 2.2 else 2; w = (2 * hw - .36) / n
    box_mesh("Sofa_coussins", [R(cx, cy, -hw + .18 + k * w + .005, -hd + .02, -hw + .18 + (k + 1) * w - .005, hd - .2, facing, .3, .44) for k in range(n)], LINEN, .05)
    box_mesh("Sofa_dossier", [R(cx, cy, -hw + .18, hd - .22, hw - .18, hd, facing, .3, .78)], LINEN, .06)
    box_mesh("Sofa_bras", [R(cx, cy, -hw, -hd, -hw + .18, hd, facing, .1, .6), R(cx, cy, hw - .18, -hd, hw, hd, facing, .1, .6)], LINEN, .05)
    box_mesh("Sofa_plaid", [R(cx, cy, hw - .7, -hd + .05, hw - .25, hd - .22, facing, .44, .47)], plain("J_plaid", "#8a7d6b", .9), .02)
def chair(cx, cy, facing):
    box_mesh("Chaise_assise", [R(cx, cy, -.22, -.22, .22, .2, facing, .43, .47)], OAKD, .006)
    legs = [R(cx, cy, sx - .018, sy - .018, sx + .018, sy + .018, facing, 0, .43) for sx in (-.19, .19) for sy in (-.19, .17)]
    legs += [R(cx, cy, sx - .018, .17, sx + .018, .206, facing, .43, .82) for sx in (-.19, .19)]
    box_mesh("Chaise_pieds", legs, OAKD, .004)
    box_mesh("Chaise_dossier", [R(cx, cy, -.2, .17, .2, .2, facing, .68, .8)], OAKD, .006)
    box_mesh("Chaise_galette", [R(cx, cy, -.19, -.19, .19, .16, facing, .47, .5)], LINENW, .015)
def table_round(cx, cy, r=.6):
    cyl("Table_plateau", cx, cy, r, .72, .76, OAK)
    cyl("Table_pied", cx, cy, .07, .04, .72, OAK)
    cyl("Table_base", cx, cy, .3, 0, .04, OAK)
def coffee(cx, cy, r=.5):
    cyl("Basse_plateau", cx, cy, r, .3, .34, OAK); cyl("Basse_pied", cx, cy, r * .7, 0, .3, OAK, bevel=.002)
def lounge(cx, cy, facing):
    box_mesh("Fauteuil_cadre", [R(cx, cy, -.38, -.38, .38, .38, facing, 0, .12)], OAKD, .006)
    box_mesh("Fauteuil_assise", [R(cx, cy, -.36, -.36, .36, .3, facing, .12, .38)], LINENW, .04)
    box_mesh("Fauteuil_dossier", [R(cx, cy, -.36, .18, .36, .38, facing, .12, .78)], LINENW, .05)
    box_mesh("Fauteuil_bras", [R(cx, cy, -.38, -.36, -.3, .36, facing, .12, .55), R(cx, cy, .3, -.36, .38, .36, facing, .12, .55)], OAKD, .006)
def pouf(cx, cy, r=.3): cyl("Pouf", cx, cy, r, 0, .42, RUG, bevel=.03)
def artwork(face, a, b, h0, h1, axis="x"):
    """thin oak frame + print hung on a wall plane; axis='x' -> wall at plan x=face (spans y a..b)."""
    if axis == "x":
        box_mesh("Cadre", [B(face - .03, a, face, b, h0, h1)], OAK, .002)
        box_mesh("Toile", [B(face - .032, a + .05, face - .03, b - .05, h0 + .05, h1 - .05)], plain("J_toile", "#e6ddcd", .9))
        m = (a + b) / 2; box_mesh("Trait", [B(face - .034, m - .12, face - .032, m + .18, h0 + .25, h1 - .2)], BLACK)
    else:
        box_mesh("Cadre", [B(a, face, b, face + .03, h0, h1)], OAK, .002)
        box_mesh("Toile", [B(a + .05, face + .03, b - .05, face + .032, h0 + .05, h1 - .05)], plain("J_toile", "#e6ddcd", .9))
        m = (a + b) / 2; box_mesh("Trait", [B(m - .15, face + .032, m + .1, face + .034, h0 + .3, h1 - .2)], BLACK)

# ================= L2 : séjour + cuisine ouverte (x 5.05–9.45, y 0.25–8.5) =================
slats(5.05, .8, 4.1, 0, 2.7, +1)
box_mesh("L2_meubleTV", [B(5.09, 1.3, 5.52, 3.6, .12, .5)], OAK, .006)
box_mesh("L2_meubleTV_pieds", [B(5.12, 1.35, 5.16, 1.39, 0, .12), B(5.12, 3.51, 5.16, 3.55, 0, .12), B(5.45, 1.35, 5.49, 1.39, 0, .12), B(5.45, 3.51, 5.49, 3.55, 0, .12)], BLACK)
box_mesh("L2_TV", [B(5.13, 1.75, 5.17, 3.15, 1.0, 1.8)], plain("J_ecran", "#0b0c0d", .08, coat=1))
sofa(8.62, 2.45, 2.4, "-x")
coffee(7.05, 2.45, .48)
rug(6.0, 1.0, 8.75, 3.9)
lounge(6.35, .95, "+y")
plant(5.4, .6, 4.2); plant(9.0, .62, 3.4)
gltf("ceramic_vase_01", (7.05, 2.3, .34))
artwork(9.2, 1.8, 3.1, 1.25, 2.05)
pendant(7.05, 2.45, 2.45, .22, 25)
table_round(7.45, 5.25, .58)
for f, (dx, dy) in (("+y", (0, -.72)), ("-y", (0, .72)), ("-x", (.72, 0))):
    chair(7.45 + dx, 5.25 + dy, f)
pendant(7.45, 5.25, 1.85, .28, 35)
box_mesh("L2_bas", [B(5.05, 6.0, 5.65, 8.4, .1, .86)], OAK, .004)
box_mesh("L2_socle", [B(5.08, 6.0, 5.6, 8.4, 0, .1)], BLACK)
box_mesh("L2_plan", [B(5.05, 5.98, 5.68, 8.42, .86, .9)], TOP, .003)
box_mesh("L2_credence", [B(5.05, 6.0, 5.07, 8.4, .9, 1.5)], WTILE)
box_mesh("L2_etagere", [B(5.05, 6.2, 5.35, 8.2, 1.62, 1.66)], OAK, .003)
box_mesh("L2_colonne", [B(5.05, 8.42, 5.7, 8.5, 0, 2.35)], OAK)
box_mesh("L2_evier", [B(5.2, 7.0, 5.55, 7.55, .78, .905)], STEEL)
box_mesh("L2_robinet", [B(5.12, 7.25, 5.16, 7.29, .9, 1.22), B(5.12, 7.25, 5.32, 7.29, 1.18, 1.22)], BLACK)
box_mesh("L2_penin", [B(5.7, 6.0, 9.2, 6.6, .1, .86)], OAK, .004)
box_mesh("L2_penin_top", [B(5.68, 5.98, 9.22, 6.62, .86, .9)], TOP, .003)
for x in (6.4, 7.4, 8.4): pendant(x, 6.3, 1.95, .13, 10)
gltf("ceramic_vase_01", (5.3, 6.4, .9), 0, (.8, .8, .8))

# ================= L1 : séjour et salle à manger (x 5.05–9.45, y 8.75–16.88) =================
slats(5.05, 13.3, 16.7, 0, 2.7, +1)
sofa(5.55, 15.0, 2.6, "+x")
coffee(7.05, 15.0, .5)
rug(6.1, 13.6, 8.7, 16.5)
lounge(8.4, 15.7, "-x")
pouf(8.35, 14.2, .28)
plant(9.05, 16.55, 4.4)
pendant(7.05, 15.0, 2.45, .24, 25)
table_round(7.25, 11.0, .62)
for f, (dx, dy) in (("+y", (0, -.78)), ("-y", (0, .78)), ("+x", (-.78, 0)), ("-x", (.78, 0))):
    chair(7.25 + dx, 11.0 + dy, f)
pendant(7.25, 11.0, 1.85, .3, 40)
box_mesh("L1_buffet", [B(8.97, 9.95, 9.45, 12.4, .15, .75)], OAK, .006)
box_mesh("L1_buffet_pieds", [B(9.0, 10.0, 9.04, 10.04, 0, .15), B(9.0, 12.31, 9.04, 12.35, 0, .15), B(9.38, 10.0, 9.42, 10.04, 0, .15), B(9.38, 12.31, 9.42, 12.35, 0, .15)], BLACK)
gltf("ceramic_vase_01", (9.2, 10.5, .75))
artwork(9.45, 10.6, 11.9, 1.15, 2.0)

# ================= L1 : chambre 2 (x 0.1–4.65, y 13.84–16.88) =================
box_mesh("Ch2_tete", [B(.1, 14.0, .16, 16.4, .25, 1.15)], OAK, .004)
slats(.16, 14.0, 16.4, 1.15, 2.6, +1, w=.04, gap=.06, depth=.025)
box_mesh("Ch2_plateforme", [B(.16, 14.3, 2.3, 16.1, 0, .25)], OAK, .006)
box_mesh("Ch2_matelas", [B(.2, 14.35, 2.25, 16.05, .25, .47)], LINENW, .04)
box_mesh("Ch2_couette", [B(.85, 14.3, 2.3, 16.1, .47, .53)], LINEN, .03)
box_mesh("Ch2_oreillers", [B(.25, 14.45, .7, 15.15, .47, .62), B(.25, 15.25, .7, 15.95, .47, .62)], LINENW, .06)
box_mesh("Ch2_chevet", [B(.18, 16.2, .68, 16.7, 0, .45)], OAK, .006)
gltf("ceramic_vase_01", (.43, 16.45, .45), 0, (.7, .7, .7))
pendant(.45, 16.45, 1.3, .14, 12)
box_mesh("Ch2_armoire", [B(4.0, 14.7, 4.6, 16.7, .05, 2.35)], OAK, .004)
box_mesh("Ch2_poignees", [B(3.98, 15.66, 4.0, 15.69, .9, 1.4), B(3.98, 15.71, 4.0, 15.74, .9, 1.4)], BLACK)
rug(1.3, 14.0, 3.5, 16.5)
plant(3.65, 16.55, 3.6)
artwork(13.84, 1.8, 3.2, 1.3, 2.1, axis="y")

# ================= L1 : salle de bain (x 0–3.2, y 4.2–6.5) =================
box_mesh("SdB_murs", [B(0, 4.2, 3.2, 4.205, 0, 2.4), B(0, 4.2, .005, 6.5, 0, 2.4)], TILE)
box_mesh("SdB_baignoire", [B(.02, 4.22, 1.7, 5.0, 0, .55)], TILE, .004)
box_mesh("SdB_cuve", [B(.1, 4.3, 1.62, 4.92, .35, .551)], CERAM, .03)
box_mesh("SdB_meuble", [B(.01, 5.35, .5, 6.35, .35, .8)], OAK, .005)
box_mesh("SdB_vasque", [B(.08, 5.6, .42, 6.1, .8, .92)], CERAM, .04)
box_mesh("SdB_robinet", [B(.015, 5.83, .17, 5.87, 1.0, 1.04), B(.015, 5.83, .055, 5.87, .92, 1.04)], BLACK)
bpy.ops.mesh.primitive_cylinder_add(radius=.36, depth=.02, location=(.02 - 7.4, 5.85, 1.55), rotation=(0, math.pi / 2, 0))
bpy.context.active_object.data.materials.append(plain("J_miroir", "#e8ecec", .02, 1.0))
bpy.ops.mesh.primitive_torus_add(major_radius=.37, minor_radius=.012, location=(.03 - 7.4, 5.85, 1.55), rotation=(0, math.pi / 2, 0))
bpy.context.active_object.data.materials.append(BLACK)
box_mesh("SdB_mitigeur", [B(.8, 4.205, .84, 4.3, .75, .79)], BLACK)
box_mesh("SdB_etagere", [B(1.9, 4.205, 2.9, 4.45, 1.2, 1.23)], OAK, .003)
gltf("ceramic_vase_01", (2.2, 4.32, 1.23), 0, (.6, .6, .6))
plant(2.9, 4.45, 2.5)
pendant(1.6, 5.4, 2.55, .16, 18)
ld = bpy.data.lights.new("SdB_led", "AREA"); ld.energy = 25; ld.size = .8; ld.color = (1, .85, .65)
lo = bpy.data.objects.new("SdB_led", ld); lo.location = (.25 - 7.4, 5.85, 2.05); lo.rotation_euler = (0, math.radians(90), 0); sc.collection.objects.link(lo)

'''
s = s[:i] + NEW + s[j:]
for a, b in [('    b.inputs["Emission Color"].default_value = srgb("#ffd9a8"); b.inputs["Emission Strength"].default_value = 3.0',
              '    b.inputs["Emission Color"].default_value = srgb("#ffd9a8"); b.inputs["Emission Strength"].default_value = .6'),
             ('camera("CAM_L2_sejour", (9.05, 7.4, 1.45), (5.9, 1.2), 16)', 'camera("CAM_L2_sejour", (8.95, 4.75, 1.45), (5.5, .9), 16)'),
             ('camera("CAM_L2_cuisine", (8.75, .75, 1.4), (5.4, 7.6), 17)', 'camera("CAM_L2_cuisine", (6.1, .7, 1.45), (6.9, 7.9), 17)'),
             ('camera("CAM_L1_sdb", (3.0, 6.35, 1.5), (.9, 4.4), 15)', 'camera("CAM_L1_sdb", (3.05, 6.3, 1.5), (.4, 4.9), 15)')]:
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s); print('ok')
