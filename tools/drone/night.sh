#!/bin/bash
# Enchaînement de la nuit pour le vol de drone. Usage : bash night.sh build | test | render | hero | post
# Chaque étape écrit son fichier ; on peut relancer une étape seule.
set -e
R=/c/Users/Adel/.claude/skills/blender-core/scripts/run_in_blender.py
IMMO=C:/Users/Adel/Desktop/immobillier
D=$IMMO/site/tools/drone
S=$IMMO/blender-assets/scenes/drone
O=$IMMO/blender-assets/oran
mkdir -p $S
case "$1" in
  build)
    echo "== $(date +%H:%M) quartier"
    python $R --blend $IMMO/blender-assets/scenes/exterieur_jour.blend $D/build_city.py -- --quartier $IMMO/site/public/assets/context/quartier.json \
      --geo $O/scene_geo.json --city $O/city_buildings_osm.json --roads $O/city_roads_osm.json --radius 1400 --save $S/drone_city.blend
    echo "== $(date +%H:%M) rues"
    python $R --blend $S/drone_city.blend $D/build_street.py -- --geo $O/scene_geo.json --roads $O/city_roads_osm.json --save $S/drone_street.blend
    echo "== $(date +%H:%M) monde"
    python $R --blend $S/drone_street.blend $D/build_world.py -- --geo $O/scene_geo.json --data $O --frames 150 --save $S/drone.blend
    echo "== $(date +%H:%M) couronne lointaine"
    python $R --blend $S/drone.blend $D/far_city.py -- --data $O --save $S/drone.blend
    echo "== $(date +%H:%M) allègement (un niveau de détail par arbre, textures 8 bits)"
    python $R --blend $S/drone.blend $D/fix_lod.py -- --save $S/drone.blend
    ;;
  test)   # images clés en demi-définition
    python $R --blend $S/drone.blend $D/render_drone.py -- --out $S/test --only ${2:-1,40,54,78,112,150} --percent 50 --samples 32 --deadline 23:59
    ;;
  render) # rendu complet, sans heure limite : jusqu'à la dernière image ou jusqu'à l'arrêt demandé par l'utilisateur
    python $R --blend $S/drone.blend $D/render_drone.py -- --out $S/frames --deadline ${2:-none}
    ;;
  hero)   # photo de façade dorée, même caméra que la dernière image du vol (2720 × 1536)
    python $R --blend $S/drone.blend --expr "import bpy; sc=bpy.context.scene; sc.frame_set(sc.frame_end); sc.render.resolution_x, sc.render.resolution_y = 2720, 1536; sc.cycles.samples=160; sc.render.filepath=r'$S/hero_dore.png'; bpy.ops.render.render(write_still=True)"
    ;;
  post)
    python -I $D/post_drone.py $S/frames $IMMO/site "$IMMO/Appartements/Vol drone Oran - Résidence Trait d'Union.mp4" --frames 150 --focus-x 0.5147
    ;;
esac
