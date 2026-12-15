#!/bin/bash
# 14/12/2026 : étages 1 à 5 en deux F3, exactement selon le plan du BET (2-BEN-Esquisse_A_Etage_courant_A0.dwg).
# Rendus du logement 1 (F3 traversant) dans la nouvelle scène etage_courant_F3.blend (build_floor_L.py).
# Pièces recalculées : séjour, coin repas, cuisine, chambre 2, dégagement. Chambre 1, salle de bain, WC et
# rangement sont identiques à l'ancienne version (mêmes murs, même mobilier, même point de vue) : panoramas repris.
# Usage : bash rendu_F3.sh <pano.json provisoire>     (les fichiers déjà calculés sont sautés)
R=/c/Users/Adel/.claude/skills/blender-core/scripts/run_in_blender.py
B=C:/Users/Adel/Desktop/immobillier/blender-assets/scenes
T=C:/Users/Adel/Desktop/immobillier/site/tools/blender-v3
P=$1
SC=$B/etage_courant_F3.blend
mkdir -p $B/panos_F3_hd $B/panos_F3_amb $B/photos_F3 $B/rendus_F3
todo() { local d=$1 pre=$2; shift 2; local t=(); for i in "$@"; do [ -f "$d/$pre$i.png" ] || t+=("$i"); done; echo "${t[@]}"; }

echo "== $(date +%H:%M) panoramas HD (fenêtres)"
L=$(todo $B/panos_F3_hd l_ l1-sejour l1-repas l1-cuisine l1-ch-2)
[ -n "$L" ] && python $R --blend $SC $T/render_panos.py -- --kind L --pano $P --out $B/panos_F3_hd --w 6144 --samples 48 --ev 2.1 --fill 0 --only $L 2>&1 | tail -1
echo "== $(date +%H:%M) panorama HD (dégagement, plafonnier)"
L=$(todo $B/panos_F3_hd l_ l1-degagement)
[ -n "$L" ] && python $R --blend $SC $T/render_panos.py -- --kind L --pano $P --out $B/panos_F3_hd --w 6144 --samples 48 --ev 2.1 --fill 40 --only $L 2>&1 | tail -1

for amb in contemporain mediterraneen; do
  echo "== $(date +%H:%M) ambiance $amb"
  L=$(todo $B/panos_F3_amb l_ l1-sejour_$amb l1-cuisine_$amb)
  [ -n "$L" ] && python $R --blend $SC $T/render_panos.py -- --kind L --pano $P --out $B/panos_F3_amb --w 2560 --samples 48 --ev 2.1 --ambiance $amb --only l1-sejour l1-cuisine 2>&1 | tail -1
done

echo "== $(date +%H:%M) photos des fiches"
[ -f $B/photos_F3/l_l1-ch-2.png ] || python $R --blend $SC $T/render_photos.py -- --kind L --pos $B/panos_F3_hd/positions_L.json --out $B/photos_F3 --shots l1-sejour:0.5 l1-cuisine:0.5 l1-ch-2:0.5 2>&1 | tail -1

echo "== $(date +%H:%M) rendus de l'étude"
[ -f $B/rendus_F3/ch2.png ] || python $R --blend $SC $T/render_v3.py -- --cams CAM_sejour CAM_cuisine CAM_repas CAM_ch2 --out $B/rendus_F3 --w 1600 --h 1067 --samples 160 --ev 2.1 2>&1 | tail -1

echo "== $(date +%H:%M) mobilier web (marche)"
python $R --blend $SC $T/export_glb.py -- --name L --out C:/Users/Adel/Desktop/immobillier/site/public/assets/interieurs 2>&1 | tail -1
echo "@@ fini $(date +%H:%M)"
