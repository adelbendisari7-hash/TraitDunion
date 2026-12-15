"""Ambiances intérieures : variantes de matières appliquées à une scène d'étage déjà construite.
japandi (d'origine) · contemporain (noyer, gris perle, anthracite) · mediterraneen (granito, chêne miel,
blanc chaux, terracotta, zellige bleu). Chaque matière est reconstruite avec jlib puis substituée
(user_remap) à l'ancienne : objets, modificateurs et UV restent inchangés."""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import jlib

AMBIANCES = {
    "contemporain": {
        "parquet_chene": ("tex", dict(tex="wood_floor", size=1.6, tint="#6f5038", mix=.85, contrast=.6, rough=(.3, .5), nstr=.8, coat=.2)),
        "chene_blanc": ("tex", dict(tex="black_oak_veneer", size=.9, tint="#6b4b34", mix=.7, contrast=.55, rough=(.35, .55), nstr=.6, coat=.2)),
        "chene_fonce": ("tex", dict(tex="black_oak_veneer", size=.9, tint="#2b2724", mix=.75, contrast=.6, rough=(.4, .6), nstr=.6)),
        "enduit_argile": ("tex", dict(tex="clay_plaster", size=3.0, tint="#e2dfda", mix=1.0, contrast=.1, rough=(.82, .95), nstr=.12)),
        "enduit_terre": ("tex", dict(tex="clay_plaster", size=2.5, tint="#45484c", mix=1.0, contrast=.2, rough=(.8, .95), nstr=.15)),
        "lin_avoine": ("tex", dict(tex="rough_linen", size=.35, tint="#8f8c88", mix=1.0, contrast=.35, rough=(.82, .95), nstr=1.2, sheen=.6)),
        "lin_sauge": ("tex", dict(tex="rough_linen", size=.35, tint="#55606b", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)),
        "lin_terre": ("tex", dict(tex="rough_linen", size=.35, tint="#7b5d49", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)),
        "laine_tapis": ("tex", dict(tex="rough_linen", size=.12, tint="#b4afa7", mix=1.0, contrast=.6, rough=(.9, 1.0), nstr=2.5, sheen=.9)),
        "plan_quartz": ("tex", dict(tex="marble_tiles", size=1.6, tint="#f0efec", mix=.35, contrast=.4, rough=(.08, .22), nstr=.15, coat=.6)),
        "zellige_blanc": ("zellige", dict(hexc="#30353a", tile=.1, grout="#22262a")),
        "gres_sable": ("plain", dict(hexc="#6d6a66", rough=.6)),
    },
    "mediterraneen": {
        "parquet_chene": ("tex", dict(tex="terrazzo_tiles", size=1.4, tint="#ebe2d3", mix=.85, contrast=.45, rough=(.2, .4), nstr=.5, coat=.3)),
        "chene_blanc": ("tex", dict(tex="oak_veneer_01", size=.9, tint="#b98a56", mix=.6, contrast=.5, rough=(.38, .6), nstr=.6, coat=.15)),
        "chene_fonce": ("tex", dict(tex="oak_veneer_01", size=.9, tint="#8a5d38", mix=.65, contrast=.55, rough=(.4, .6), nstr=.6)),
        "enduit_argile": ("tex", dict(tex="clay_plaster", size=3.0, tint="#f6f2ea", mix=1.0, contrast=.12, rough=(.85, .97), nstr=.15)),
        "enduit_terre": ("tex", dict(tex="clay_plaster", size=2.5, tint="#c27a54", mix=1.0, contrast=.2, rough=(.8, .95), nstr=.15)),
        "lin_avoine": ("tex", dict(tex="rough_linen", size=.35, tint="#ebe2d0", mix=1.0, contrast=.3, rough=(.82, .95), nstr=1.2, sheen=.6)),
        "lin_sauge": ("tex", dict(tex="rough_linen", size=.35, tint="#3d5f7c", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)),
        "lin_terre": ("tex", dict(tex="rough_linen", size=.35, tint="#c47a52", mix=1.0, contrast=.35, rough=(.85, .95), nstr=1.2, sheen=.5)),
        "laine_tapis": ("tex", dict(tex="rough_linen", size=.12, tint="#d8c6a6", mix=1.0, contrast=.6, rough=(.9, 1.0), nstr=2.5, sheen=.9)),
        "zellige_blanc": ("zellige", dict(hexc="#2f6f82", tile=.1, grout="#e6dfd2")),
        "gres_sable": ("plain", dict(hexc="#c27a54", rough=.6)),
    },
}
LABELS = {"japandi": "Japandi", "contemporain": "Contemporain", "mediterraneen": "Méditerranéen"}


def apply(name):
    if name in (None, "", "japandi"): return []
    done = []
    for mname, (kind, kw) in AMBIANCES[name].items():
        old = bpy.data.materials.get(mname)
        if not old: continue
        old.name = mname + "__old"
        if kind == "tex": new = jlib.mat_tex(mname, **kw)
        elif kind == "plain": new = jlib.mat_plain(mname, **kw)
        else: new = jlib.mat_zellige(mname, **kw)
        old.user_remap(new)
        done.append(mname)
    return done
