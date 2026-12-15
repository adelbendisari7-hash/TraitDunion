// Visite intérieure des logements du programme 2026 (façade A) : F3 traversant et F3 sur rue des étages 1 à 5,
// F4 d'origine des 6e et 7e. Maquette « maison de poupée » et visite à hauteur d'œil, mobilier Japandi.
// Géométrie : boîtes de l'étude (maquette-v2.json) et pièces calculées (rooms-v2.json, tools/rooms_flood.py).
import * as THREE from 'three';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createRenderer, createComposer, loadHDR, setAnisotropy, pbr, addBox, mergeByMaterial, placeModel, tween, whenVisible } from './common.js';
import { createMaterials, buildContext } from './building.js';
import { facadeMaterials } from './building-v2.js';
import { streetLife } from './details.js';
import { LEVELS } from './apartment-data.js';
import MODEL from './maquette-v2.json';
import ROOMS from './rooms-v2.json';
import { WalkWorld, Joystick } from './walk.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import OBST from './obstacles-v3.json';

const H = 3.22;       // hauteur sous plafond (3,42 m d'étage moins la dalle)
const EYE = 1.6;      // hauteur des yeux

const AMB = {
  jour: { hdr: 'day', env: 0.22, hemi: 0.75, bg: 1.0, sun: 0xfff0dc, sunI: 3.6, sunPos: [9, 9, 16], exposure: 1.2, lights: 0, rect: 1, ptEnv: 2.2, ptSun: 2.0, ptSunColor: 0xfffdf8, ptExp: 6.0 },
  soir: { hdr: 'dusk', env: 0.12, hemi: 0.25, bg: 0.8, sun: 0xff9a52, sunI: 2.6, sunPos: [16, 3.2, 12], exposure: 1.1, lights: 1, rect: 0.35, ptEnv: 1.3, ptSun: 1.6, ptExp: 4.6 },
};

const DECORS = {
  japandi: { paint: 0xf3eee6, floor: 'parquet', rug: 0xd8cdbb, curtain: 0xf5f0e7, accent: null, duvets: [0x9da394, 0xd2c3ab] },
};

// matériaux exclus du précalcul (laissent passer la lumière)
export const BAKE_EXCLUDE = new Set(['glass', 'railGlass', 'showerGlass', 'curtain']);

/** Nomme chaque matériau d'après sa clé (indispensable pour l'aller-retour avec Blender). */
function nameMaterials(M, prefix = '') {
  for (const [k, v] of Object.entries(M)) {
    if (v?.isMaterial) v.name = prefix + k;
    else if (Array.isArray(v)) v.forEach((m, i) => { if (m?.isMaterial) m.name = `${prefix}${k}_${i}`; });
    else if (v && typeof v === 'object' && k === 'D') nameMaterials(v, 'D_');
  }
}

function interiorMaterials() {
  const M = createMaterials();
  const R = Object.assign(M, {
    paint: pbr('beige_wall_001', { maps: ['nor'], color: 0xf6efe4, tile: 1.4, normalScale: 0.18, roughness: 0.92 }),
    accent: pbr('beige_wall_001', { maps: ['nor'], color: 0xd8cab4, tile: 1.4, normalScale: 0.2, roughness: 0.92 }),
    ceiling: new THREE.MeshStandardMaterial({ color: 0xfaf9f6, roughness: 0.95 }),
    parquet: pbr('wood_floor', { tile: 2.6, color: 0xf2e6d8 }),
    marble: pbr('marble_01', { tile: 1.3, color: 0xf6f1ea, roughness: 0.55, envMapIntensity: 1.2 }),
    bathFloor: pbr('granite_tile', { tile: 1.1, color: 0xd9d6d0 }),
    bathWall: pbr('long_white_tiles', { tile: 0.9, roughness: 0.5 }),
    counter: pbr('granite_tile', { tile: 1.4, color: 0x8d8a86, roughness: 0.45 }),
    lacquer: new THREE.MeshStandardMaterial({ color: 0xebe6de, roughness: 0.35 }),
    oak: pbr('wood_floor', { tile: 1.6, color: 0xe8cfb0, roughness: 0.75 }),
    fabric: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.35, color: 0xe9e5dd }),
    duvetSage: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.35, color: 0x9aa597 }),
    duvetSand: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.35, color: 0xcdb8a0 }),
    headboard: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.3, color: 0x7d6a5c }),
    rug: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.25, color: 0xc7b9a3 }),
    porcelain: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.08 }),
    chrome: new THREE.MeshStandardMaterial({ color: 0xe0e0e0, metalness: 1, roughness: 0.12 }),
    mirror: new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 0.02 }),
    screen: new THREE.MeshStandardMaterial({ color: 0x050607, metalness: 0.4, roughness: 0.08 }),
    curtain: new THREE.MeshStandardMaterial({ color: 0xfbf6ee, roughness: 1, transparent: true, opacity: 0.6, side: THREE.DoubleSide }),
    doorLeaf: new THREE.MeshStandardMaterial({ color: 0xf2efe9, roughness: 0.42 }),
    entryDoor: pbr('dark_wooden_planks', { tile: 1.0, color: 0x9a6a50, roughness: 0.6 }),
    steelApp: new THREE.MeshStandardMaterial({ color: 0xcfd2d4, metalness: 0.85, roughness: 0.28 }),
    hob: new THREE.MeshStandardMaterial({ color: 0x080808, metalness: 0.2, roughness: 0.06 }),
    showerGlass: new THREE.MeshStandardMaterial({ color: 0xeef6f6, metalness: 0.1, roughness: 0.02, transparent: true, opacity: 0.22, depthWrite: false }),
    sofaModern: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.4, color: 0xbdb9b2 }),
    cushion: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.3, color: 0x8f9a8c }),
    sedari: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.3, color: 0x8c2a2e }),
    sedariCushion: pbr('fabric_pattern_07', { maps: ['nor', 'rough'], tile: 0.25, color: 0xb8892f }),
    brass: new THREE.MeshStandardMaterial({ color: 0xc9a24a, metalness: 1, roughness: 0.32 }),
    accentWall: pbr('beige_wall_001', { maps: ['nor'], color: 0x2e6b70, tile: 1.4, normalScale: 0.2, roughness: 0.9 }),
    paper: new THREE.MeshStandardMaterial({ color: 0xf3ead9, emissive: 0xffe2b8, emissiveIntensity: 0.15, roughness: 0.9, side: THREE.DoubleSide }),
    ceramic: new THREE.MeshStandardMaterial({ color: 0xe6dfd3, roughness: 0.4 }),
  });
  nameMaterials(R);
  return R;
}


/* ------------------------------------------------------------------ */
/* Construction de l'étage (programme 2026)                            */
/* ------------------------------------------------------------------ */
// Murs, poteaux, cloisons, linteaux et portes : boîtes de l'étude (in / in4) ; façade de chaque
// niveau (a:1 … a:7, a:0 pour le socle) ; sols par pièce (rooms-v2.json) ; escaliers générés
// marche par marche d'après les plans (étage courant et F4 d'origine n'ont pas tout à fait la même cage).
const HALF = 7.4;
const APT = {
  L1: { floor: 'L', lg: 1, level: 'e3', title: 'F3 traversant (logement 1)' },
  L2: { floor: 'L', lg: 2, level: 'e3', title: 'F3 sur rue (logement 2)' },
  F4: { floor: 'F4', lg: 1, level: 'e6', title: 'F4 des 6e et 7e étages' },
  IMM: { floor: null, lg: 0, level: 'rdc', title: 'immeuble entier' },
};
const SRC = { L: { in: 'in', fac: 'a:3', depth: 13.84 }, F4: { in: 'in4', fac: 'a:6', depth: 13.65 } };
const STAIR = {
  L: { x0: 11.5, x1: 13.25, xe: 14.4, f1: [6.96, 8.11], f2: [8.79, 9.94], n: 6 },
  F4: { x0: 11.68, x1: 13.1, xe: 14.5, f1: [6.85, 8.05], f2: [8.85, 10.05], n: 5 },
};
const HOLE = [11.5, 6.85, 14.6, 10.14];          // trémie de l'escalier dans les dalles
const CAGE_WALLS = [[11.5, 6.76, 14.6, 6.86], [11.5, 10.14, 14.6, 10.24], [14.6, 6.86, 14.7, 10.14]];
export const STOREYS = [
  { id: 'rdc', label: 'Rez-de-chaussée', kind: 'rdc', li: 0, Y: 0, H: 3.6 },
  { id: 'mez', label: 'Mezzanine', kind: 'mez', li: 0, Y: 3.6, H: 2.52 },
  { id: 'e1', label: '1er étage', kind: 'L', li: 1, Y: 6.12, H: 3.6 },
  { id: 'e2', label: '2e étage', kind: 'L', li: 2, Y: 9.72, H: 3.6 },
  { id: 'e3', label: '3e étage', kind: 'L', li: 3, Y: 13.32, H: 3.42 },
  { id: 'e4', label: '4e étage', kind: 'L', li: 4, Y: 16.74, H: 3.42 },
  { id: 'e5', label: '5e étage', kind: 'L', li: 5, Y: 20.16, H: 3.42 },
  { id: 'e6', label: '6e étage', kind: 'F4', li: 6, Y: 23.58, H: 3.42 },
  { id: 'e7', label: '7e étage', kind: 'F4', li: 7, Y: 27.0, H: 3.8, top: true },
];
const pb = (b) => [b[1], b[2], b[3], b[4]];      // emprise en plan d'une boîte exportée
const wbox = (grp, mat, [x0, y0, x1, y1], h0, h1, opt) => addBox(grp, mat, x0 - HALF, h0, -y1, x1 - HALF, h1, -y0, opt);

/** Marches d'un niveau (plan, hauteurs relatives) d'après la cage du plan. */
function stairSteps(kind, Hs) {
  const S = STAIR[kind === 'F4' ? 'F4' : 'L'], n = S.n, rz = Hs / (2 * n + 2), tw = (S.x1 - S.x0) / n;
  const out = [];
  for (let i = 0; i < n; i++) out.push({ r: [S.x0 + i * tw, S.f1[0], S.x0 + (i + 1) * tw, S.f1[1]], top: (i + 1) * rz });
  out.push({ r: [S.x1, S.f1[0], S.xe, S.f2[1]], top: (n + 1) * rz });
  for (let i = 0; i < n; i++) out.push({ r: [S.x1 - (i + 1) * tw, S.f2[0], S.x1 - i * tw, S.f2[1]], top: (n + 2 + i) * rz });
  return out;
}

/**
 * Un niveau, en coordonnées relatives à son plancher (groupe placé à st.Y) :
 * coque, sols, escalier, et données de marche (zones, obstacles) en plan.
 */
function buildStorey(M, st, { single = false } = {}) {
  const g = new THREE.Group();
  g.position.y = st.Y;
  const FM = facadeMaterials(M);
  const obstacles = [], areas = [];
  const Hs = st.H, top = Hs - 0.2;
  const res = { group: g, obstacles, areas, rooms: [], windows: [], st };
  const facadeBox = (b, y0, h0, h1) => {
    const c = b[7].split('|')[0];
    const mat = c === '#7f9bab' ? M.glass : c === '#ECE8E1' || c === '#DCD7CE' ? M.paint : (FM[c] || M.paint);
    wbox(g, mat, pb(b), h0 - y0, h1 - y0);
  };
  if (st.kind === 'L' || st.kind === 'F4') {
    const S = SRC[st.kind], R = ROOMS[st.kind];
    addBox(g, M.slab, -HALF, -0.35, -S.depth, HALF, -0.02, 0);
    const floorMat = { chambre: M.parquet, salon: M.marble, sejour: M.marble, circ: M.marble, rangement: M.parquet, cuisine: M.marble, sdb: M.bathFloor, wc: M.bathFloor, exterieur: M.deck };
    for (const r of R.rooms) for (const [x0, z0, x1, z1] of r.rects) addBox(g, floorMat[r.type] || M.marble, x0, -0.02, z0, x1, 0, z1, { cast: false });
    // palier : sol de pierre
    wbox(g, M.marble, [9.6, 6.86, 11.5, 10.24], -0.02, 0, { cast: false });
    for (const b of MODEL.boxes) {
      if (b[0] !== S.in) continue;
      const c = b[7].split('|')[0];
      if (c === '#dcd9d2' || c === '#9a9893') continue; // marches : régénérées ci-dessous
      if (c === '#c9a57a') { wbox(g, M.doorLeaf, pb(b), b[5], b[6]); continue; }
      if (c === '#6b4a32') { wbox(g, M.entryDoor, pb(b), b[5], b[6]); continue; }
      if (c === '#3a3c40' || c === '#a9adb2') { wbox(g, M.steelApp, pb(b), b[5], b[6]); continue; }
      const h1 = b[6] >= 3.15 ? top : b[6];
      wbox(g, M.paint, pb(b), b[5], h1);
      if (b[5] < 0.1 && b[6] > 2) obstacles.push(pb(b));
    }
    const fac = single ? S.fac : `a:${st.li}`;
    const y0 = LEVELS.find((l) => l.id === (single ? APT[st.kind === 'F4' ? 'F4' : 'L1'].level : st.id)).y;
    for (const b of MODEL.boxes) {
      if (b[0] !== fac) continue;
      if (b[6] - y0 < -0.3 || b[5] - y0 > Hs + 0.6) continue;
      facadeBox(b, y0, b[5], b[6]);
      // portes-fenêtres (vitrage jusqu'au sol) : franchissables, vers le balcon
      const doorGlass = b[7].startsWith('#7f9bab') && b[5] - y0 < 0.15;
      if (!doorGlass && b[5] - y0 < 1.9 && b[6] - y0 > 0.3) obstacles.push(pb(b));
    }
    // emprises du mobilier détaillé (export Blender) ; à défaut, meubles du plan
    if (OBST[st.kind]) obstacles.push(...OBST[st.kind]);
    else for (const b of MODEL.boxes) {
      if (b[0] !== S.in + '_meuble') continue;
      if (b[7].startsWith('#ffffff') || b[6] < 0.25) continue;
      obstacles.push(pb(b));
    }
    for (const r of R.rooms.filter((x) => x.type === 'sdb' || x.type === 'wc')) {
      const t = 0.012;
      addBox(g, M.bathWall, r.x0, 0, r.z0, r.x0 + t, 2.2, r.z1, { cast: false });
      addBox(g, M.bathWall, r.x1 - t, 0, r.z0, r.x1, 2.2, r.z1, { cast: false });
      addBox(g, M.bathWall, r.x0, 0, r.z0, r.x1, 2.2, r.z0 + t, { cast: false });
      addBox(g, M.bathWall, r.x0, 0, r.z1 - t, r.x1, 2.2, r.z1, { cast: false });
    }
    areas.push([0, st.kind === 'F4' ? 0.1 : 0, 14.8, S.depth]);
    res.rooms = R.rooms.map((r) => ({ ...r, w: r.x1 - r.x0, d: r.z1 - r.z0 }));
    res.windows = R.windows.map((w) => ({ ...w, from: w.from_ }));
  } else {
    // socle : hall d'entrée, palier de la mezzanine, façade commerciale (a:0) et trottoir
    const walls = st.kind === 'rdc'
      ? [[9.27, 1.3, 9.37, 5.7], [11.27, 1.3, 11.37, 5.7], [9.27, 5.6, 9.6, 5.7], [11.37, 5.6, 14.8, 5.7], [9.5, 5.7, 9.6, 10.24], [9.5, 10.14, 11.5, 10.24], ...CAGE_WALLS]
      : [[9.5, 6.76, 9.6, 10.24], [9.5, 6.76, 11.5, 6.86], [9.5, 10.14, 11.5, 10.24], ...CAGE_WALLS];
    for (const w of walls) { wbox(g, M.paint, w, 0, top); obstacles.push(w); }
    if (st.kind === 'rdc') {
      wbox(g, M.marble, [9.37, 1.3, 11.27, 5.7], -0.02, 0.005, { cast: false });
      wbox(g, M.marble, [9.6, 5.7, 11.5, 10.14], -0.02, 0.005, { cast: false });
      wbox(g, M.ceiling, [9.27, 1.3, 11.5, 10.24], top, top + 0.02);
      for (const b of MODEL.boxes) {
        if (b[0] !== 'a:0') continue;
        const [x0, y0, x1, y1] = pb(b);
        if (x1 > 9.4 && x0 < 11.25 && y1 < 1.8 && b[5] < 3.3) continue; // porte du hall : ouverte
        facadeBox(b, 0, b[5], b[6]);
        if (b[5] < 1.9 && b[6] > 0.3 && y0 < 2) obstacles.push([x0, y0, x1, y1]);
      }
      areas.push([-3, -3.4, 17.8, 1.3], [9.37, 1.3, 11.27, 5.7], [9.6, 5.6, 11.5, 10.14], HOLE);
    } else {
      wbox(g, M.marble, [9.6, 6.86, 11.5, 10.14], -0.02, 0.005, { cast: false });
      areas.push([9.6, 6.86, 11.5, 10.14], HOLE);
    }
  }
  // escalier : marches en dalle mince, limon, garde-corps sur la trémie
  const steps = stairSteps(st.kind, Hs);
  for (const s of steps) wbox(g, M.marble, s.r, s.top - 0.17, s.top);
  const S = STAIR[st.kind === 'F4' ? 'F4' : 'L'];
  wbox(g, M.steelApp, [S.x0, S.f1[1] - 0.02, S.x1, S.f1[1]], 0.05, Hs * 0.5 + 0.95);
  wbox(g, M.steelApp, [S.x0, S.f2[0], S.x1, S.f2[0] + 0.02], Hs * 0.5, Hs + 0.95 - 0.1);
  res.cage = [S.x0, S.f1[0] - 0.12, 14.6, S.f2[1] + 0.12];
  res.steps = (single || st.top) ? [] : steps;
  return res;
}

/** Dalles entre les niveaux (mode immeuble), percées de la trémie d'escalier. */
function buildSlabs(M) {
  const g = new THREE.Group();
  const minusHole = ([x0, y0, x1, y1]) => [[x0, y0, x1, HOLE[1]], [x0, HOLE[3], x1, y1], [x0, HOLE[1], HOLE[0], HOLE[3]], [HOLE[2], HOLE[1], x1, HOLE[3]]].filter(([a, b, c, d]) => c - a > 0.01 && d - b > 0.01);
  for (const b of MODEL.boxes) {
    if (!b[0].startsWith('com:')) continue;
    const li = +b[0].slice(4), r = pb(b);
    const parts = li === 8 || b[6] <= 0.01 ? [r] : minusHole(r);
    for (const p of parts) {
      wbox(g, M.slab, p, b[5], b[6]);
      wbox(g, M.ceiling, p, b[5] - 0.01, b[5]); // sous-face peinte
    }
  }
  return g;
}

function buildApartment(M, aptId) {
  const A = APT[aptId];
  const ceiling = new THREE.Group();
  const furniture = new THREE.Group();
  furniture.userData.keep = true;
  const g = new THREE.Group();
  let storeys, parts;
  if (aptId === 'IMM') {
    storeys = STOREYS;
    parts = storeys.map((st) => buildStorey(M, st));
    ceiling.add(buildSlabs(M));
  } else {
    const L = LEVELS.find((l) => l.id === A.level);
    storeys = [{ id: A.level, label: L.label, kind: A.floor, li: A.floor === 'F4' ? 6 : 3, Y: 0, H: 3.42 }];
    parts = [buildStorey(M, storeys[0], { single: true })];
    addBox(ceiling, M.ceiling, -HALF, H, -SRC[A.floor].depth, HALF, H + 0.25, 0, { cast: true, receive: true });
  }
  for (const p of parts) { mergeByMaterial(p.group); g.add(p.group); }
  mergeByMaterial(ceiling);
  const main = parts.find((p) => p.st.kind === (A.floor || 'L')) || parts[0];
  const plan = {
    id: aptId, title: A.title, depth: aptId === 'IMM' ? 17.13 : SRC[A.floor].depth, lg: A.lg,
    rooms: aptId === 'IMM' ? [] : main.rooms.filter((r) => r.lg === A.lg),
    allRooms: main.rooms,
    windows: main.windows,
    doors: [],
    parts,
  };
  const walk = new WalkWorld(parts.map((p) => ({ id: p.st.id, label: p.st.label, Y: p.st.Y, areas: p.areas, obstacles: p.obstacles, cage: p.cage, steps: p.steps, kind: p.st.kind })));
  return { group: g, ceiling, furniture, plan, walk };
}

/** Fusionne les maillages d'une scène glTF par matière (quelques dizaines d'appels de dessin par étage). */
function mergeByMat(scene) {
  scene.updateMatrixWorld(true);
  const buckets = new Map();
  scene.traverse((o) => {
    if (!o.isMesh || Array.isArray(o.material)) return;
    const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
    const keep = ['position', 'normal', 'uv'];
    for (const k of Object.keys(g.attributes)) if (!keep.includes(k)) g.deleteAttribute(k);
    if (!g.attributes.normal) g.computeVertexNormals();
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    const key = o.material.uuid;
    if (!buckets.has(key)) buckets.set(key, { mat: o.material, geos: [] });
    if (!g.index) { const n = g.attributes.position.count; const idx = new (n > 65535 ? Uint32Array : Uint16Array)(n); for (let i = 0; i < n; i++) idx[i] = i; g.setIndex(new THREE.BufferAttribute(idx, 1)); }
    buckets.get(key).geos.push(g);
  });
  const out = new THREE.Group();
  for (const { mat, geos } of buckets.values()) {
    const merged = mergeGeometries(geos, false);
    if (!merged) continue;
    const m = new THREE.Mesh(merged, mat);
    m.castShadow = !mat.transparent; m.receiveShadow = true;
    out.add(m);
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* Mobilier Japandi : bois clair, lin, formes basses                    */
/* ------------------------------------------------------------------ */
// Les meubles du plan de l'étude (lits, armoires, plans de travail, tables, canapés, sanitaires)
// sont remplacés par des pièces Japandi aux mêmes emprises.
const KIND = { '#e9e4da': 'lit', '#ffffff': 'oreiller', '#b89a74': 'chevet', '#d8cfc2': 'armoire', '#ecebe7': 'plan', '#b08a5e': 'table', '#8a8f96': 'canape', '#a3a7ad': 'pouf', '#fbfbfa': 'sanitaire' };

async function furnish(F, M, plan) {
  const jobs = [];
  const putModel = (parent, ...a) => jobs.push(placeModel(parent, ...a).catch((e) => console.warn('modèle', a[0], e)));
  const S = SRC[APT[plan.id].floor];
  const G = new THREE.Group(); G.userData.keep = true; F.add(G);
  const roomAt = (x, z) => plan.allRooms.find((r) => r.rects.some(([a, b, c, d]) => x >= a - 0.05 && x <= c + 0.05 && z >= b - 0.05 && z <= d + 0.05));
  const items = MODEL.boxes.filter((b) => b[0] === S.in + '_meuble').map((b) => ({
    kind: KIND[b[7].split('|')[0]] || 'autre', x0: b[1] - HALF, x1: b[3] - HALF, z0: -b[4], z1: -b[2], h: b[6],
  }));
  for (const it of items) { it.cx = (it.x0 + it.x1) / 2; it.cz = (it.z0 + it.z1) / 2; it.room = roomAt(it.cx, it.cz); }
  const pillows = items.filter((i) => i.kind === 'oreiller');

  for (const it of items) {
    const { x0, x1, z0, z1, cx, cz } = it, room = it.room;
    switch (it.kind) {
      case 'lit': {
        // tête de lit du côté des oreillers
        const p = pillows.find((o) => o.cx > x0 && o.cx < x1 && o.cz > z0 && o.cz < z1);
        const alongX = x1 - x0 > z1 - z0;
        let side = alongX ? (p && p.cx < cx ? 'x0' : 'x1') : (p && p.cz < cz ? 'z0' : 'z1');
        addBox(G, M.oak, x0 - 0.03, 0.08, z0 - 0.03, x1 + 0.03, 0.3, z1 + 0.03);
        addBox(G, M.fabric, x0, 0.3, z0, x1, 0.52, z1);
        const foot = { x0: [x0 + (x1 - x0) * 0.3, x1 + 0.03], x1: [x0 - 0.03, x1 - (x1 - x0) * 0.3], z0: [z0 + (z1 - z0) * 0.3, z1 + 0.03], z1: [z0 - 0.03, z1 - (z1 - z0) * 0.3] }[side];
        if (alongX) addBox(G, M.duvetSand, foot[0], 0.5, z0 - 0.03, foot[1], 0.58, z1 + 0.03);
        else addBox(G, M.duvetSand, x0 - 0.03, 0.5, foot[0], x1 + 0.03, 0.58, foot[1]);
        const hb = { x0: [x0 - 0.1, x0 - 0.04, z0 - 0.1, z1 + 0.1], x1: [x1 + 0.04, x1 + 0.1, z0 - 0.1, z1 + 0.1], z0: [x0 - 0.1, x1 + 0.1, z0 - 0.1, z0 - 0.04], z1: [x0 - 0.1, x1 + 0.1, z1 + 0.04, z1 + 0.1] }[side];
        addBox(G, M.oak, hb[0], 0.08, hb[2], hb[1], 1.05, hb[3]);
        break;
      }
      case 'oreiller': addBox(G, M.fabric, x0, 0.52, z0, x1, Math.max(0.68, it.h), z1); break;
      case 'chevet': {
        addBox(G, M.oak, x0, 0.12, z0, x1, 0.46, z1);
        addBox(G, M.core, x0 + 0.03, 0, z0 + 0.03, x1 - 0.03, 0.12, z1 - 0.03);
        const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.14, 0.2, 24), M.paper);
        shade.position.set(cx, 0.78, cz); G.add(shade);
        const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.22, 16), M.ceramic);
        foot.position.set(cx, 0.57, cz); G.add(foot);
        break;
      }
      case 'armoire': {
        addBox(G, M.oak, x0, 0, z0, x1, Math.min(2.3, H - 0.1), z1);
        const alongX = x1 - x0 > z1 - z0, n = Math.max(2, Math.round((alongX ? x1 - x0 : z1 - z0) / 0.55));
        for (let i = 1; i < n; i++) {
          const t = i / n;
          if (alongX) { const x = x0 + (x1 - x0) * t; addBox(G, M.core, x - 0.004, 0.03, z0 - 0.003, x + 0.004, 2.27, z1 + 0.003); }
          else { const z = z0 + (z1 - z0) * t; addBox(G, M.core, x0 - 0.003, 0.03, z - 0.004, x1 + 0.003, 2.27, z + 0.004); }
        }
        break;
      }
      case 'plan': {
        if (room?.type === 'sdb' || room?.type === 'wc') { // meuble vasque
          addBox(G, M.oak, x0, 0.35, z0, x1, 0.82, z1);
          addBox(G, M.porcelain, x0 + 0.04, 0.82, z0 + 0.04, x1 - 0.04, 0.9, z1 - 0.04);
          break;
        }
        addBox(G, M.lacquer, x0, 0.1, z0, x1, 0.86, z1);
        addBox(G, M.core, x0 + 0.04, 0, z0 + 0.04, x1 - 0.04, 0.1, z1 - 0.04);
        addBox(G, M.oak, x0 - 0.01, 0.86, z0 - 0.01, x1 + 0.01, 0.9, z1 + 0.01);
        // meubles hauts en chêne au-dessus des plans de travail de cuisine
        if (room?.type === 'cuisine') addBox(G, M.oak, x0, 1.5, z0, x1, 2.2, z0 + Math.min(0.36, z1 - z0) + (z1 - z0 > 0.7 ? 0 : 0));
        break;
      }
      case 'table': {
        const h = Math.max(0.74, Math.min(it.h, 0.78));
        addBox(G, M.oak, x0, h - 0.04, z0, x1, h, z1);
        for (const [a, b] of [[x0 + 0.06, z0 + 0.06], [x1 - 0.1, z0 + 0.06], [x0 + 0.06, z1 - 0.1], [x1 - 0.1, z1 - 0.1]]) addBox(G, M.oak, a, 0, b, a + 0.04, h - 0.04, b + 0.04);
        // chaises Japandi autour de la table (assise lin, cadre chêne)
        const alongX = x1 - x0 >= z1 - z0, len = alongX ? x1 - x0 : z1 - z0, n = Math.max(1, Math.floor(len / 0.6));
        for (let i = 0; i < n; i++) {
          const t = (i + 0.5) / n;
          for (const s of [-1, 1]) {
            const px = alongX ? x0 + len * t : (s < 0 ? x0 - 0.32 : x1 + 0.32);
            const pz = alongX ? (s < 0 ? z0 - 0.32 : z1 + 0.32) : z0 + len * t;
            chair(G, M, px, pz, alongX ? (s < 0 ? 'z+' : 'z-') : (s < 0 ? 'x+' : 'x-'));
          }
        }
        const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.3, 0.26, 32, 1, true), M.paper);
        lamp.position.set(cx, H - 0.75, cz); G.add(lamp);
        break;
      }
      case 'canape': {
        // dossier contre le mur le plus proche
        const alongX = x1 - x0 >= z1 - z0, r = room || { x0: -HALF, x1: HALF, z0: -S.depth, z1: 0 };
        addBox(G, M.sofaModern, x0, 0.1, z0, x1, 0.42, z1);
        addBox(G, M.oak, x0 + 0.04, 0, z0 + 0.04, x1 - 0.04, 0.1, z1 - 0.04);
        if (alongX) {
          const back = Math.abs(z0 - r.z0) < Math.abs(z1 - r.z1) ? [z0, z0 + 0.2] : [z1 - 0.2, z1];
          addBox(G, M.sofaModern, x0, 0.42, back[0], x1, 0.78, back[1]);
          const n = Math.max(2, Math.round((x1 - x0) / 0.75));
          for (let k = 0; k < n; k++) addBox(G, M.cushion, x0 + 0.06 + k * (x1 - x0 - 0.12) / n, 0.42, z0 + 0.05, x0 + (k + 1) * (x1 - x0 - 0.12) / n, 0.5, z1 - 0.05);
          const rz = back[0] === z0 ? [z1 + 0.2, z1 + 2.2] : [z0 - 2.2, z0 - 0.2];
          addBox(G, M.rug, x0 - 0.2, 0, rz[0], x1 + 0.2, 0.012, rz[1], { cast: false });
          coffee(G, M, cx, (rz[0] + rz[1]) / 2);
        } else {
          const back = Math.abs(x0 - r.x0) < Math.abs(x1 - r.x1) ? [x0, x0 + 0.2] : [x1 - 0.2, x1];
          addBox(G, M.sofaModern, back[0], 0.42, z0, back[1], 0.78, z1);
          const n = Math.max(2, Math.round((z1 - z0) / 0.75));
          for (let k = 0; k < n; k++) addBox(G, M.cushion, x0 + 0.05, 0.42, z0 + 0.06 + k * (z1 - z0 - 0.12) / n, x1 - 0.05, 0.5, z0 + (k + 1) * (z1 - z0 - 0.12) / n);
          const rx = back[0] === x0 ? [x1 + 0.2, x1 + 2.2] : [x0 - 2.2, x0 - 0.2];
          addBox(G, M.rug, rx[0], 0, z0 - 0.2, rx[1], 0.012, z1 + 0.2, { cast: false });
          coffee(G, M, (rx[0] + rx[1]) / 2, cz);
        }
        break;
      }
      case 'pouf': {
        const p = new THREE.Mesh(new THREE.CylinderGeometry((x1 - x0) / 2, (x1 - x0) / 2, 0.42, 32), M.rug);
        p.position.set(cx, 0.21, cz); p.castShadow = true; G.add(p);
        break;
      }
      case 'sanitaire': {
        const h = Math.min(it.h || 0.55, 0.9);
        addBox(G, M.porcelain, x0, 0, z0, x1, h, z1);
        break;
      }
      default: break;
    }
  }
  // plantes, voilages et suspensions dans les pièces de vie et les chambres
  for (const r of plan.allRooms) {
    if (r.type === 'salon') {
      putModel(G, 'potted_plant_04', r.x0 + 0.45, 0, r.z1 - 0.45, 0, 1.3);
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.22, 32, 16), M.paper);
      lamp.position.set(r.cx, H - 0.6, r.cz); G.add(lamp);
    }
  }
  for (const w of plan.windows) {
    if (w.top - w.sill < 1.2) continue;
    const r = roomAt((w.from + w.to) / 2, w.at + w.inward * 0.6);
    if (!r || !['chambre', 'salon', 'sejour'].includes(r.type)) continue;
    const z = w.at + w.inward * 0.42;
    for (const [s, e] of [[w.from - 0.3, w.from + 0.22], [w.to - 0.22, w.to + 0.3]]) addBox(G, M.curtain, s, 0.02, Math.min(z, z + w.inward * 0.03), e, Math.min(w.top + 0.15, H - 0.05), Math.max(z, z + w.inward * 0.03), { cast: false });
  }
  mergeByMaterial(G);
  await Promise.all(jobs);
  return {};
}

function chair(G, M, x, z, facing) {
  const s = 0.22;
  addBox(G, M.oak, x - s, 0.42, z - s, x + s, 0.46, z + s);
  addBox(G, M.fabric, x - s + 0.02, 0.46, z - s + 0.02, x + s - 0.02, 0.5, z + s - 0.02);
  for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) addBox(G, M.oak, x + a * (s - 0.03) - 0.018, 0, z + b * (s - 0.03) - 0.018, x + a * (s - 0.03) + 0.018, 0.42, z + b * (s - 0.03) + 0.018);
  const back = { 'z+': [x - s, z - s - 0.03, x + s, z - s], 'z-': [x - s, z + s, x + s, z + s + 0.03], 'x+': [x - s - 0.03, z - s, x - s, z + s], 'x-': [x + s, z - s, x + s + 0.03, z + s] }[facing];
  addBox(G, M.oak, back[0], 0.62, back[1], back[2], 0.82, back[3]);
}

function coffee(G, M, x, z) {
  const t = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.04, 40), M.oak);
  t.position.set(x, 0.38, z); t.castShadow = t.receiveShadow = true; G.add(t);
  const f = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.32, 0.36, 32), M.oak);
  f.position.set(x, 0.18, z); f.castShadow = true; G.add(f);
}

/* ------------------------------------------------------------------ */
/* Contrôles de visite (regard à la souris / au doigt)                  */
/* ------------------------------------------------------------------ */
class LookControls {
  constructor(camera, dom) {
    this.camera = camera; this.dom = dom; this.enabled = false;
    this.yaw = 0; this.pitch = 0; this.drag = null;
    this.onChange = () => {};
    dom.addEventListener('pointerdown', (e) => { if (!this.enabled) return; this.drag = { x: e.clientX, y: e.clientY, yaw: this.yaw, pitch: this.pitch }; dom.setPointerCapture(e.pointerId); });
    dom.addEventListener('pointermove', (e) => {
      if (!this.enabled || !this.drag) return;
      const k = e.pointerType === 'touch' ? 0.006 : 0.0042;
      this.yaw = this.drag.yaw + (e.clientX - this.drag.x) * k;
      this.pitch = THREE.MathUtils.clamp(this.drag.pitch + (e.clientY - this.drag.y) * k, -1.2, 1.2);
      this.apply();
    });
    const end = () => { this.drag = null; };
    dom.addEventListener('pointerup', end);
    dom.addEventListener('pointercancel', end);
  }
  setFromCamera() {
    const e = new THREE.Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
    this.yaw = e.y; this.pitch = e.x;
  }
  apply() { this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ'); this.onChange(); }
}

/* ------------------------------------------------------------------ */
/* Visionneuse                                                          */
/* ------------------------------------------------------------------ */
export class InteriorViewer {
  constructor(container, { onProgress, labelsEl, apt = 'L1' } = {}) {
    this.aptId = apt;
    this.decor = 'japandi';
    this.container = container;
    this.onProgress = onProgress;
    this.labelsEl = labelsEl;
    this.mode = 'plan';
    this.ambiance = 'jour';
    this.visible = true;
  }

  async init() {
    RectAreaLightUniformsLib.init();
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'viewer-canvas';
    this.container.prepend(this.canvas);
    const renderer = (this.renderer = createRenderer(this.canvas));
    setAnisotropy(renderer);
    const scene = (this.scene = new THREE.Scene());
    const camera = (this.camera = new THREE.PerspectiveCamera(38, 1, 0.05, 900));

    const M = (this.M = interiorMaterials());
    const apt = buildApartment(M, this.aptId);
    this.imm = this.aptId === 'IMM';
    this.floorY = this.imm ? 0 : LEVELS.find((l) => l.id === APT[this.aptId].level).y;
    this.plan = apt.plan;
    this.world = apt.walk;
    this.parts = apt.plan.parts;
    this.ceiling = apt.ceiling;
    this.shell = apt.group;
    this.furniture = apt.furniture;
    scene.add(apt.group, apt.ceiling, apt.furniture);
    // ville vue des fenêtres (le plancher du 3e est à +13,32)
    const ctx = buildContext(M, { opposite: true });
    ctx.add(streetLife(M.D));
    ctx.position.y = -this.floorY;
    scene.add(ctx);
    this.ctx = ctx;

    // ambiance chaude (simule les rebonds de lumière sur les murs clairs)
    this.hemi = new THREE.HemisphereLight(0xfff3e2, 0xd8c3a2, 0.7);
    scene.add(this.hemi);
    // soleil
    const sun = (this.sun = new THREE.DirectionalLight(0xffffff, 3));
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 0.5, far: 80 });
    sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; sun.shadow.radius = 3;
    sun.target.position.set(0, 0, -this.plan.depth / 2);
    if (this.imm) Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, far: 120 });
    scene.add(sun, sun.target);

    // lumière du ciel entrant par les baies et plafonniers du soir : un jeu de sources,
    // replacé sur le niveau où se trouve le visiteur (mode immeuble)
    this.rects = [];
    for (let k = 0; k < 10; k++) {
      const l = new THREE.RectAreaLight(0xfff6ea, 0, 1, 1);
      l.userData.base = 0; scene.add(l); this.rects.push(l);
    }
    this.lamps = [];
    for (let k = 0; k < 20; k++) {
      const l = new THREE.PointLight(0xffd2a0, 0, 6, 2);
      l.userData.base = 0; scene.add(l); this.lamps.push(l);
    }
    this.lightStorey = -1;
    this.placeLights(this.imm ? 4 : 0);

    const { composer, bloom, ao } = createComposer(renderer, scene, camera, { aoRadius: 0.9, aoIntensity: 3.2 });
    this.composer = composer; this.bloom = bloom; this.ao = ao;

    // contrôles
    this.orbit = new OrbitControls(camera, this.canvas);
    this.orbit.enableDamping = true;
    this.orbit.dampingFactor = 0.08;
    this.orbit.minDistance = 8;
    this.orbit.maxDistance = 40;
    this.orbit.maxPolarAngle = THREE.MathUtils.degToRad(72);
    this.orbit.target.set(0, 0, -8.4);
    this.orbit.addEventListener('change', () => this.photo?.cameraMoved());
    this.look = new LookControls(camera, this.canvas);
    this.look.onChange = () => this.photo?.cameraMoved();
    this.canvas.addEventListener('dblclick', (e) => this.walkTo(e));
    this.canvas.tabIndex = 0;
    this.canvas.setAttribute('role', 'application');
    this.canvas.setAttribute('aria-label', 'Visite 3D. En marchant : Z, Q, S, D ou les flèches pour se déplacer, glisser pour regarder, Maj pour aller plus vite, double-clic pour aller à un endroit.');
    this.keys = new Set();
    this.canvas.addEventListener('keydown', (e) => this.onKey(e, true));
    this.canvas.addEventListener('keyup', (e) => this.onKey(e, false));
    this.canvas.addEventListener('blur', () => this.keys.clear());
    this.canvas.addEventListener('pointerdown', () => { this.canvas.focus({ preventScroll: true }); if (this.auto) this.stopTour(); });
    this.joy = new Joystick(this.container);
    this.joy.onStart = () => { if (this.auto) this.stopTour(); };
    this.hud = document.createElement('div');
    this.hud.className = 'walk-hud';
    this.hud.setAttribute('aria-live', 'polite');
    this.container.append(this.hud);
    this.walker = { px: 0, py: 0, e: 0, ey: 0 };
    this.canvas.addEventListener('wheel', (e) => {
      if (this.mode !== 'visite') return;
      e.preventDefault();
      camera.fov = THREE.MathUtils.clamp(camera.fov + Math.sign(e.deltaY) * 3, 28, 75);
      camera.updateProjectionMatrix();
      this.photo?.cameraMoved();
    }, { passive: false });
    this.floorMeshes = [];
    apt.group.traverse((o) => { if (o.isMesh) this.floorMeshes.push(o); });

    THREE.DefaultLoadingManager.onProgress = (_u, l, t) => this.onProgress?.(l / t);
    await this.setAmbiance('jour', { instant: true });
    // mobilier détaillé modélisé dans Blender (glTF compressé) ; repli sur le mobilier simplifié
    this.decors = {};
    try {
      await this.loadFurniture(apt.furniture);
    } catch (e) {
      console.warn('mobilier détaillé indisponible, mobilier simplifié', e);
      if (this.imm) {
        for (const p of this.parts) {
          if (p.st.kind !== 'L' && p.st.kind !== 'F4') continue;
          const F = new THREE.Group(); F.position.y = p.st.Y; F.userData.keep = true; apt.furniture.add(F);
          await furnish(F, M, { id: p.st.kind === 'F4' ? 'F4' : 'L1', allRooms: p.rooms, windows: p.windows });
        }
      } else this.decors = await furnish(apt.furniture, M, this.plan);
    }
    this.setDecor(this.decor);
    this.setMode('plan', { instant: true });

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.container);
    this.resize();
    whenVisible(this.container, (v) => { this.visible = v; if (v) this.start(); });
    this.start();
  }

  async setAmbiance(name, { instant = false } = {}) {
    const A = AMB[name];
    this.ambiance = name;
    const hdr = await loadHDR(A.hdr);
    const s = this.scene;
    s.background = hdr; s.environment = hdr;
    s.backgroundIntensity = A.bg; s.environmentIntensity = A.env;
    this.sun.color.setHex(A.sun);
    this.sun.position.set(A.sunPos[0], A.sunPos[1], A.sunPos[2] - this.plan.depth / 2);
    this.renderer.toneMappingExposure = A.exposure;
    const from = this.lightsFactor ?? A.lights;
    const apply = (t) => {
      const n = from + (A.lights - from) * t;
      this.lightsFactor = n;
      this.sun.intensity = A.sunI * (this.ptOn ? A.ptSun : 1);
      this.hemi.intensity = A.hemi;
      this.lampFactor = n; this.rectFactor = A.rect;
      for (const l of this.lamps) l.intensity = l.userData.base * n;
      for (const l of this.rects) l.intensity = l.userData.base * A.rect;
      this.bloom.intensity = 0.2 + 0.5 * n;
    };
    if (instant) apply(1); else tween(600, apply);
    this.updateBaked();
    if (this.photo?.active) this.applyPT(true);
    this.photo?.sceneChanged();
  }

  /** Lumière précalculée de jour ; temps réel le soir et en mode photo. */
  updateBaked() {
    if (!this.baked) return;
    const on = this.ambiance === 'jour' && !this.ptOn && this.mode === 'visite';
    this.bakedOn = on;
    for (const m of this.bakedMeshes) m.material = on ? m.userData.baked : m.userData.std;
    this.adaptExposure();
  }

  /** Adaptation de l'exposition à la pièce (comme l'œil ou un photographe). */
  adaptExposure() {
    const base = AMB[this.ambiance].exposure;
    const ROOM = { sal: 1.0, ch1: 1.05, ch2: 1.05, chp: 1.05, ch3: 1.0, sej: 1.0, cui: 1.45, hall: 1.0, deg: 1.1, cor: 1.1, sdb1: 1.05, sdb2: 1.05, wc: 1.05, ter: 0.85 };
    const target = base * (this.bakedOn ? ROOM[this.currentRoom] ?? 1 : 1);
    const from = this.renderer.toneMappingExposure;
    if (Math.abs(target - from) < 1e-3) return;
    tween(900, (t) => { this.renderer.toneMappingExposure = from + (target - from) * t; });
  }

  /** Styles de décoration : couleurs des murs, sol des pièces de vie, salon, textiles. */
  setDecor(name) {
    const D = DECORS[name] || DECORS.classique;
    this.decor = name;
    const M = this.M;
    if (!this.floorSets) {
      const zellige = pbr('floor_tiles_06', { tile: 0.9, color: 0xf2ece2, roughness: 0.6 });
      const keep = (m) => ({ map: m.map, normalMap: m.normalMap, roughnessMap: m.roughnessMap, color: m.color.clone(), roughness: m.roughness });
      this.floorSets = { marble: keep(M.marble), parquet: keep(M.parquet), zellige: keep(zellige) };
    }
    const F = this.floorSets[D.floor];
    Object.assign(M.marble, { map: F.map, normalMap: F.normalMap, roughnessMap: F.roughnessMap, roughness: F.roughness });
    M.marble.color.copy(F.color);
    M.marble.needsUpdate = true;
    M.paint.color.setHex(D.paint);
    M.rug.color.setHex(D.rug);
    M.curtain.color.setHex(D.curtain);
    M.duvetSage.color.setHex(D.duvets[0]);
    M.duvetSand.color.setHex(D.duvets[1]);
    if (D.accent) M.accentWall.color.setHex(D.accent);
    if (this.accent) this.accent.visible = !!D.accent;
    for (const [k, g] of Object.entries(this.decors || {})) g.visible = k === name;
    // matériaux précalculés : même albédo que les matériaux temps réel
    for (const m of this.bakedMeshes || []) {
      const std = m.userData.std, b = m.userData.baked;
      b.color.copy(std.color);
      if (std === M.marble) { b.map = std.map; b.needsUpdate = true; }
    }
    this.photo?.sceneChanged();
  }

  dispose() {
    this.disposed = true;
    this.visible = false;
    this.running = false;
    this.photo?.active && this.photo.stop();
    this.resizeObserver?.disconnect();
    this.renderer?.dispose();
    this.stopTour?.();
    this.canvas?.remove();
    this.hud?.remove();
    this.joy?.el.remove();
    this.labelsEl?.replaceChildren();
  }

  /** Charge le mobilier Blender de chaque type d'étage et le place sur les niveaux concernés. */
  async loadFurniture(root) {
    const base = import.meta.env.BASE_URL + 'assets/';
    const loader = new GLTFLoader();
    const draco = new DRACOLoader().setDecoderPath(base + 'draco/');
    loader.setDRACOLoader(draco);
    const kinds = [...new Set(this.parts.map((p) => p.st.kind).filter((k) => k === 'L' || k === 'F4'))];
    const scenes = {};
    for (const k of kinds) {
      const g = await loader.loadAsync(base + `interieurs/mobilier_${k}.gltf`);
      g.scene.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true;
        const ms = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of ms) {
          m.envMapIntensity = 0.55;
          if (m.transparent) { m.depthWrite = false; o.castShadow = false; }
        }
      });
      scenes[k] = mergeByMat(g.scene);
    }
    draco.dispose();
    let first = true;
    for (const p of this.parts) {
      const sc = scenes[p.st.kind];
      if (!sc) continue;
      const inst = first ? sc : sc.clone(true);
      first = false;
      inst.position.y = p.st.Y;
      root.add(inst);
      if (!this.imm) break;
    }
  }

  /** Lumières (baies, plafonniers) replacées sur le niveau k. */
  placeLights(k) {
    if (k === this.lightStorey) return;
    this.lightStorey = k;
    const part = this.parts[k], Y = part.st.Y;
    const wins = part.windows.filter((w) => Math.min(w.top, H) - Math.max(w.sill, 0) >= 0.4).slice(0, this.rects.length);
    this.rects.forEach((l, i) => {
      const w = wins[i];
      if (!w) { l.userData.base = 0; l.intensity = 0; return; }
      const wd = Math.abs(w.to - w.from), hh = Math.min(w.top, H) - Math.max(w.sill, 0);
      l.width = wd; l.height = hh;
      l.position.set((w.from + w.to) / 2, Y + (Math.max(w.sill, 0) + Math.min(w.top, H)) / 2, w.at + w.inward * 0.35);
      l.rotation.set(0, w.inward === -1 ? 0 : Math.PI, 0);
      l.userData.base = w.front ? 3.0 : 2.4;
      l.intensity = l.userData.base * (this.rectFactor ?? 1);
    });
    const rooms = part.rooms.filter((r) => !['circ', 'exterieur', 'rangement'].includes(r.type)).slice(0, this.lamps.length);
    this.lamps.forEach((l, i) => {
      const r = rooms[i];
      if (!r) { l.userData.base = 0; l.intensity = 0; return; }
      l.position.set(r.cx, Y + H - 0.35, r.cz);
      l.distance = Math.max(r.w, r.d) * 1.4;
      l.userData.base = r.type === 'salon' || r.type === 'sejour' ? 9 : 5;
      l.intensity = l.userData.base * (this.lampFactor ?? 0);
    });
    if (this.imm) { this.sun.target.position.set(0, Y, -8.4); this.sun.target.updateMatrixWorld(); }
  }

  /** Destinations de la visite : pièces du logement, ou repères de l'immeuble entier. */
  get destinations() {
    if (this._dest) return this._dest;
    const out = [];
    const roomDest = (r, k, prefix = '') => ({ id: prefix + r.id, name: r.name, k, p: [r.view.p[0] + 7.4, -r.view.p[1]], t: [r.view.t[0] + 7.4, -r.view.t[1]], room: r });
    if (!this.imm) {
      for (const r of this.plan.allRooms) out.push(roomDest(r, 0));
    } else {
      const P = (id, name, st, p, t) => out.push({ id, name, k: STOREYS.findIndex((x) => x.id === st), p, t });
      P('rue', 'Boulevard', 'rdc', [10.3, -2.4], [10.3, 6]);
      P('hall', 'Hall d’entrée', 'rdc', [10.3, 2.2], [10.6, 9]);
      P('mez', 'Palier de la mezzanine', 'mez', [10.55, 7.6], [13.2, 8.4]);
      for (const st of STOREYS.slice(2)) P('p-' + st.id, 'Palier, ' + st.label, st.id, [10.55, 7.4], [10.5, 3.5]);
      STOREYS.forEach((st, k) => {
        const part = this.parts[k];
        for (const r of part.rooms) out.push(roomDest(r, k, st.id + ':'));
      });
    }
    return (this._dest = out);
  }

  /** Points de vue de visite, un par pièce. */
  viewpoint(id) {
    const d = this.destinations.find((x) => x.id === id);
    if (!d) return null;
    const Y = this.parts[d.k].st.Y;
    return { pos: new THREE.Vector3(d.p[0] - 7.4, Y + EYE, -d.p[1]), target: new THREE.Vector3(d.t[0] - 7.4, Y + 1.25, -d.t[1]), d };
  }

  /** Première destination : séjour du logement, ou le boulevard devant l'immeuble. */
  get mainRoom() {
    if (this.imm) return 'rue';
    return (this.plan.rooms.find((r) => r.type === 'salon') || this.plan.rooms[0]).id;
  }

  /** Place le marcheur à la position de la caméra (sol le plus proche sous les yeux). */
  syncWalker() {
    const [px, py] = [this.camera.position.x + 7.4, -this.camera.position.z];
    const s = this.world.surface(px, py, this.camera.position.y - EYE);
    Object.assign(this.walker, { px, py, e: s ? s.y : this.camera.position.y - EYE });
    this.walker.ey = this.walker.e;
  }

  /** Déplacement libre (clavier, manette) avec collisions et suivi du sol. */
  stepWalk(dt) {
    const K = this.keys, j = this.joy.v;
    let f = (K.has('arrowup') || K.has('z') || K.has('w') ? 1 : 0) - (K.has('arrowdown') || K.has('s') ? 1 : 0) - j[1];
    let r = (K.has('d') ? 1 : 0) - (K.has('q') || K.has('a') ? 1 : 0) + j[0];
    const turn = (K.has('arrowleft') ? 1 : 0) - (K.has('arrowright') ? 1 : 0);
    if (turn) { this.look.yaw += turn * dt * 1.8; this.look.apply(); }
    const len = Math.hypot(f, r);
    if (len > 1) { f /= len; r /= len; }
    if (len > 0.05) {
      const v = (K.has('shift') ? 2.6 : 1.4) * dt, y = this.look.yaw;
      // avant : −z à lacet nul ; en plan, py = −z
      const dpx = (-Math.sin(y) * f + Math.cos(y) * r) * v, dpy = (Math.cos(y) * f + Math.sin(y) * r) * v;
      this.tryMove(dpx, dpy);
    }
    this.applyWalker(dt);
  }

  tryMove(dpx, dpy) {
    const W = this.walker;
    for (const [a, b] of [[dpx, dpy], [dpx, 0], [0, dpy]]) {
      if (!a && !b) continue;
      const s = this.world.surface(W.px + a, W.py + b, W.e);
      if (s) { W.px += a; W.py += b; W.e = s.y; return true; }
    }
    return false;
  }

  applyWalker(dt) {
    const W = this.walker;
    W.ey += (W.e - W.ey) * Math.min(1, dt * 10);
    this.camera.position.set(W.px - 7.4, W.ey + EYE, -W.py);
    const k = this.world.storeyAt(W.e);
    if (this.imm) this.placeLights(k);
    if ((this._hudT = (this._hudT || 0) + dt) > 0.25) { this._hudT = 0; this.updateHud(k); }
    this.photo?.cameraMoved();
  }

  updateHud(k) {
    const W = this.walker, part = this.parts[k];
    const x = W.px - 7.4, z = -W.py;
    const room = part.rooms.find((r) => r.rects.some(([a, b, c, d]) => x >= a && x <= c && z >= b && z <= d));
    let where = room?.name;
    if (!where) where = W.py < 1.3 && k === 0 ? 'Boulevard' : W.px > 11.4 && W.py > 6.7 && W.py < 10.3 ? 'Escalier' : W.px > 9.4 && W.px < 11.6 ? (k === 0 ? 'Hall d’entrée' : 'Palier') : '';
    const lg = room?.lg ? (part.st.kind === 'F4' ? ' · F4' : room.lg === 1 ? ' · F3 traversant' : ' · F3 sur rue') : '';
    const txt = (this.imm ? part.st.label + (where ? ' · ' : '') : '') + where + lg;
    if (txt !== this._hudTxt) { this._hudTxt = txt; this.hud.textContent = txt; }
  }

  /** Marche automatique le long d'un trajet calculé (A*). */
  walkPath(px, py, e) {
    this.syncWalker();
    const pts = this.world.path([this.walker.px, this.walker.py, this.walker.e], [px, py, e]);
    if (!pts) return Promise.resolve(false);
    return new Promise((resolve) => { this.auto = { pts, i: 1, resolve }; });
  }

  stepAuto(dt) {
    const A = this.auto, W = this.walker;
    let v = 1.25 * dt;
    while (v > 0 && A.i < A.pts.length) {
      const [tx, ty, te] = A.pts[A.i];
      const dx = tx - W.px, dy = ty - W.py, d = Math.hypot(dx, dy);
      if (d <= v) { W.px = tx; W.py = ty; W.e = te; A.i++; v -= d; continue; }
      W.px += (dx / d) * v; W.py += (dy / d) * v;
      const s = this.world.surface(W.px, W.py, W.e); if (s) W.e = s.y;
      // regard dans le sens de la marche (lacet : avant = −z)
      const yaw = Math.atan2(-dx, dy);
      let dyaw = ((yaw - this.look.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
      this.look.yaw += dyaw * Math.min(1, dt * 3.5);
      this.look.pitch += ((te < W.e - 0.1 ? -0.22 : te > W.e + 0.1 ? 0.06 : -0.05) - this.look.pitch) * Math.min(1, dt * 2);
      this.look.apply();
      v = 0;
    }
    this.applyWalker(dt);
    if (A.i >= A.pts.length) { this.auto = null; A.resolve(true); }
  }

  /** Visite guidée : toutes les pièces du logement (ou de l'immeuble), à pied. */
  async toggleTour() {
    if (this.touring) { this.stopTour(); return false; }
    const start = this.imm ? 'rue' : this.entryRoom;
    if (this.mode !== 'visite') await this.setMode('visite', { instant: true, room: start });
    // caméra encore en transition (clic juste après « Marcher ») : on pose d'abord le visiteur au sol
    this.syncWalker();
    if (!this.world.surface(this.walker.px, this.walker.py, this.walker.e)) await this.setMode('visite', { instant: true, room: start });
    this.touring = true;
    this.container.dispatchEvent(new CustomEvent('tour', { detail: true }));
    const order = this.tourOrder();
    for (const d of order) {
      if (!this.touring) break;
      const Y = this.parts[d.k].st.Y;
      const ok = await this.walkPath(d.p[0], d.p[1], Y);
      if (!this.touring) break;
      if (!ok) continue;
      this.currentRoom = d.id;
      this.container.dispatchEvent(new CustomEvent('roomchange', { detail: d.id }));
      await this.turnTo(d.t[0], d.t[1]);
      await new Promise((r) => setTimeout(r, 1100));
    }
    this.stopTour();
    return false;
  }

  stopTour() {
    if (this.auto) { const a = this.auto; this.auto = null; a.resolve(false); }
    if (!this.touring) return;
    this.touring = false;
    this.container.dispatchEvent(new CustomEvent('tour', { detail: false }));
  }

  turnTo(px, py) {
    const W = this.walker, yaw = Math.atan2(-(px - W.px), py - W.py);
    const y0 = this.look.yaw, p0 = this.look.pitch;
    const dyaw = ((yaw - y0 + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    return tween(900, (t) => { this.look.yaw = y0 + dyaw * t; this.look.pitch = p0 + (-0.08 - p0) * t; this.look.apply(); });
  }

  get entryRoom() {
    const r = this.plan.rooms.find((x) => /^(Entrée|Hall|Dégagement)/.test(x.name)) || this.plan.rooms[0];
    return r.id;
  }

  /** Ordre de visite : de proche en proche depuis l'entrée ; immeuble : rue, hall, escalier, logements. */
  tourOrder() {
    const D = this.destinations;
    const near = (list, from) => {
      const out = [], rest = list.slice();
      let cur = from;
      while (rest.length) {
        rest.sort((a, b) => Math.hypot(a.p[0] - cur[0], a.p[1] - cur[1]) - Math.hypot(b.p[0] - cur[0], b.p[1] - cur[1]));
        const n = rest.shift(); out.push(n); cur = n.p;
      }
      return out;
    };
    const rooms = (k, lg) => D.filter((d) => d.k === k && d.room && d.room.lg === lg && d.room.type !== 'circ');
    if (!this.imm) {
      const list = D.filter((d) => d.room.lg === this.plan.lg && d.room.type !== 'circ');
      return near(list, [10.5, 6]);
    }
    const id = (x) => D.find((d) => d.id === x);
    const e3 = STOREYS.findIndex((s) => s.id === 'e3'), e6 = STOREYS.findIndex((s) => s.id === 'e6');
    return [id('rue'), id('hall'), id('p-e1'), id('p-e2'), id('p-e3'),
      ...near(rooms(e3, 1), [10.5, 9]), id('p-e3'), ...near(rooms(e3, 2), [10.5, 6]), id('p-e3'),
      id('p-e4'), id('p-e5'), id('p-e6'), ...near(rooms(e6, 1), [10.5, 8]), id('p-e6')].filter(Boolean);
  }

  setMode(mode, { instant = false, room = this.mainRoom } = {}) {
    this.mode = mode;
    const visit = mode === 'visite';
    this.ceiling.visible = visit;
    this.orbit.enabled = !visit;
    this.look.enabled = visit;
    this.container.classList.toggle('is-visit', visit);
    this.buildLabels(!visit);
    this.updateBaked();
    this.container.classList.toggle('is-walk', visit);
    if (!visit) this.stopTour();
    this.hud.textContent = ''; this._hudTxt = '';
    if (visit) { this.canvas.focus({ preventScroll: true }); return this.goToRoom(room, { instant, teleport: true }); }
    this.camera.fov = 38; this.camera.updateProjectionMatrix();
    const target = this.imm ? new THREE.Vector3(0, 15, -8.5) : new THREE.Vector3(0, 0, -this.plan.depth / 2);
    const k = Math.max(1, 1.35 / Math.max(this.camera.aspect, 0.3)) * (this.imm ? 2.4 : 1); // recul sur écran vertical
    const pos = new THREE.Vector3(-12.5, 17, 9.5).multiplyScalar(k).add(target);
    this.orbit.maxDistance = 40 * k;
    if (instant) { this.camera.position.copy(pos); this.orbit.target.copy(target); this.orbit.update(); return; }
    return this.fly(pos, target, () => this.orbit.update());
  }

  goToRoom(id, { instant = false, teleport = false } = {}) {
    const v = this.viewpoint(id);
    if (!v) return;
    this.currentRoom = id;
    if (!teleport && !instant && this.mode === 'visite') {
      this.stopTour();
      const Y = this.parts[v.d.k].st.Y;
      return this.walkPath(v.d.p[0], v.d.p[1], Y).then((ok) => (ok ? this.turnTo(v.d.t[0], v.d.t[1]) : this.goToRoom(id, { teleport: true })));
    }
    this.adaptExposure();
    this.camera.fov = 62; this.camera.updateProjectionMatrix();
    const q1 = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(v.pos, v.target, new THREE.Vector3(0, 1, 0)));
    const done = () => { this.look.setFromCamera(); this.syncWalker(); this.photo?.cameraMoved(); };
    if (instant) { this.camera.position.copy(v.pos); this.camera.quaternion.copy(q1); done(); return; }
    const p0 = this.camera.position.clone(), q0 = this.camera.quaternion.clone();
    this.flying = true;
    return tween(1200, (t) => {
      this.camera.position.lerpVectors(p0, v.pos, t);
      this.camera.quaternion.slerpQuaternions(q0, q1, t);
    }, () => { this.flying = false; done(); });
  }

  fly(pos, target, onUpdate) {
    const p0 = this.camera.position.clone(), t0 = this.orbit.target.clone();
    const look = new THREE.Vector3();
    this.camera.getWorldDirection(look);
    const lookFrom = p0.clone().add(look.multiplyScalar(5));
    return tween(1200, (t) => {
      this.camera.position.lerpVectors(p0, pos, t);
      this.orbit.target.lerpVectors(this.mode === 'plan' && t0 ? lookFrom : t0, target, t);
      this.camera.lookAt(this.orbit.target);
      onUpdate?.();
    }, () => this.photo?.cameraMoved());
  }

  onKey(e, down) {
    if (this.mode !== 'visite') return;
    const k = e.key.toLowerCase();
    if (!['arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'z', 'q', 's', 'd', 'w', 'a', 'shift'].includes(k)) return;
    e.preventDefault();
    if (down) { this.keys.add(k); if (this.auto) this.stopTour(); } else this.keys.delete(k);
  }

  walkTo(e) {
    if (this.mode !== 'visite') return;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, this.camera);
    const hit = ray.intersectObjects(this.floorMeshes, false).find((h) => h.face && h.face.normal.y > 0.9);
    if (!hit) return;
    this.stopTour();
    this.walkPath(hit.point.x + 7.4, -hit.point.z, hit.point.y);
  }

  buildLabels(show) {
    if (!this.labelsEl) return;
    this.labelsEl.replaceChildren();
    this.labels = [];
    if (!show) return;
    for (const r of this.plan.rooms) {
      if (r.type === 'circ' || this.imm) continue;
      const el = document.createElement('button');
      el.type = 'button';
      el.className = 'room-label is-action';
      el.textContent = r.name;
      el.addEventListener('click', () => this.container.dispatchEvent(new CustomEvent('room', { detail: r.id })));
      this.labelsEl.append(el);
      this.labels.push({ el, pos: new THREE.Vector3(r.cx, 0.3, r.cz) });
    }
  }

  updateLabels() {
    if (!this.labels?.length) return;
    const w = this.container.clientWidth, h = this.container.clientHeight;
    const v = new THREE.Vector3();
    for (const { el, pos } of this.labels) {
      v.copy(pos).project(this.camera);
      el.style.transform = `translate(-50%, -50%) translate(${((v.x + 1) / 2) * w}px, ${((1 - v.y) / 2) * h}px)`;
      el.style.opacity = v.z > 1 ? 0 : 1;
    }
  }

  resize() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.photo?.resize(w, h);
  }

  start() {
    if (this.running || this.disposed) return;
    this.running = true;
    const loop = () => {
      if (!this.visible) { this.running = false; return; }
      const now = performance.now(), dt = Math.min(0.05, (now - (this._t || now)) / 1000); this._t = now;
      if (this.orbit.enabled) this.orbit.update();
      else if (this.mode === 'visite' && !this.flying) { if (this.auto) this.stepAuto(dt); else this.stepWalk(dt); }
      if (!this.photo?.active) this.composer.render();
      this.updateLabels();
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }

  /** Réglages physiques du lancer de rayons : ciel réel, sans les lumières d'appoint du temps réel. */
  applyPT(on) {
    const A = AMB[this.ambiance];
    this.ptOn = on;
    this.updateBaked();
    this.rects.forEach((l) => { l.visible = !on; });
    this.hemi.visible = !on;
    // rendu photoréaliste : ciel et soleil renforcés, la pièce s'éclaire par les fenêtres
    this.sun.intensity = A.sunI * (on ? A.ptSun : 1);
    this.sun.color.setHex(on && A.ptSunColor ? A.ptSunColor : A.sun); // lumière du jour blanche
    if (on) { this.scene.environmentIntensity = A.ptEnv; this.ptExposure = A.ptExp; }
    else { this.scene.environmentIntensity = A.env; this.ptExposure = null; }
  }

  async togglePhoto() {
    const { PhotoMode } = await import('./pathtrace.js');
    if (!this.photo) this.photo = new PhotoMode(this.container, this.scene, this.camera, { exposure: () => this.ptExposure ?? this.renderer.toneMappingExposure });
    const on = !this.photo.active;
    this.applyPT(on);
    try {
      const r = await this.photo.toggle();
      if (!r) this.applyPT(false);
      return r;
    } catch (e) { this.applyPT(false); throw e; }
  }
}

// accès pour les tests sans navigateur
export { buildApartment as _buildApartment, furnish as _furnish, interiorMaterials as _interiorMaterials };
