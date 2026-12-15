#!/bin/bash
# Panoramas 360° en très haute définition (6144 x 3072) pour les vidéos de visite.
# Mêmes réglages que les panoramas du site (exposition 2,1). Les pièces déjà calculées sont sautées.
# WC : nouveau modèle suspendu (scènes *_wc.blend faites par patch_wc.py), caméra depuis la porte (--at).
# Pièces sans fenêtre : plafonnier, luminosité recalée ensuite sur l'ancienne version (match_hd.py).
R=/c/Users/Adel/.claude/skills/blender-core/scripts/run_in_blender.py
B=C:/Users/Adel/Desktop/immobillier/blender-assets/scenes
T=C:/Users/Adel/Desktop/immobillier/site/tools/blender-v3
P=C:/Users/Adel/Desktop/immobillier/site/public/img/360/pano.json
O=$B/panos_hd
mkdir -p $O
run() { # scène kind fill pièces... [-- options]
  local blend=$1 kind=$2 fill=$3; shift 3
  local pre=l_; [ "$kind" = F4 ] && pre=f4_
  local todo=() extra=()
  while [ $# -gt 0 ]; do
    if [ "$1" = "--" ]; then shift; extra=("$@"); break; fi
    [ -f "$O/$pre$1.png" ] || [ -f "$O/$pre${1}_brut.png" ] || todo+=("$1"); shift
  done
  [ ${#todo[@]} -eq 0 ] && return
  echo "== $(date +%H:%M) $kind fill=$fill : ${todo[*]}"
  python $R --blend $B/$blend $T/render_panos.py -- --kind $kind --pano $P --out $O --w 6144 --samples 48 --ev 2.1 --fill $fill --only "${todo[@]}" "${extra[@]}" 2>&1 | tail -1
}
# F3
run etage_courant.blend L 0 l2-sejour l2-cuisine-ouverte l2-ch-1 l2-ch-2 l2-sdb
run etage_courant.blend L 40 l2-entree
run etage_courant_wc.blend L 40 l2-wc -- --at l2-wc=12.05,5.42,12.05,6.6
echo "@@ F3 fini $(date +%H:%M)"
# F4 traversant
run etage_courant.blend L 0 l1-sejour-et-salle-a-manger l1-repas l1-cuisine l1-ch-3 l1-ch-1 l1-salle-de-bain l1-sdb-2 l1-ch-2
run etage_courant.blend L 40 l1-degagement l1-dressing l1-rangement
run etage_courant_wc.blend L 40 l1-wc -- --at l1-wc=2.55,6.95,2.55,8.05
echo "@@ L1 fini $(date +%H:%M)"
# F4 des 6e et 7e
run f4_6e.blend F4 0 l1-hall l1-salon l1-ch-3 l1-degagement l1-cuisine l1-balcon l1-sdb l1-ch-1 l1-ch-2 l1-sdb-parentale
run f4_6e.blend F4 40 l1-couloir
run f4_6e_wc.blend F4 5 l1-wc -- --at l1-wc=1.0,7.38,1.42,8.0
echo "@@ F4 fini $(date +%H:%M)"
