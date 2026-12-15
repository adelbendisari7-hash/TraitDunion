#!/bin/bash
# Chaîne de rendus : photos d'intérieur, vues depuis les étages, panoramas d'ambiance. Chemins absolus.
R=/c/Users/Adel/.claude/skills/blender-core/scripts/run_in_blender.py
B=C:/Users/Adel/Desktop/immobillier/blender-assets/scenes
T=C:/Users/Adel/Desktop/immobillier/site/tools
echo "== vues des étages $(date +%H:%M)"
python $R --blend $B/exterieur_jour.blend $T/blender-v2/render_floorviews.py -- --out $B/vues --w 2560 --samples 32 2>&1 | tail -1
for amb in contemporain mediterraneen; do
  echo "== ambiance $amb L $(date +%H:%M)"
  python $R --blend $B/etage_courant.blend $T/blender-v3/render_panos.py -- --kind L --pano C:/Users/Adel/Desktop/immobillier/site/public/img/360/pano.json --out $B/panos_amb --w 2560 --samples 48 --ev 2.1 --ambiance $amb --only l1-repas l1-cuisine l2-sejour l2-cuisine-ouverte 2>&1 | tail -1
  echo "== ambiance $amb F4 $(date +%H:%M)"
  python $R --blend $B/f4_6e.blend $T/blender-v3/render_panos.py -- --kind F4 --pano C:/Users/Adel/Desktop/immobillier/site/public/img/360/pano.json --out $B/panos_amb --w 2560 --samples 48 --ev 2.1 --ambiance $amb --only l1-salon l1-cuisine 2>&1 | tail -1
done
echo "== fin $(date +%H:%M)"
