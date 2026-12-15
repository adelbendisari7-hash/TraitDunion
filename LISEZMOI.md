# Site vitrine : Résidence Trait d'Union

## ⚠ Programme 2026 (décembre 2026) : maquette v2, façade A

Le site présente désormais le **nouveau programme** :
- étages 1 à 5 : **2 F3 par étage**, exactement selon le plan du BET `2-BEN-Esquisse_A_Etage_courant_A0.dwg` (profondeur 13,84 m) :
  F3 traversant (102,21 m² au tableau du plan) et F3 sur rue (64,35 m²). Décision du 14/12/2026 : la bande arrière
  de 3,29 m et le F4 traversant qui l'utilisait sont abandonnés ; la mezzanine garde 17,13 m (sa toiture est visible derrière le 1er) ;
- étages 6 et 7 : **F4 d'origine du permis** (≈ 146 m² + balcon), en retrait ;
- RDC et mezzanine : commerces ; sous-sol : parking ;
- façade retenue : **variante A « Cadres ivoire »** (blanc cassé, panneaux et couronnement anthracite, RDC aspect travertin).

La maquette 3D vient de l'étude `../etude-v2/index.html` : `node tools/export-maquette-v2.js ../etude-v2/index.html sortie.json`
exporte toutes les boîtes (variantes `a:`, `b:`, `c:` par niveau, dalles `com:`, intérieurs `in` / `in4`).
On en garde `a:*`, `com:*`, `in*` dans `src/three/maquette-v2.json`, lu par `src/three/building-v2.js`.
Les plans 2D (`src/plans.js`, ids `L1`, `L2`, `F4`) sont tracés depuis ces mêmes données.

**Photos d'accueil, voisins réels (décembre 2026)** : `public/img/photo/jour|soir|nuit.webp` (residence.html, brochures, fiches)
et `jour-dore|soir-dore|nuit-dore.webp` (index.html) sont rendues dans la scène du vol (`blender-assets/scenes/drone/drone.blend`)
avec les **vrais voisins relevés sur les photos du 15/12/2026** (`../photos-reelles/`) : restaurant Arabesque à gauche
(RDC en granit noir et vitrines à rosaces dorées, bandeau « Arabesque RESTAURANT » + nom en arabe, étage vitré noir,
balcons galbés en fer forgé, attique), structure en béton inachevée et palissade bleue, immeuble blanc colonial R+2 à droite
et tour blanche R+9 derrière, grand palmier, jeune palmier, lampadaire LED et pins sur le trottoir.
- `tools/drone/textures_arabesque.py DOSSIER` : textures dessinées (bandeau, vitrines, porte, ferronnerie, pierre, enseigne, balustres),
  sorties dans `blender-assets/textures/arabesque/`.
- `tools/drone/voisins_reels.py` : découpe les immeubles génériques des deux côtés de la parcelle (modificateurs Geometry Nodes,
  rien n'est détruit dans le .blend) et construit les voisins réels.
- `tools/drone/rendu_voisins.py -- --moment jour|dore|soir|nuit --out F.png [--cam hero|rue|detail]` : applique les voisins puis rend
  (caméra `hero` = cadrage des photos du site ; `rue` et `detail` servent au contrôle). `jour` = mi-journée (ajouté à `hero_moment.py`).
- Lancement : `python ~/.claude/skills/blender-core/scripts/run_in_blender.py --blend drone.blend site/tools/drone/rendu_voisins.py -- --moment jour --out …`
  (environ 10 min par image en 2720 × 1536). Les anciennes images sont gardées dans `blender-assets/scenes/drone/voisins/ancien/`.

Ancienne chaîne (quartier en blocs génériques, plus utilisée) dans `tools/blender-v2/` :
`build_scene.py` (scène depuis l'export) → `scene_mood.py` (skill blender-time-of-day : afternoon / sunset / night)
→ `context_osm.py` → `add_frontage.py` → `hero_render.py --moment jour --polys polys.json`.
Les contours cliquables des étages (`src/photo-lots.json`) sont projetés par la caméra de rendu : à refaire si le cadrage change
(la caméra du vol, `DR_cam` à sa dernière image, est identique à `CAM_hero` : les contours restent valables).
Un clic sur un étage ouvre la maquette 3D sur la fiche du logement.

**Visite 3D** (`src/three/interior-v2.js`) : F3 traversant et F3 sur rue (étage courant, 3e), F4 des 6e-7e, mobilier Japandi.
Murs, portes et façade viennent de `maquette-v2.json` ; les pièces (sols, étiquettes, points de vue) de
`src/three/rooms-v2.json`, calculé par `python tools/rooms_flood.py src/three/maquette-v2.json src/three/rooms-v2.json`.

**Marche** (`src/three/walk.js`) : mode « Marcher » de la visite, collisions (murs, façades, meubles), sol suivi
marche par marche, trajets calculés (A*) d'une pièce à l'autre et d'un étage à l'autre ; « Visite guidée » enchaîne
toutes les pièces à pied ; « Immeuble entier » empile le hall, la mezzanine et les 7 étages avec l'escalier
(marches générées d'après les deux cages : étage courant et F4 d'origine). Manette tactile sur téléphone.

**Nuit** : derrière chaque vitrage, un fond de pièce ; environ une fenêtre sur deux s'allume le soir, vitrines éclairées.

**Plus utilisés** (ancien immeuble) : `photo-hero` d'origine (photos IA), `parcours.js` et vidéos, `interior.js` (F6),
`public/assets/baked/`. L'ancien site est sauvegardé dans `../site-ancien-sauvegarde/`.


Site d'une page avec maquette 3D interactive de l'immeuble, visite 3D du F6,
plans, prestations, galerie des rendus et formulaire de contact.

## Ajouts de décembre 2026 (présentation au promoteur)

**Signature Bendi Consult** : logo détouré (`../identite-bendi/`, scripts `detourer.py` et `web.py`) dans
`public/img/bendi/` : en-tête, plaque d'immeuble, intervenants, coin des visionneuses, cartouche des plans, pied de page.

**Fiche logement** (`src/fiche.js`) : ouvrable de partout et par lien direct `#logement-3-2` (à envoyer par WhatsApp).
Photos Blender (`public/img/photos/`, `tools/blender-v3/render_photos.py`, exposition harmonisée par `tools/vues/expo.py`),
plan, pièces, orientation, visite 360° de la pièce, vue depuis l'étage, partage. **Ma sélection** (bouton cœur de l'en-tête) :
favoris, comparaison, partage par `#selection-3-1,4-2`.

**Vue depuis chaque étage** : panoramas devant la façade côté boulevard, du 1er au 7e (`tools/blender-v2/render_floorviews.py`
sur `blender-assets/scenes/exterieur_jour.blend`). Le côté arrière n'est pas proposé : le quartier OpenStreetMap y est trop
vide pour être fidèle. À remplacer idéalement par de vraies photos 360° prises à chaque étage du chantier.

**Ambiances** de la visite 360° : Japandi, contemporain, méditerranéen (`tools/blender-v3/ambiances.py`, option `--ambiance`
de `render_panos.py`), pour les séjours et cuisines. `python tools/vues/publier_rendus.py` publie vues et ambiances.

**Brochures PDF** : `brochure.html?lot=3-2` (4 pages A4), générées par `node tools/brochures.mjs` (site servi en
`vite preview`) dans `public/brochures/`. Options : `--qr https://adresse-du-site` (QR code vers la fiche), `--lang ar`. Puis
`python tools/vues/compresser_pdf.py public/brochures/*.pdf` (images à 150 dpi : environ 0,8 Mo par brochure).

**Panneau de chantier** 3 × 2 m bilingue avec QR code : `panneau.html`, `node tools/panneau.mjs --qr https://adresse-du-site`.

**Version arabe** : `?lang=ar` (bouton « عربي » de l'en-tête), de droite à gauche, polices Noto Kufi / Noto Sans Arabic.
Traductions dans `tools/i18n_ar_build.py` (génère `src/i18n-ar.js` : `python tools/i18n_ar_build.py tools/i18n-base-fr.json`) ;
`node tools/i18n-collect.mjs` liste ce qui manque.

**Mode présentation** : lien du pied de page ou `?presentation` : 12 étapes au clavier (flèches, Échap).
**Mode hors ligne** : « Préparer le mode hors ligne » (pied de page) enregistre tout le site (service worker `dist/sw.js`,
généré à la construction). Fonctionne en https ou sur `localhost`, pas via l'adresse 192.168.x.x du réseau local.

**Échéancier** : plafonds légaux du décret exécutif 13-431 (20 / 15 / 35 / 25 / 5 %), `src/config.js`.

## Version de démonstration

Le site sert pour l'instant de **proposition commerciale** : `demo: true` dans `src/config.js`
affiche des bandeaux « Données d'exemple » sur les sections Achat et Chantier. Passer à `false`
une fois les vraies informations saisies.

Tout se remplit dans `src/config.js` :
- `achat` : date de livraison, n° de permis, prix « à partir de » (en DA), échéancier de paiement ;
- `chantier` : étapes, dates, statut (`fait`, `en-cours`, `a-venir`), avancement (%) et photos
  (fichiers à déposer dans `public/img/chantier/`, ex. `photos: ['img/chantier/2025-03.jpg']`) ;
- `whatsapp` : active le bouton WhatsApp flottant (sinon il renvoie vers le formulaire) ;
- `formulaire.endpoint` : URL Google Apps Script pour recevoir les demandes dans Google Sheets
  (code et mode d'emploi dans `tools/formulaire-google-sheets.gs`). Chaque demande indique le lot choisi.

## Visite 3D : F6, F4 et styles de décoration

La section Visite propose le F6 (3e-4e) et le F4 (5e-7e), et trois styles : Classique, Moderne,
Oriental (murs, sol des pièces de vie, salon, textiles). Le F6 bénéficie de l'éclairage précalculé ;
le F4 est en éclairage temps réel.

## Avant la mise en ligne : à compléter

Ouvrir `src/config.js` et remplacer :

- `telephone` et `email` (actuellement fictifs) ;
- `whatsapp` : numéro au format international sans « + » (ex. `213550000000`).
  S'il est rempli, le formulaire ouvre WhatsApp ; sinon, il ouvre la messagerie e-mail ;
- `promoteur`, `horaires`, et éventuellement `architecte` (crédit en pied de page).

À vérifier dans les textes (`index.html`) :

- le nombre de logements par typologie : 2 F6 (3e-4e) et 3 F4 (5e-7e). Le dossier
  ne contient pas de plan du 7e étage : il est supposé identique aux 5e et 6e ;
- la terrasse en toiture : le PowerPoint la dit « accessible », le DWG « inaccessible » ;
- les surfaces (≈ 157 m² et ≈ 124 m²) : ce sont les sommes des surfaces de pièces
  inscrites dans `les surfaces.dwg` ;
- l'image de partage (`public/img/og.jpg`) : une fois le nom de domaine connu, mettre l'adresse
  complète dans les balises `og:image` et `image` (JSON-LD) d'`index.html`
  (ex. `https://www.residence-traitdunion.dz/img/og.jpg`), car WhatsApp et Facebook l'exigent.

## Parcours de l'accueil : façade, étages en coupe, rue

Un clic sur un étage de la photo d'accueil ouvre l'étage **vu en coupe** (sans plafond, meublé), avec
les pièces repérées. Le survol d'une pièce montre son image, le clic l'agrandit, avec la galerie des
autres pièces et « Visiter cette pièce en 3D ». La colonne de droite change d'étage ; l'onglet « Rue »
zoome sur les commerces et liste les adresses voisines (OpenStreetMap). Code : `src/parcours.js`.

- Les vues en coupe et les images des pièces sont rendues depuis les appartements 3D
  (`public/img/parcours/`), donc fidèles aux plans. Pour les refaire après une modification :
  ```
  npm run dev
  node tools/render-tour.mjs http://127.0.0.1:5199/tools/render-tour.html bake/tour F6 '[{"name":"coupe-jour","dist":41,"el":62,"bg":"#1d1915"},{"name":"coupe-soir","dist":41,"el":62,"amb":"soir","bg":"#1d1915"}]'
  ```
  (idem avec `F4`), convertir les PNG en WebP et recopier les positions de `f6.json` / `f4.json`
  dans `PINS` de `src/parcours.js`.
- **Survols filmés** : en ambiance « Jour », l'entrée dans un étage et le retour à la façade sont des
  vidéos (`public/video/f6-entree.mp4`, `f6-sortie.mp4`, `f4-…`), filmées dans la maquette 3D :
  l'immeuble entier, puis les étages du dessus qui s'élèvent et s'effacent, jusqu'à la vue en coupe.
  Chaque vidéo se termine par un fondu sur l'image de la vue en coupe affichée ensuite.
  Pour les refaire : fonctions `flightSetup` / `flightFrame` de `tools/render-tour.html`
  (images 1280 × 800), puis assemblage avec ffmpeg (voir l'historique du projet). Elles sont déclarées
  dans `VIDEOS` en haut de `src/parcours.js` ; vide = zoom en fondu. Des vidéos IA (Higgsfield, Kling 4.0,
  image de départ et d'arrivée imposées) peuvent les remplacer sous le même nom.
- **Images IA (Seedream 5.5 sur Higgsfield)** : la vue en coupe « jour » du F6, le salon du F6 et la
  cuisine du F4 ont été rendues photoréalistes à partir des images 3D (l'IA ne change que matériaux et
  lumière). Originaux dans `../medias-ia/parcours/`. Si une image IA de vue en coupe est refaite,
  la ramener au format 16:10 (2400 × 1500) pour que les repères restent alignés.
- Les images des pièces peuvent aussi être rendues photoréalistes par IA (même nom de fichier).

## Photos d'accueil (IA) et étages cliquables

Les trois photos d'accueil (jour, coucher de soleil, nuit) ont été générées avec Higgsfield
(modèle Seedream 5.5) à partir du rendu de l'architecte `1_Photo - 1.jpg` : l'immeuble est conservé,
le décor (boulevard d'Oran, voisinage) est inventé par l'IA. Originaux : `../medias-ia/`.
Les contours cliquables de chaque étage sont dans `src/photo-hero.js` (`PHOTO_LOTS`, en pixels de
la photo 2720 × 1536). Si une nouvelle photo change le cadrage, il faut les relever à nouveau.

## Lots, statuts et prix

Le configurateur (bouton « Explorer la maquette ») affiche chaque lot en volume coloré :
bleu = disponible, jaune = réservé, rouge = vendu. Les statuts, prix et descriptions se modifient
dans `src/lots.js` (`statut: 'disponible' | 'reserve' | 'vendu'`, `prix: null` = « Prix sur demande »).

## Quartier réel et ville 3D Google

- Le quartier (rues, repères, bâtiments cartographiés) vient d'OpenStreetMap :
  `public/assets/context/quartier.json`, régénéré par `python tools/build_quartier.py`.
  La résidence est placée au n° 11 bd Wahrani Boumediene, juste au sud-sud-est du restaurant Arabesque.
- Pour afficher la **vraie ville en 3D photo** (Google Photorealistic 3D Tiles) : créer une clé sur
  console.cloud.google.com (activer « Map Tiles API » et la facturation), la coller dans
  `src/config.js` → `ville3d.cleGoogle`. Le bâtiment existant sur la parcelle est automatiquement aplani.
- Recalage fin : ouvrir le site avec `?calage` à la fin de l'adresse, ajuster avec les flèches
  (déplacement), Q/D (rotation), R/F (hauteur), puis recopier les valeurs affichées dans `ville3d`.

## Lancer le site sur l'ordinateur

```
npm install
npm run dev        # http://127.0.0.1:5199
```

## Mettre en ligne

```
npm run build      # produit le dossier dist/
```

Le dossier `dist/` est un site statique (environ 70 Mo, dont 63 Mo de ressources 3D chargées
à la demande). Il se dépose tel quel sur n'importe quel hébergement : Vercel, Netlify,
OVH, o2switch, etc. Les chemins sont relatifs : le site fonctionne aussi dans un sous-dossier.

## Ce que fait la 3D

- **Maquette extérieure** : modélisée d'après la coupe A-A, les plans et les rendus
  (14,80 m de façade, altitudes de −3,06 à +30,80). Ambiances jour, coucher de soleil et nuit
  avec éclairage de façade, vue éclatée étage par étage avec les cloisons réelles.
- **Visite du F6** : murs, portes et fenêtres issus du plan du 3e étage. Mobilier et
  revêtements proposés à titre d'illustration.
- **Rendu photoréaliste** : bouton qui recalcule l'image par lancer de rayons
  (lumière physique, ombres douces, débruitage). Il nécessite un navigateur WebGPU
  (Chrome ou Edge récents sur ordinateur) ; sinon, le bouton est désactivé.

Les données des pièces sont dans `src/three/apartment-data.js` ; les plans 2D,
la maquette éclatée et la visite en dépendent tous.

## Éclairage précalculé de la visite (Blender)

En ambiance « Jour », la visite du F6 utilise une carte de lumière calculée dans Blender
(soleil + ciel, rebonds de lumière, ombres du mobilier, débruitage Intel OIDN).
Fichiers : `public/assets/baked/` (`f6-shell.glb`, `f6-lightmap.webp`, `f6.json`).
Sans ces fichiers, la visite repasse automatiquement en éclairage temps réel.

À relancer si l'appartement, le mobilier ou la position du soleil changent :

```
npm run dev                                    # le site doit tourner
npm i -D playwright-core                       # une seule fois
node tools/export-bake.mjs http://127.0.0.1:5199/tools/export-bake.html bake/in
blender -b --factory-startup -P tools/bake_f6.py -- bake/in bake/out 2048 256 public/assets/hdri/day.hdr
python tools/publish_bake.py bake/out 5        # 5 = exposition, à ajuster
```

Avec la puce graphique Intel de ce PC (oneAPI), le calcul 2048 px / 256 échantillons
prend environ 8 minutes. Les pièces sans fenêtre (séjour, salles de bain, circulations)
sont éclairées par leurs plafonniers ; leur puissance se règle avec la variable
d'environnement `LAMP_W_PER_M2` (0,8 par défaut).

Le précalcul ne s'applique qu'à la visite « À hauteur d'œil » en ambiance « Jour ».
La vue d'ensemble, l'ambiance « Soirée » et le rendu photoréaliste restent en éclairage
temps réel ou en lancer de rayons.

## Ressources tierces

- Textures, ciels HDRI et mobilier : Poly Haven, licence CC0 (`scripts/fetch_assets.py`
  les retélécharge).
- Débruiteur : oidn-webgpu (licence MIT), poids `rt_hdr_alb_nrm_small.tza`.
- Rendus 4K de l'architecte convertis en WebP par `scripts/optimize_images.py`.


## Décembre 2026 (14/12) : deux F3 aux étages 1 à 5

- Étude (`../etude-v2/index.html`) : murs, portes, fenêtres, mobilier et pièces du L1 repris du DXF du plan du BET
  (contrôlé par superposition). Puis `node tools/export-maquette-v2.js` (copie en `.cjs` : le paquet est en module ES),
  filtrage `a:*`, `com:*`, `in*` → `src/three/maquette-v2.json`, puis `rooms_flood.py` (`python -P`, numpy est dans le site
  utilisateur de Python).
- Blender : `tools/blender-v3/build_floor_L.py` (mobilier du L1 refait d'après le plan) → `blender-assets/scenes/etage_courant_F3.blend`
  (+ `_wc` par patch_wc.py). L'ancienne scène `etage_courant.blend` (F4 traversant) est gardée telle quelle.
  `tools/blender-v3/rendu_F3.sh` calcule les panoramas HD des pièces nouvelles (séjour, repas, cuisine, chambre 2, dégagement),
  les ambiances, les photos des fiches, les rendus de l'étude et le mobilier web. Chambre 1, salle de bain, WC et rangement :
  panoramas d'avant repris (pièces identiques, même point de vue).
- Point ouvert : le tableau du plan compte 13,11 m² de « dégagement / entrée L1 » qu'aucune pièce dessinée ne porte.
  Le site affiche 102 m² (tableau du BET), la planche PNG la somme des pièces dessinées (89,10 m²).

## Décembre 2026 (14/12) : sous-sol et rez-de-chaussée

- Source : DWG du permis modificatif, planches « PLAN DU SOUS-SOL (MODIFIE) AVEC DESENFUMAGE » et « PLAN DU RDC (MODIFIE) »,
  relevées sur le DXF. Leur y = 0 est la file de poteaux 5, soit y = 1,30 dans le repère des étages (vérifié sur l'ascenseur et les poteaux).
- Étude : données `LOW` et fonction `buildLow()` (boutons « Sous-sol » et « RDC »). La façade du RDC (`base()`) suit le permis :
  vitrines 0,50–3,30 et 5,70–8,50, porte du hall 9,80–11,00, porte de la rampe 11,50–14,30.
- Site : boîtes `inss` / `inrdc` (intérieur du niveau, montré à la sélection), étiquettes `lowrooms`, ligne « Sous-sol » sur la plaque.
  Pour le sous-sol, le sol du quartier est masqué pendant la vue (exterior.js, `underHidden`).
- Niveaux du RDC d'après le permis : commerces +0,54, hall +0,54 puis palier +2,16 au-dessus de la rampe, arrière droit et WC +1,08.
  Le hall et l'escalier des logements sont donc en double hauteur (dalle de la mezzanine ouverte dans la scène Blender).
- Blender : `tools/blender-v3/build_lower.py` → `blender-assets/scenes/niveaux_bas.blend`, rendus par `render_v3.py`
  (CAM_parking, CAM_rampe, CAM_rue à ev 1,3 ; CAM_hall, CAM_commerce, CAM_commerce_arr à ev 2,0), copiés dans
  `public/img/rendus/bas-*.webp`, `../etude-v2/rendus/` et `../Sous-sol et RDC/` (avec logo).
- Les photos d'accueil et le vol de drone montrent encore l'ancienne façade du RDC.
- Mezzanine (ajoutée le 14/12, plan « PLAN DE MEZZANINE (MODIFIE) ») : `LOW.mez`, bouton « Mezzanine », boîtes `inmez`,
  plan 2D `MEZ`. Sa façade arrière est à 17,60 de la file 5, soit DB = 18,90 (et non 17,13) ; porte double sur la cour à +3,60.
  La dalle de la mezzanine (com:0) est percée par `rectMinus()` aux trémies du permis (volée et palier du hall, escaliers, ascenseurs).
  Plans 2D du site : onglets Mezzanine, Rez-de-chaussée, Sous-sol (`V2.SS/RDC/MEZ` dans plans.js), surfaces du plan des surfaces du permis.
