# Plan : intérieurs réalistes (Blender) pour la visite du site

**État : préparé le 9 décembre 2026. Ne démarre qu'au feu vert du maître d'ouvrage.**
L'ameublement est une proposition (style Japandi économique), pas un état réel du chantier.

Choix retenu, l'option C, en deux livrables :
1. **Visite photoréaliste à 360°** : une photo panoramique calculée dans Blender (Cycles) par pièce, avec des flèches pour passer de pièce en pièce. Fluide sur téléphone.
2. **Marche libre embellie** : les meubles en blocs sont remplacés par de vrais meubles modélisés, avec des arrondis, des plinthes et un éclairage précalculé dans Blender. Les collisions, la visite guidée et l'immeuble entier sont conservés.

## Étapes

| # | Étape | Sortie | Durée estimée |
|---|-------|--------|---------------|
| 1 | Inventaire et téléchargement des meubles CC0 (Poly Haven) manquants : lit double, lits simples, chevets, canapé bas, fauteuil, table et chaises de repas, meubles de cuisine, luminaires, tapis, rideaux, plantes, objets | `public/assets/models/…` (1K, glTF) | 20 min |
| 2 | Scène Blender **étage courant** (logements 1 et 2) et **F4 des 6e-7e** : murs, portes, façade et vitrages (`maquette-v2.json`) ; sols, plinthes et faïence par pièce (`rooms-v2.json`) ; mobilier Japandi complet dans **toutes** les pièces | `interieur-etage-courant.blend`, `interieur-f4.blend` | 1 h 30 |
| 3 | Contrôle qualité : contrôle QA du skill blender-asset-qa (z-fighting, faces inversées, échelle) et planches de vues | rapport, aperçus | 15 min |
| 4 | **Panoramas 360°** : caméra équirectangulaire à hauteur d'œil (1,60 m) au point de vue de chaque pièce. Cycles et OIDN, 4096 × 2048. Environ 33 pièces, plus le hall, l'escalier et les paliers | `public/img/360/*.webp` | 1 h 30 à 2 h de calcul |
| 5 | Liens entre pièces (flèches) : calculés depuis la grille de marche (`walk.js`), une pièce est reliée à ses voisines par une porte | `pano-v2.json` | 15 min |
| 6 | Visionneuse 360° dans la section Visite : glisser pour tourner, flèches pour avancer, fondu entre les pièces, plan miniature | `src/three/pano.js` | 1 h |
| 7 | Marche libre embellie : export glTF du mobilier (textures WebP, polygones limités pour le téléphone) et précalcul de la lumière de la coque. Pipeline de l'ancien `tools/bake_f6.py`, adapté à la v2 | `public/assets/baked-v2/` | 1 h 30 |
| 8 | Vérifications : compilation, tests Node (`tools/tests/*.mjs`), poids des fichiers, fluidité sur téléphone | | 30 min |

## Skills à utiliser

- **blender-core** : exécution de Blender sans interface (`run_in_blender.py`), règles de l'API 5.x, vérifications.
- **blender-scene-setup** : unités, collections, nommage, assets liés.
- **blender-pbr-materials** : bois de chêne, lin, béton ciré, céramique, métal, verre ; espaces colorimétriques.
- **blender-texturing** : légère usure, variations, faïence et joints.
- **blender-hardsurface-modeling** : biseaux et arrondis des meubles, menuiseries.
- **blender-lighting-lookdev** : lumière du jour par les baies (portails), lampes chaudes, exposition.
- **blender-time-of-day** : ciel d'après-midi d'Oran (même ambiance que les photos d'accueil).
- **blender-rendering** : Cycles sur la puce Intel (oneAPI), débruitage OIDN, rendus en lot (`render_batch.py`).
- **blender-asset-qa** : contrôle avant livraison (`qa_check.py`, planches de vues).
- **blender-export-pipelines** : export glTF vers le web (`export_asset.py`).
- **interior-design-expert** : implantation, circulations, éclairage par couches, palette Japandi.
- **threejs-textures**, **threejs-loaders**, **threejs-performance**, **threejs-interaction** : visionneuse 360°, chargement progressif, tenue sur téléphone.

Le skill « texture-baking » n'est pas installé. Le précalcul de la lumière reprend donc le script éprouvé `tools/bake_f6.py` (seconde coordonnée de texture et carte de lumière).

## Matériel et fichiers déjà prêts

- Blender 5.3, Cycles sur la puce Intel avec oneAPI : environ 35 s pour une image de 2400 × 1600.
- `src/three/maquette-v2.json` : géométrie de l'étude (façade A, intérieurs `in` / `in4`, mobilier de base).
- `src/three/rooms-v2.json` : pièces, sols et points de vue, calculés par `tools/rooms_flood.py`.
- `src/three/walk.js` : grille de marche et trajets, qui servent aussi à relier les panoramas.
- `tools/blender-v2/build_interior.py` et `japandi_furniture.py` : mobilier Japandi procédural déjà utilisé pour les 5 rendus (séjour, cuisine, chambre, salle de bain).
- `tools/blender-v2/build_scene.py`, `hero_render.py`, `context_osm.py`, `add_frontage.py` : scène extérieure et quartier, pour la vue par les fenêtres.
- Meubles Poly Haven déjà présents : canapé, fauteuils, chaises, tables, meuble bas, lampe, plantes, vase, cadre.
- Tests sans navigateur : `tools/tests/site_smoke.mjs`, `int_smoke.mjs`, `walk_smoke.mjs`.

## Exigence du maître d'ouvrage (10 décembre 2026) : niveau de détail

Aucun meuble « en bloc ». Chaque objet est modélisé avec ses vrais détails, comme dans un rendu d'architecte haut de gamme. Règles communes :
- **Aucune arête vive** : biseau de 2 à 6 mm sur toutes les arêtes (pièces en bois, plans de travail, façades), pour que la lumière accroche les angles.
- **Assemblages visibles** : jours de 2 à 3 mm entre les portes et les tiroirs, pieds assemblés sous le plateau, socles en retrait, chants des panneaux.
- **Textiles souples** : coussins, couettes, plaids et voilages en simulation de tissu, pour des plis, de l'affaissement et un drapé réels ; coutures et passepoils sur les coussins.
- **Matières scannées 2K**, fil du bois dans le bon sens, légères variations : aucune surface uniforme.
- **Vie dans les pièces** : livres, céramiques, plantes, plaid, serviettes, vaisselle. Juste ce qu'il faut, sans encombrer.

### Cahier des détails par pièce

**Séjour**
- Canapé bas : structure en chêne biseautée, pieds tournés. Assise et dossier en mousse recouverte de lin avec passepoil, coussins légèrement affaissés (tissu), deux coussins déco, un plaid jeté.
- Table basse ronde en chêne massif : chant arrondi, piètement en croix ; posés dessus, un plateau, un livre et une céramique.
- Meuble TV bas à lattes de chêne ; écran mince ; livres et vase.
- Tapis en laine épais, avec relief des fibres et bord fini.
- Suspension en papier, lampadaire en lin, plante haute (Poly Haven).
- Voilages en lin, translucides, avec plis et tringle.
- Panneau mural en chêne foncé derrière le canapé, plinthes en chêne.

**Coin repas**
- Table en chêne massif : plateau aux chants biseautés, pieds assemblés en retrait.
- Six chaises en chêne avec assise tressée ou en lin ; dossier en lattes courbées.
- Suspension au-dessus de la table, centre de table (bol ou vase avec branches).

**Cuisine**
- Meubles bas et hauts aux cotes du plan : façades en chêne sans poignées (prise de main fraisée), jours de 3 mm, socle en retrait de 6 cm.
- Plan de travail de 3 cm, clair (quartz ou terrazzo), chant poli.
- Évier en céramique ou inox sous plan, avec robinet col de cygne noir mat.
- Plaque à induction en verre (zones gravées), four encastré avec vitre et poignée, hotte intégrée, réfrigérateur intégré.
- Crédence en carreaux artisanaux mats (zellige), avec joints et légers défauts.
- Étagère ouverte en chêne avec bols, pots et planche à découper ; éclairage sous les meubles hauts.

**Chambres**
- Lit plateforme bas en chêne : tête de lit à lattes ou en panneau capitonné en lin, pieds en retrait.
- Matelas avec bordure, drap housse.
- Couette en lin froissée (simulation de tissu), plaid plié au pied du lit, trois ou quatre oreillers de tailles différentes.
- Chevets en chêne à un tiroir (jour, prise de main) avec lampe en céramique et abat-jour en lin, un livre, un verre.
- Armoire ou mur de rangement en chêne : portes à jours, poignées intégrées, plinthe.
- Tapis au pied du lit, voilages, un cadre posé, une plante.
- Chambres d'enfant (F4) : lit simple, bureau et chaise, étagère avec livres et jouets en bois.

**Salles de bain et WC**
- Meuble vasque suspendu en chêne, vasque à poser en céramique, robinet noir mat.
- Miroir rond rétroéclairé.
- Douche à l'italienne : paroi en verre avec profilé noir, mitigeur et pomme de douche, caniveau.
- Faïence avec joints (zellige ou grand format mat).
- Sèche-serviette, serviettes pliées, panier en osier, plante.
- WC suspendu avec plaque de commande, porte-papier.

**Entrée et paliers**
- Console en chêne, miroir, patères et banc ; porte palière avec poignée et judas.
- Escalier : nez de marche, main courante en chêne, garde-corps à barreaudage fin noir.

### Outils et skills, activés au moment de chaque étape

| Étape | Skill (activé à ce moment-là) | Usage |
|---|---|---|
| Mise en place de la scène | blender-scene-setup, blender-core | unités, collections par pièce, assets liés, `run_in_blender.py` |
| Modélisation des meubles | blender-hardsurface-modeling (`apply_stack.py`) | biseaux pondérés, normales pondérées, booléens propres pour les jours et prises de main |
| Motifs répétés (lattes, cannage, fibres du tapis) | blender-geometry-nodes (`gn_builder.py`) | lattes, assises tressées, fibres de tapis instanciées |
| Textiles | simulation de tissu Blender (blender-core) | couettes, coussins, plaids, voilages |
| Matières | blender-pbr-materials (`build_pbr_material.py`), blender-texturing (`smart_material.py`) | chêne, lin, céramique, zellige, quartz ; usure et variations légères |
| Aménagement | interior-design-expert | circulations, implantation, hauteurs, éclairage par couches |
| Lumière | blender-lighting-lookdev, blender-time-of-day | lumière du jour par les baies, ciel d'Oran l'après-midi, lampes chaudes |
| Contrôle | blender-asset-qa (`qa_check.py`, `review_shots.py`) | z-fighting, normales, échelle ; planches de vues de chaque meuble |
| Rendus et panoramas 360° | blender-rendering (`render_batch.py`) | Cycles sur la carte Intel, débruitage OIDN, équirectangulaire 4096 × 2048 |
| Export pour le site | blender-export-pipelines (`export_asset.py`) | glTF, textures WebP, nombre de polygones adapté au téléphone |
| Site | threejs-textures, threejs-loaders, threejs-performance, threejs-interaction | visionneuse 360°, chargement progressif, fluidité |

**Version web.** Le niveau de détail complet sert aux panoramas 360° et aux rendus. Pour la marche libre sur téléphone, on exporte une version allégée : même aspect, détails fins portés par les textures et la lumière précalculée.

## Inspiration (recherches du 9 décembre 2026)

Le principe Japandi : peu de choses, mais belles. Mobilier bas, chêne clair, lin, enduit blanc chaud, une note sombre, lumière douce.

**Cuisine.** Façades plates en chêne blanc à fil droit, sans poignées (prise de main intégrée), montées jusqu'au plafond. Enduit blanc chaud légèrement mat plutôt qu'un blanc pur. Crédence en carreaux artisanaux de type zellige mat, pas de métro brillant. Plan de travail clair (quartz ou terrazzo). Une note sombre, par exemple la colonne du four ou une suspension noire. Quincaillerie bronze ou laiton discrète. Une étagère ouverte en chêne avec céramiques.
Références : [Houzz, cuisine Japandi chêne et blanc](https://www.houzz.com/magazine/kitchen-of-the-week-open-feel-with-white-and-wood-japandi-style-stsetivw-vs~171229085), [Refined Simplicity, Santa Cruz](https://www.houzz.com/hznb/projects/refined-simplicity-santa-cruz-pj-vj~7795094), [Homebuilding : cuisines Japandi](https://www.homebuilding.co.uk/rooms/kitchen/japandi-kitchen-design), [Osmoz : enduit et chêne](https://www.osmoz.com/inspiration/osmoz-magazine/2075/cozy-japandi-kitchen-style-explained-for-warm-minimalist-homes).

**Séjour.** Canapé bas en chêne avec coussins en lin couleur avoine, pieds bois ou métal noir. Table basse en chêne, basse et ronde. Suspension en papier (lanterne). Un panneau mural en chêne teinté anthracite derrière le canapé, tout le reste chêne clair et crème. Tapis en laine épaisse. Plantes vertes, céramiques. Éviter l'accumulation d'objets, les motifs chargés et un éclairage trop sombre.
Références : [Homes & Gardens : séjours Japandi](https://www.homesandgardens.com/interior-design/japandi-living-room-ideas), [Castlery : matières Japandi](https://www.castlery.com/us/blog/japandi-materials), [Ideal Home : tendance 2026](https://www.idealhome.co.uk/all-rooms/living-room/are-japandi-living-rooms-going-to-be-on-trend-in-2026), [The Coolist : idées de séjours](https://www.thecoolist.com/japandi-living-room-ideas).

**Chambres.** Lit plateforme bas en chêne (pieds encastrés, tête de lit partielle). Linge de lit en lin superposé, tons taupe, gris ardoise et blanc cassé, froissé naturellement. Tapis de laine épais. Voilages légers. Mur de rangements en chêne intégrés. Chevets simples avec lampe en papier ou céramique.
Références : [IKEA, chambre Japandi](https://www.ikea.com/ca/en/rooms/bedroom/gallery/a-japandi-style-bedroom-pub7b4c8550), [Homes & Gardens : chambres Japandi](https://www.homesandgardens.com/interior-design/japandi-bedroom-ideas), [Living Etc](https://livingetc.com/ideas/japandi-bedroom-ideas), [Ideal Home, room recipe](https://www.idealhome.co.uk/all-rooms/bedroom/room-recipe-japandi-bedroom).

## Sources de modèles et de matières (licence CC0, libres pour un usage commercial)

**Poly Haven, retenus après examen des vignettes** (téléchargement automatique par l'API en glTF, 1K ou 2K) :
- modern_ceiling_lamp_01 (suspension globe) ;
- ceramic_vase_02, ceramic_vase_03 et ceramic_vase_04 (céramique blanche) ;
- wicker_basket_01, wooden_bowl_01 ;
- potted_plant_02, potted_plant_04, planter_pot_clay ;
- wooden_display_shelves_01 (casiers en chêne) ;
- side_table_01 (chevet ou bout de canapé en chêne) ;
- modern_wooden_cabinet (buffet à lattes, meuble TV) ;
- standing_picture_frame_01, decorative_book_set_01.

Écartés car hors style : les fauteuils et canapés classiques ou en cuir capitonné, les meubles gothiques et chinois.

**Matières Poly Haven** :
- bois : white_oak_veneer, oak_veneer_01, ash_veneer, hinoki_planks (cyprès japonais), japanese_cedar_planks ;
- textiles : rough_linen ;
- murs : clay_plaster, plastered_wall ;
- sols : terrazzo_tiles, smooth_concrete_floor, marble_tiles, wood_floor.

**Autres sources à vérifier au lancement** (licence page par page) :
- [ShareTextures](https://www.sharetextures.com/blog/free-modular-sofa-3d-models) : CC0, canapés modulaires réalistes ;
- [Benianus 3D](https://www.blendernation.com/2022/11/02/new-free-cc0-archviz-3d-models-benianus-3dnew-free-cc0-archviz-3d-models-benianus-3d/) : CC0, mobilier archviz pour Blender ;
- [Chocofur](https://blendermarket.com/products/chocofur-3d-models-for-arch-viz-in-blender-free-addon) : modules gratuits sous CC0 ;
- [ambientCG](https://ambientcg.com) : CC0, matières PBR.

**Modélisés sur mesure dans Blender**, car aucune source libre ne fournit de version Japandi réaliste :
- **lits plateformes** en chêne, avec le **linge de lit en simulation de tissu**, pour des plis et un drapé réels ;
- **canapé bas** en lin, coussins arrondis et légèrement affaissés (subdivision et tissu) ;
- **cuisines complètes** aux cotes du plan : façades en chêne, crédence, évier, plaque, four, hotte intégrée ;
- **chaises de repas** en chêne avec assise en lin ou en paille ;
- **tapis** en laine (texture avec relief), **voilages** translucides ;
- **salles de bain** : vasque, meuble en chêne, paroi vitrée, robinetterie noire mate.

## Points à valider avec le maître d'ouvrage

- Style : Japandi économique, comme les 5 rendus. Les deux variantes (chambres d'enfants, bureau) restent à proposer.
- Faut-il des panoramas de soirée (lampes allumées) en plus du jour ? Cela double le temps de calcul.
