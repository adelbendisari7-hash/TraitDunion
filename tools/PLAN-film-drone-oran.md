# Plan : vol de drone hyper-réaliste sur Oran, des nuages jusqu'à la Résidence Trait d'Union (tout dans Blender)

Décisions de l'utilisateur (11/12/2026) :
- un vol qui part des nuages et descend sur l'immeuble ;
- Oran reconnaissable ;
- **hyper-réaliste**, sans « carreaux » (pas d'immeubles en boîtes avec des fenêtres répétées) ;
- suivre les skills adaptés ;
- **tout dans Blender** (pas de Higgsfield) ;
- **ne pas refaire toute la ville en détail : seulement notre immeuble et les bâtiments à proximité.**

**Lancement : à la fin du calcul en cours** (`panos_hd.sh`, fin estimée vers 1 h 30 le 12/12), et seulement si aucun autre
calcul lourd ne tourne.

---

## 1. Principe : deux échelles, reliées par un voile de nuage

- **De loin**, on montre Oran à une hauteur où les données réelles restent nettes : relief, mer, image satellite, repères.
  Aucun immeuble n'est modélisé à cette échelle.
- **De près**, on montre seulement notre immeuble et les bâtiments autour, modélisés en détail.
- **Entre les deux**, un dernier voile de nuage ou de brume de chaleur fait la transition. On ne passe jamais par la hauteur
  intermédiaire où une ville sans détails paraîtrait fausse.

## 2. Le vol, plan par plan (environ 15 s)

| # | Plan | Hauteur | Ce qu'on voit |
|---|------|---------|---------------|
| 1 | Au-dessus des nuages | ≈ 3 000 m | Mer de nuages dorée, soleil bas, avancée lente |
| 2 | Traversée | 2 500 → 1 800 m | Plongée dans la couche, voile blanc, ouverture |
| 3 | La baie d'Oran | ≈ 1 800 m | Mer et reflet du soleil, côte, port, Murdjadjo avec Santa Cruz, ville en image satellite |
| 4 | Voile de transition | descente rapide | Nappe de brume ou nuage bas, très court |
| 5 | Le quartier | 150 → 40 m | Sortie de la brume au-dessus du boulevard Wahrani Boumediene, arrivée sur la tour en façade A, cadrage final identique à la photo de façade |

Lumière : **fin d'après-midi, orange et doré**, avec le soleil bas à l'ouest, derrière le Murdjadjo. Skill
`blender-time-of-day` (golden ou sunset, brume par `--fog-visibility`, AgX).

## 3. Grande échelle (plans 1 à 3)

- **Relief** : Copernicus DEM GLO-30, gratuit. Il est importé comme carte de hauteur avec le skill `blender-environment-kits`
  (`terrain.py --heightmap`).
- **Sol** : image Sentinel-2 d'été sans nuages (10 m par pixel, nette à 1 800 m), corrigée en couleur dans des tons chauds.
- **Repères** : Santa Cruz (fort et chapelle) et le port (jetées, grues), modélisés simplement : ils font quelques pixels à
  cette distance. Leur position est vérifiée sur la carte.
- **Mer** : surface de vagues sur une grande étendue, reflet du soleil.
- **Nuages** : nuages en volume procéduraux dans Cycles, couche entre 1 800 et 2 600 m, puis la nappe de transition.
  Références dans `blender-time-of-day/references/fog-volumetrics.md`.

## 4. Petite échelle (plans 4 et 5) : notre immeuble et ses voisins

- **Notre immeuble** : façade A (`build_scene.py`), matériaux revus avec les skills `blender-pbr-materials` et
  `blender-texturing`. Sur une base propre, on ajoute de légères salissures, des traces sous les appuis de fenêtre et une
  brillance qui varie.
- **Bâtiments voisins** (environ 150 à 250 m autour, ceux qu'on voit dans le cadre) : on remplace les boîtes actuelles par des
  immeubles détaillés en geometry nodes (skill `blender-geometry-nodes`) :
  - fenêtres de types variés, persiennes et volets à moitié fermés au hasard ;
  - balcons, climatiseurs, linge, paraboles ;
  - commerces au rez-de-chaussée avec rideaux métalliques ;
  - toits-terrasses avec citernes et cages d'escalier ;
  - enduits blanc, beige, ocre et sable, avec des salissures différentes d'un immeuble à l'autre.
- **Au-delà** : les bâtiments plus lointains restent simples, mais noyés dans la brume dorée et flous à cause de la profondeur
  de champ. On ne les voit jamais nettement.
- **Rue** : palmiers et ficus répartis par le skill `blender-environment-kits`, voitures, marquage usé, trottoirs, lampadaires.
- **Contrôle** : skill `blender-asset-qa` (rien ne flotte, aucune surface ne se superpose).

## 5. Étapes et validations

1. **5 images clés** en définition moyenne, une par plan, environ 20 à 30 min de calcul → **validation n° 1**.
2. **Animatique** : tout le vol en basse définition et en rendu rapide, pour valider la trajectoire et le rythme →
   **validation n° 2**.
3. **Rendu final** : environ 180 images en 2560 × 1440 dans Cycles, avec échantillonnage adaptatif, débruitage OIDN et
   ressources partagées (skill `blender-rendering`). Il faut compter **8 à 14 h**, en une ou deux nuits.
4. La **photo de façade** et la suite du film sont recalculées dans le même quartier et la même lumière, pour un raccord
   invisible.

## 6. Intégration au site (`film.js`)

- Le vol est découpé en images WebP pilotées par le défilement :
  - ordinateur : 1920 px de large, environ 20 Mo ;
  - téléphone : recadrage vertical, environ 8 Mo.
- Chargement progressif.
- Titres : « Oran, El Bahia. » → « Face à la Méditerranée. » → « Haï Seddikia. » → « Résidence Trait d'Union. »
- Le même vol, en 30 images/s, sert d'ouverture au film promo de 2 minutes.

## 7. Crédits à afficher

« Contient des données Copernicus Sentinel modifiées (2026) » · « © les contributeurs d'OpenStreetMap ».
Signature Bendi Consult en fin de film.
