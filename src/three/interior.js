// Visite intérieure de l'appartement F6 (3e étage) : maquette « maison de poupée »
// et visite à hauteur d'œil, mobilier scanné (Poly Haven, CC0), lumière du jour.
import * as THREE from 'three';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createRenderer, createComposer, loadHDR, setAnisotropy, pbr, addBox, mergeByMaterial, placeModel, tween, whenVisible } from './common.js';
import { createMaterials, wall, wbox, windowAt, railing, buildContext } from './building.js';
import { streetLife } from './details.js';
import { PLANS, LEVELS } from './apartment-data.js';

const H = 2.9;        // hauteur sous plafond
const EYE = 1.6;      // hauteur des yeux

const AMB = {
  jour: { hdr: 'day', env: 0.22, hemi: 0.75, bg: 1.0, sun: 0xfff0dc, sunI: 3.6, sunPos: [9, 9, 16], exposure: 1.2, lights: 0, rect: 1, ptEnv: 1.0, ptExp: 6.0 },
  soir: { hdr: 'dusk', env: 0.12, hemi: 0.25, bg: 0.8, sun: 0xff9a52, sunI: 2.6, sunPos: [16, 3.2, 12], exposure: 1.1, lights: 1, rect: 0.35, ptEnv: 0.7, ptExp: 4.6 },
};

const DECORS = {
  classique: { paint: 0xf6efe4, floor: 'marble', rug: 0x7e4a3c, curtain: 0xefe3cc, accent: null, duvets: [0x9aa597, 0xcdb8a0] },
  moderne: { paint: 0xf4f2ee, floor: 'parquet', rug: 0xd5d0c7, curtain: 0xf7f5f1, accent: 0x8e9590, duvets: [0xd5d8db, 0xbfb6a8] },
  oriental: { paint: 0xf1e3cb, floor: 'zellige', rug: 0x8c2328, curtain: 0xc9a24a, accent: 0x2e6b70, duvets: [0x8c2328, 0x2e6b70] },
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
  });
  nameMaterials(R);
  return R;
}

/* ------------------------------------------------------------------ */
/* Construction de l'appartement                                       */
/* ------------------------------------------------------------------ */
function buildApartment(M, plan = PLANS.F6) {
  const g = new THREE.Group();
  const ceiling = new THREE.Group();
  const furniture = new THREE.Group();
  furniture.userData.keep = true;
  const midZ = -plan.depth / 2;

  // dalle + revêtements de sol par pièce
  addBox(g, M.slab, -7.4, -0.35, -plan.depth, 7.4, -0.02, 0);
  const floorMat = { chambre: M.parquet, salon: M.marble, sejour: M.marble, circ: M.marble, cuisine: M.marble, sdb: M.bathFloor, wc: M.bathFloor, exterieur: M.deck };
  for (const r of plan.rooms) addBox(g, floorMat[r.type] || M.marble, r.x0, -0.02, r.z0, r.x1, 0, r.z1, { cast: false });

  // parties communes (palier, escalier, ascenseur) : volumes fermés
  for (const c of plan.core) addBox(g, M.core, c.x0, 0, c.z0, c.x1, H, c.z1);

  // murs et cloisons avec baies
  for (const s of plan.segments) {
    const a0 = Math.min(s.from, s.to), a1 = Math.max(s.from, s.to);
    const holes = plan.windows
      .filter((w) => w.dir === s.dir && Math.abs(w.at - s.at) < 0.02 && w.from >= a0 - 0.01 && w.to <= a1 + 0.01)
      .map((w) => (w.exterior && w.dir === 'x' && Math.abs(w.at) < 0.01
        ? { a0: w.from, a1: w.to, b0: 0.9, b1: 2.75 }
        : { a0: w.from, a1: w.to, b0: w.sill, b1: w.top }));
    if (s.exterior) {
      const out = s.dir === 'x' ? (s.at > midZ ? 1 : -1) : (s.at > 0 ? 1 : -1);
      wall(g, M.paint, { dir: s.dir, at: s.at, out, thick: 0.3, a0, a1, y0: 0, y1: H, holes });
    } else {
      wall(g, M.paint, { dir: s.dir, at: s.at + 0.06, out: 1, thick: 0.12, a0: a0 - 0.06, a1: a1 + 0.06, y0: 0, y1: H, holes });
    }
  }
  // façade de la terrasse : garde-corps
  for (const r of plan.railings) railing(g, M, { dir: r.dir, at: r.at, out: 1, a0: Math.min(r.from, r.to), a1: Math.max(r.from, r.to), y: 0 });

  // menuiseries
  for (const w of plan.windows) {
    const front = w.exterior && Math.abs(w.at) < 0.01;
    const b0 = front ? 0.9 : w.sill, b1 = front ? 2.75 : w.top;
    const isTerrace = !w.exterior; // fenêtre de cuisine sur la terrasse
    const out = w.dir === 'x' ? (isTerrace ? 1 : w.at > midZ ? 1 : -1) : (w.at > 0 ? 1 : -1);
    windowAt(g, null, M, { dir: w.dir, at: isTerrace ? w.at + 0.06 : w.at, out, a0: w.from, a1: w.to, b0, b1, panes: front ? 3 : 2, inset: isTerrace ? 0.02 : 0.1 });
    // tablette intérieure
    const depth = isTerrace ? 0.12 : 0.3;
    wbox(g, M.sill, w.dir, isTerrace ? w.at + 0.06 : w.at, out, w.from - 0.03, w.to + 0.03, b0 - 0.03, b0, depth - 0.02, depth + 0.03);
  }

  // portes : linteaux, vantaux, porte-fenêtre, porte palière
  for (const d of plan.doors) {
    const a0 = Math.min(d.from, d.to), a1 = Math.max(d.from, d.to);
    const top = d.open ? 2.45 : d.glass ? 2.3 : 2.12;
    wall(g, M.paint, { dir: d.dir, at: d.at + 0.06, out: 1, thick: 0.12, a0, a1, y0: top, y1: H });
    if (d.open) continue;
    if (d.glass) {
      windowAt(g, null, M, { dir: d.dir, at: d.at - 0.06, out: -1, a0, a1, b0: 0, b1: top, panes: 2, sill: false, inset: 0.0 });
      continue;
    }
    const w = a1 - a0 - 0.04;
    const leafMat = d.entry ? M.entryDoor : M.doorLeaf;
    if (d.entry) {
      wbox(g, leafMat, d.dir, d.at + 0.06, 1, a0 + 0.02, a1 - 0.02, 0, top, 0.02, 0.08);
      wbox(g, M.chrome, d.dir, d.at + 0.06, 1, a1 - 0.16, a1 - 0.12, 0.95, 1.05, -0.04, 0.02);
      continue;
    }
    // vantail entrouvert (pivot sur l'extrémité a0)
    const leaf = new THREE.Group();
    const lg = new THREE.Mesh(new THREE.BoxGeometry(w, top - 0.01, 0.04), leafMat);
    lg.position.set(w / 2, (top - 0.01) / 2, 0);
    lg.castShadow = lg.receiveShadow = true;
    const knob = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.02, 0.06), M.chrome);
    knob.position.set(w - 0.08, 1.02, 0);
    leaf.add(lg, knob);
    leaf.userData.keep = true;
    if (d.dir === 'x') { leaf.position.set(a0 + 0.02, 0, d.at); leaf.rotation.y = THREE.MathUtils.degToRad(-70); }
    else { leaf.position.set(d.at, 0, a0 + 0.02); leaf.rotation.y = THREE.MathUtils.degToRad(-20); }
    furniture.add(leaf);
  }

  // faïence murale dans les pièces d'eau (jusqu'à 2,20 m)
  for (const r of plan.rooms.filter((x) => x.type === 'sdb' || x.type === 'wc')) {
    const inset = 0.065, t = 0.012, top = 2.2;
    const edges = [
      { dir: 'x', at: r.z0, a0: r.x0, a1: r.x1, s: 1 }, { dir: 'x', at: r.z1, a0: r.x0, a1: r.x1, s: -1 },
      { dir: 'z', at: r.x0, a0: r.z0, a1: r.z1, s: 1 }, { dir: 'z', at: r.x1, a0: r.z0, a1: r.z1, s: -1 },
    ];
    for (const e of edges) {
      const cuts = plan.doors.filter((d) => d.dir === e.dir && Math.abs(d.at - e.at) < 0.02)
        .map((d) => ({ a0: Math.min(d.from, d.to), a1: Math.max(d.from, d.to), b0: 0, b1: 2.15 }));
      const ext = Math.abs(e.at) < 0.01 || Math.abs(e.at + plan.depth) < 0.01 || Math.abs(Math.abs(e.at) - 7.4) < 0.01;
      const off = ext ? 0.3 : inset;
      const at = e.at + e.s * (off + t);
      wall(g, M.bathWall, { dir: e.dir, at, out: e.s, thick: t, a0: e.a0 + 0.07, a1: e.a1 - 0.07, y0: 0, y1: top, holes: cuts });
    }
  }

  // plafond
  addBox(ceiling, M.ceiling, -7.4, H, -plan.depth, 7.4, H + 0.25, 0, { cast: true, receive: true });

  mergeByMaterial(g);
  mergeByMaterial(ceiling);
  return { group: g, ceiling, furniture, plan };
}

/* ------------------------------------------------------------------ */
/* Mobilier                                                             */
/* ------------------------------------------------------------------ */
function bed(parent, M, { x, z, rot = 0, w = 1.6, l = 2.05, duvet }) {
  const g = new THREE.Group();
  addBox(g, M.oak, -w / 2 - 0.04, 0.1, -0.04, w / 2 + 0.04, 0.32, l);           // sommier
  addBox(g, M.fabric, -w / 2, 0.32, 0, w / 2, 0.55, l - 0.02);                  // matelas
  addBox(g, duvet, -w / 2 - 0.03, 0.5, 0.55, w / 2 + 0.03, 0.6, l + 0.02);      // couette
  addBox(g, duvet, -w / 2 - 0.035, 0.18, l - 0.02, w / 2 + 0.035, 0.6, l + 0.03); // retombée
  addBox(g, M.headboard, -w / 2 - 0.12, 0.1, -0.12, w / 2 + 0.12, 1.25, -0.02); // tête de lit
  for (const s of [-1, 1]) addBox(g, M.fabric, s * w / 4 - 0.3, 0.55, 0.08, s * w / 4 + 0.3, 0.72, 0.5); // oreillers
  for (const s of [-1, 1]) addBox(g, M.oak, s * (w / 2 + 0.12) - 0.04, 0, -0.04, s * (w / 2 + 0.12) + 0.04, 0.1, 0.04);
  g.position.set(x, 0, z);
  g.rotation.y = THREE.MathUtils.degToRad(rot);
  g.userData.keep = true;
  mergeByMaterial(g);
  parent.add(g);
  return g;
}

function wardrobe(parent, M, { x0, z0, x1, z1, h = 2.4 }) {
  const g = new THREE.Group();
  addBox(g, M.lacquer, x0, 0, z0, x1, h, z1);
  const alongX = Math.abs(x1 - x0) > Math.abs(z1 - z0);
  const n = Math.max(2, Math.round((alongX ? x1 - x0 : z1 - z0) / 0.6));
  for (let i = 1; i < n; i++) {
    const t = i / n;
    if (alongX) { const x = x0 + (x1 - x0) * t; addBox(g, M.core, x - 0.004, 0.02, Math.max(z0, z1) - 0.002, x + 0.004, h - 0.02, Math.max(z0, z1) + 0.002); }
    else { const z = z0 + (z1 - z0) * t; addBox(g, M.core, Math.max(x0, x1) - 0.002, 0.02, z - 0.004, Math.max(x0, x1) + 0.002, h - 0.02, z + 0.004); }
  }
  g.userData.keep = true;
  mergeByMaterial(g);
  parent.add(g);
}

function curtain(parent, M, { dir, at, a0, a1 }) {
  const g = new THREE.Group();
  for (const [s, e] of [[a0 - 0.35, a0 + 0.25], [a1 - 0.25, a1 + 0.35]]) {
    if (dir === 'x') addBox(g, M.curtain, s, 0.02, at - 0.42, e, 2.82, at - 0.38, { cast: false });
    else addBox(g, M.curtain, at - 0.42, 0.02, s, at - 0.38, 2.82, e, { cast: false });
  }
  g.userData.keep = true;
  parent.add(g);
}

/* ---------- éléments réutilisables ---------- */
function kitchen(F, M, c, { frontRun = true } = {}) {
  const K = new THREE.Group(); K.userData.keep = true; F.add(K);
  const kx0 = c.x0 + 0.3, kz0 = c.z0 + 0.1, kz1 = c.z1 - 0.08;
  addBox(K, M.lacquer, kx0, 0.1, kz0 + 0.75, kx0 + 0.6, 0.88, kz1 - (frontRun ? 0 : 0.6));
  addBox(K, M.core, kx0, 0, kz0 + 0.75, kx0 + 0.56, 0.1, kz1 - (frontRun ? 0 : 0.6));
  addBox(K, M.counter, kx0 - 0.01, 0.88, kz0 + 0.75, kx0 + 0.63, 0.92, kz1 - (frontRun ? 0 : 0.6));
  if (frontRun) {
    addBox(K, M.lacquer, kx0 + 0.6, 0.1, kz1 - 0.6, c.x1 - 1.2, 0.88, kz1);
    addBox(K, M.counter, kx0 + 0.6, 0.88, kz1 - 0.63, c.x1 - 1.2, 0.92, kz1);
    addBox(K, M.steelApp, c.cx - 0.4, 0.86, kz1 - 0.52, c.cx + 0.25, 0.925, kz1 - 0.1);
    const tap = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.32, 12), M.chrome);
    tap.position.set(c.cx - 0.08, 1.08, kz1 - 0.06); K.add(tap);
  } else {
    // linéaire le long du mur du fond (la façade est une porte-fenêtre)
    addBox(K, M.lacquer, kx0 + 0.6, 0.1, c.z0 + 0.1, kx0 + 2.4, 0.88, c.z0 + 0.7);
    addBox(K, M.counter, kx0 + 0.6, 0.88, c.z0 + 0.08, kx0 + 2.4, 0.92, c.z0 + 0.72);
    addBox(K, M.steelApp, kx0 + 1.2, 0.86, c.z0 + 0.15, kx0 + 1.85, 0.925, c.z0 + 0.6);
    addBox(K, M.lacquer, kx0 + 0.6, 1.45, c.z0 + 0.1, kx0 + 2.4, 2.25, c.z0 + 0.46);
  }
  addBox(K, M.steelApp, kx0, 0, kz0, kx0 + 0.68, 2.05, kz0 + 0.72);
  addBox(K, M.lacquer, kx0, 1.45, kz0 + 0.75, kx0 + 0.36, 2.25, kz1 - 0.9);
  addBox(K, M.bathWall, kx0 - 0.005, 0.92, kz0 + 0.75, kx0 + 0.005, 1.45, kz1 - (frontRun ? 0 : 0.6), { cast: false });
  addBox(K, M.hob, kx0 + 0.06, 0.92, c.cz - 0.3, kx0 + 0.56, 0.935, c.cz + 0.3);
  addBox(K, M.steelApp, kx0 + 0.08, 1.55, c.cz - 0.35, kx0 + 0.45, 1.62, c.cz + 0.35);
  mergeByMaterial(K);
}

function bath(F, M, r, { tub = true, wc = true, vanity = 'left' } = {}) {
  const B = new THREE.Group(); B.userData.keep = true; F.add(B);
  const x0 = r.x0 + 0.3, z0 = r.z0 + 0.08;
  if (tub) {
    addBox(B, M.porcelain, x0, 0, z0, Math.min(x0 + 1.7, r.x1 - 0.08), 0.56, z0 + 0.75);
    addBox(B, M.showerGlass, x0 + 1.0, 0.56, z0 + 0.73, Math.min(x0 + 1.7, r.x1 - 0.08), 2.0, z0 + 0.75, { cast: false });
  } else {
    addBox(B, M.bathFloor, r.x1 - 1.05, 0, z0, r.x1 - 0.08, 0.04, z0 + 0.95);
    addBox(B, M.showerGlass, r.x1 - 1.05, 0.04, z0 + 0.94, r.x1 - 0.08, 2.0, z0 + 0.96, { cast: false });
    const head = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.015, 24), M.chrome);
    head.position.set(r.x1 - 0.5, 2.05, z0 + 0.35); B.add(head);
  }
  if (vanity === 'left') {
    const vz = r.z1 - 0.95;
    addBox(B, M.oak, x0, 0.35, vz - 0.45, x0 + 0.5, 0.82, vz + 0.45);
    addBox(B, M.porcelain, x0 + 0.02, 0.82, vz - 0.3, x0 + 0.46, 0.92, vz + 0.3);
    addBox(B, M.mirror, x0 - 0.005, 1.15, vz - 0.4, x0 + 0.01, 1.95, vz + 0.4, { cast: false });
  } else {
    // meuble vasque contre le mur du fond (pièces longues et étroites)
    const vx = r.cx;
    addBox(B, M.oak, vx - 0.5, 0.35, r.z0 + 0.08, vx + 0.5, 0.82, r.z0 + 0.58);
    addBox(B, M.porcelain, vx - 0.32, 0.82, r.z0 + 0.1, vx + 0.32, 0.92, r.z0 + 0.54);
    addBox(B, M.mirror, vx - 0.45, 1.15, r.z0 + 0.065, vx + 0.45, 1.95, r.z0 + 0.075, { cast: false });
  }
  if (wc) {
    addBox(B, M.porcelain, r.x1 - 0.55, 0.3, r.z1 - 0.5, r.x1 - 0.15, 0.45, r.z1 - 0.15);
    addBox(B, M.porcelain, r.x1 - 0.12, 0.3, r.z1 - 0.48, r.x1 - 0.08, 1.0, r.z1 - 0.17);
  }
  mergeByMaterial(B);
}

function toilet(F, M, r, side = 'back') {
  const W = new THREE.Group(); W.userData.keep = true; F.add(W);
  if (side === 'back') {
    addBox(W, M.porcelain, r.cx - 0.2, 0.3, r.z0 + 0.08, r.cx + 0.2, 0.45, r.z0 + 0.6);
    addBox(W, M.porcelain, r.x0 + 0.08, 0.8, r.z0 + 0.6, r.x0 + 0.4, 0.88, r.z0 + 1.0);
  } else {
    addBox(W, M.porcelain, r.x0 + 0.08, 0.3, r.cz - 0.2, r.x0 + 0.6, 0.45, r.cz + 0.2);
    addBox(W, M.porcelain, r.x0 + 1.0, 0.8, r.z0 + 0.08, r.x0 + 1.4, 0.88, r.z0 + 0.4);
  }
  mergeByMaterial(W);
}

/** Salon : un ensemble de mobilier par style de décoration (un seul visible à la fois). */
function salonDecors(F, M, s, put) {
  const groups = {};
  const mk = (name) => { const g = new THREE.Group(); g.name = name; g.userData.keep = true; F.add(g); groups[name] = g; return g; };
  const putIn = (g, ...a) => put(g, ...a);

  // classique : canapé capitonné, fauteuils, table basse
  const C = mk('classique');
  putIn(C, 'sofa_03', s.x1 - 0.55, 0, s.cz - 0.3, -90, 1.15);
  putIn(C, 'throw_pillows_01', s.x1 - 0.6, 0.42, s.cz - 0.3, -90, 1);
  putIn(C, 'modern_arm_chair_01', s.x0 + 1.25, 0, s.z1 - 1.0, 135, 1);
  putIn(C, 'modern_arm_chair_01', s.x0 + 1.35, 0, s.cz - 1.4, 60, 1);
  putIn(C, 'modern_coffee_table_01', s.cx + 0.45, 0, s.cz - 0.3, 0, 1);

  // moderne : canapé d'angle bas en tissu clair
  const Mo = mk('moderne');
  const Mg = new THREE.Group(); Mg.userData.keep = true; Mo.add(Mg);
  const fx1 = s.x1 - 0.12, z0 = s.cz - 1.5, z1 = s.cz + 0.9;
  addBox(Mg, M.sofaModern, fx1 - 0.95, 0.1, z0, fx1, 0.42, z1);                 // assise
  addBox(Mg, M.sofaModern, fx1 - 0.25, 0.42, z0, fx1, 0.82, z1);                // dossier
  addBox(Mg, M.sofaModern, fx1 - 1.95, 0.1, z1, fx1, 0.42, z1 + 0.95);          // retour (méridienne)
  addBox(Mg, M.sofaModern, fx1 - 1.95, 0.42, z1 + 0.7, fx1 - 0.25, 0.82, z1 + 0.95);
  for (let k = 0; k < 3; k++) addBox(Mg, M.cushion, fx1 - 0.88, 0.42, z0 + 0.1 + k * 0.78, fx1 - 0.3, 0.52, z0 + 0.82 + k * 0.78);
  addBox(Mg, M.darkSteel, fx1 - 0.95, 0, z0, fx1 - 0.9, 0.1, z0 + 0.05);
  mergeByMaterial(Mg);
  putIn(Mo, 'modern_coffee_table_01', s.cx + 0.2, 0, s.cz - 0.3, 90, 1);
  putIn(Mo, 'modern_arm_chair_01', s.x0 + 1.3, 0, s.cz - 1.2, 70, 1);

  // oriental : sedari en L (banquettes basses), plateau en laiton, poufs
  const O = mk('oriental');
  const Og = new THREE.Group(); Og.userData.keep = true; O.add(Og);
  const bx1 = s.x1 - 0.1, bz0 = s.z0 + 0.12;
  addBox(Og, M.sedari, bx1 - 0.8, 0, bz0, bx1, 0.38, s.z1 - 0.9);              // banquette mur droit
  addBox(Og, M.sedari, s.x0 + 0.6, 0, bz0, bx1, 0.38, bz0 + 0.8);              // banquette mur du fond
  addBox(Og, M.brass, bx1 - 0.82, 0.37, bz0, bx1 - 0.78, 0.4, s.z1 - 0.9);     // galon doré
  addBox(Og, M.brass, s.x0 + 0.6, 0.37, bz0 + 0.78, bx1, 0.4, bz0 + 0.82);
  for (let z = bz0 + 0.9; z < s.z1 - 1.3; z += 0.75) addBox(Og, M.sedariCushion, bx1 - 0.22, 0.38, z, bx1 - 0.02, 0.85, z + 0.68);
  for (let x = s.x0 + 0.7; x < bx1 - 0.9; x += 0.75) addBox(Og, M.sedariCushion, x, 0.38, bz0 + 0.02, x + 0.68, 0.85, bz0 + 0.22);
  const tray = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.04, 40), M.brass);
  tray.position.set(s.cx + 0.3, 0.46, s.cz - 0.5); tray.castShadow = true; Og.add(tray);
  const stand = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.38, 0.44, 8, 1, true), M.oak);
  stand.position.set(s.cx + 0.3, 0.22, s.cz - 0.5); stand.castShadow = true; Og.add(stand);
  putIn(O, 'Ottoman_01', s.x0 + 1.1, 0, s.cz + 0.6, 0, 1);
  putIn(O, 'Ottoman_01', s.cx + 0.3, 0, s.z1 - 1.2, 30, 1);

  return groups;
}

/* ---------- aménagement du F6 (3e-4e étages) ---------- */
async function furnishF6(F, M, plan, put) {
  const R = Object.fromEntries(plan.rooms.map((r) => [r.id, r]));
  const s = R.sal;
  const decors = salonDecors(F, M, s, put);
  put(F, 'pachira_aquatica_01', s.x1 - 0.45, 0, s.z1 - 0.55, 0, 1.15);
  put(F, 'hanging_picture_frame_02', s.x1 - 0.32, 1.55, s.cz - 0.3, -90, 1.6, { anchor: 'center' });
  put(F, 'modern_ceiling_lamp_01', s.cx + 0.3, H, s.cz - 0.3, 0, 1, { anchor: 'top' });
  addBox(F, M.rug, s.cx - 1.25, 0.001, s.cz - 1.7, s.cx + 1.95, 0.012, s.cz + 1.1, { cast: false });
  curtain(F, M, { dir: 'x', at: 0, a0: 3.6, a1: 6.03 });

  const j = R.sej;
  put(F, 'round_wooden_table_01', j.cx - 0.2, 0, j.cz + 0.6, 0, 0.95);
  for (let k = 0; k < 4; k++) {
    const a = (k / 4) * Math.PI * 2 + Math.PI / 4;
    put(F, 'dining_chair_02', j.cx - 0.2 + Math.cos(a) * 0.82, 0, j.cz + 0.6 + Math.sin(a) * 0.82, -THREE.MathUtils.radToDeg(a) - 90, 1);
  }
  put(F, 'modern_ceiling_lamp_01', j.cx - 0.2, H, j.cz + 0.6, 0, 1, { anchor: 'top' });
  put(F, 'modern_wooden_cabinet', j.x1 - 0.3, 0, j.cz + 0.1, -90, 1);
  put(F, 'ceramic_vase_01', j.x1 - 0.3, 0.86, j.cz + 0.1, 0, 1.2);
  put(F, 'mid_century_lounge_chair', j.x0 + 0.85, 0, j.z0 + 1.2, 140, 1);
  put(F, 'Ottoman_01', j.x0 + 1.45, 0, j.z0 + 1.95, 0, 1);
  put(F, 'hanging_picture_frame_02', j.x1 - 0.08, 1.6, j.cz + 0.1, -90, 1.4, { anchor: 'center' });

  const c = R.cui;
  kitchen(F, M, c);
  put(F, 'round_wooden_table_01', c.cx + 0.55, 0, c.cz - 0.35, 0, 0.75);
  put(F, 'dining_chair_02', c.cx + 0.55, 0, c.cz - 1.05, 0, 1);
  put(F, 'dining_chair_02', c.cx + 1.25, 0, c.cz - 0.35, -90, 1);

  const c1 = R.ch1;
  bed(F, M, { x: c1.x0 + 0.32, z: c1.cz - 0.2, rot: 90, w: 1.4, duvet: M.duvetSage });
  put(F, 'side_table_01', c1.x0 + 0.55, 0, c1.cz - 1.25, 90, 1);
  wardrobe(F, M, { x0: c1.x0 + 0.35, z0: c1.z1 - 0.7, x1: c1.x0 + 2.6, z1: c1.z1 - 0.1 });
  put(F, 'potted_plant_04', c1.x1 - 0.45, 0, c1.z0 + 0.55, 0, 1.2);
  const c2 = R.ch2;
  bed(F, M, { x: c2.x1 - 0.12, z: c2.cz - 0.3, rot: -90, w: 1.4, duvet: M.duvetSand });
  put(F, 'side_table_01', c2.x1 - 0.35, 0, c2.cz + 0.75, -90, 1);
  wardrobe(F, M, { x0: c2.x0 + 0.1, z0: c2.z0 + 0.55, x1: c2.x0 + 0.7, z1: c2.z0 + 2.6 });
  const cp = R.chp;
  bed(F, M, { x: cp.x1 - 0.32, z: cp.cz - 0.3, rot: -90, w: 1.8, duvet: M.duvetSand });
  put(F, 'side_table_01', cp.x1 - 0.55, 0, cp.cz + 0.9, -90, 1);
  put(F, 'side_table_01', cp.x1 - 0.55, 0, cp.cz - 1.5, -90, 1);
  put(F, 'modern_arm_chair_01', cp.x0 + 0.9, 0, cp.z0 + 0.95, 45, 1);
  wardrobe(F, M, { x0: cp.x0 + 0.1, z0: cp.z0 + 1.8, x1: cp.x0 + 0.72, z1: cp.z1 - 0.2 });
  put(F, 'potted_plant_04', cp.x0 + 1.9, 0, cp.z0 + 0.5, 0, 1.1);
  const c3 = R.ch3;
  bed(F, M, { x: c3.x0 + 0.12, z: c3.cz - 0.3, rot: 90, w: 1.4, duvet: M.duvetSage });
  put(F, 'side_table_01', c3.x0 + 0.35, 0, c3.cz - 1.35, 90, 1);
  wardrobe(F, M, { x0: c3.x1 - 0.72, z0: c3.z0 + 0.95, x1: c3.x1 - 0.1, z1: c3.z0 + 3.2 });
  curtain(F, M, { dir: 'x', at: 0, a0: -1.87, a1: 0.59 });

  bath(F, M, R.sdb1, { tub: true });
  bath(F, M, R.sdb2, { tub: false });
  toilet(F, M, R.wc, 'back');

  put(F, 'side_table_01', R.hall.x0 + 0.35, 0, R.hall.cz, 90, 1);
  put(F, 'ceramic_vase_01', R.hall.x0 + 0.35, 0.55, R.hall.cz, 0, 1);
  const t = R.ter;
  put(F, 'outdoor_table_chair_set_01', t.cx + 0.2, 0, t.cz + 0.6, 15, 1);
  put(F, 'potted_plant_04', t.x0 + 0.65, 0, t.z1 - 0.6, 0, 1.4);
  put(F, 'planter_box_01', t.x1 - 0.7, 0, t.z1 - 0.45, 0, 1.2);
  put(F, 'pachira_aquatica_01', t.x0 + 0.7, 0, t.z0 + 0.7, 0, 1);
  return decors;
}

/* ---------- aménagement du F4 (5e-7e étages) ---------- */
async function furnishF4(F, M, plan, put) {
  const R = Object.fromEntries(plan.rooms.map((r) => [r.id, r]));
  const s = R.sal;
  const decors = salonDecors(F, M, s, put);
  put(F, 'pachira_aquatica_01', s.x1 - 0.45, 0, s.z1 - 0.55, 0, 1.15);
  put(F, 'hanging_picture_frame_02', s.x1 - 0.32, 1.55, s.cz - 0.3, -90, 1.6, { anchor: 'center' });
  put(F, 'modern_ceiling_lamp_01', s.cx + 0.3, H, s.cz - 0.3, 0, 1, { anchor: 'top' });
  addBox(F, M.rug, s.cx - 1.25, 0.001, s.cz - 1.7, s.cx + 1.95, 0.012, s.cz + 1.1, { cast: false });
  curtain(F, M, { dir: 'x', at: 0, a0: 3.6, a1: 6.03 });

  const c = R.cui;
  kitchen(F, M, c, { frontRun: false });
  put(F, 'round_wooden_table_01', c.cx + 0.5, 0, c.cz + 0.2, 0, 0.75);
  put(F, 'dining_chair_02', c.cx + 0.5, 0, c.cz - 0.5, 0, 1);
  put(F, 'dining_chair_02', c.cx + 1.2, 0, c.cz + 0.2, -90, 1);

  const c1 = R.ch1;
  bed(F, M, { x: c1.x0 + 0.32, z: c1.cz - 0.2, rot: 90, w: 1.6, duvet: M.duvetSand });
  put(F, 'side_table_01', c1.x0 + 0.55, 0, c1.cz - 1.35, 90, 1);
  wardrobe(F, M, { x0: c1.x0 + 0.35, z0: c1.z1 - 0.7, x1: c1.x0 + 2.4, z1: c1.z1 - 0.1 });
  put(F, 'potted_plant_04', c1.x1 - 0.45, 0, c1.z0 + 0.55, 0, 1.2);
  const c2 = R.ch2;
  bed(F, M, { x: c2.x1 - 0.12, z: c2.cz - 0.3, rot: -90, w: 1.4, duvet: M.duvetSage });
  put(F, 'side_table_01', c2.x1 - 0.35, 0, c2.cz + 0.75, -90, 1);
  wardrobe(F, M, { x0: c2.x0 + 0.1, z0: c2.z0 + 0.55, x1: c2.x0 + 0.7, z1: c2.z0 + 2.6 });
  const c3 = R.ch3;
  bed(F, M, { x: c3.x1 - 0.12, z: c3.cz + 0.2, rot: -90, w: 1.4, duvet: M.duvetSage });
  put(F, 'side_table_01', c3.x1 - 0.35, 0, c3.cz + 1.2, -90, 1);
  wardrobe(F, M, { x0: c3.x0 + 0.1, z0: c3.z0 + 1.3, x1: c3.x0 + 0.7, z1: c3.z0 + 3.3 });
  curtain(F, M, { dir: 'x', at: 0, a0: -1.87, a1: 0.59 });

  bath(F, M, R.sdb, { tub: true, wc: false });
  bath(F, M, R.sdb2, { tub: false, vanity: 'back' });
  toilet(F, M, R.wc, 'side');

  put(F, 'side_table_01', R.hall.cx, 0, R.hall.z0 + 0.35, 0, 1);
  put(F, 'ceramic_vase_01', R.hall.cx, 0.55, R.hall.z0 + 0.35, 0, 1);
  put(F, 'potted_plant_04', R.bal.x0 + 0.4, 0, R.bal.cz, 0, 1.0);
  put(F, 'potted_plant_04', R.bal.x1 - 0.4, 0, R.bal.cz, 0, 0.9);
  return decors;
}

async function furnish(F, M, plan) {
  const jobs = [];
  const put = (parent, ...a) => jobs.push(placeModel(parent, ...a).catch((e) => console.warn('modèle', a[0], e)));
  const decors = plan.id === 'F4' ? await furnishF4(F, M, plan, put) : await furnishF6(F, M, plan, put);
  await Promise.all(jobs);
  return decors;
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
  constructor(container, { onProgress, labelsEl, apt = 'F6' } = {}) {
    this.aptId = apt;
    this.decor = 'classique';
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
    const apt = buildApartment(M, PLANS[this.aptId]);
    this.floorY = LEVELS.find((l) => l.id === (this.aptId === 'F4' ? 'e5' : 'e3')).y;
    this.plan = apt.plan;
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
    sun.target.position.set(0, 0, -8.4);
    scene.add(sun, sun.target);

    // lumière du ciel entrant par les baies (sources surfaciques)
    this.rects = [];
    const addRect = (x, y, z, w, h, rotY, intensity = 2.6) => {
      const l = new THREE.RectAreaLight(0xfff6ea, intensity, w, h);
      l.position.set(x, y, z);
      l.rotation.y = rotY;
      l.userData.base = intensity;
      scene.add(l);
      this.rects.push(l);
    };
    for (const w of this.plan.windows) {
      const front = w.exterior && Math.abs(w.at) < 0.01;
      const b0 = front ? 0.9 : w.sill, b1 = front ? 2.75 : w.top;
      const cx = (w.from + w.to) / 2, wd = Math.abs(w.to - w.from), hh = b1 - b0, cy = (b0 + b1) / 2;
      if (w.dir === 'x') {
        const inward = front || !w.exterior ? -1 : 1; // vers l'intérieur de la pièce
        addRect(cx, cy, w.at + inward * 0.35, wd, hh, inward === -1 ? 0 : Math.PI, front ? 3.2 : 2.2);
      }
    }
    if (this.aptId === 'F6') addRect(-2.65 + 0.3, 1.2, (-5.97 - 4.6) / 2, 1.2, 2.2, -Math.PI / 2, 1.6); // porte-fenêtre du hall

    // éclairages intérieurs (ambiance soir)
    this.lamps = [];
    for (const r of this.plan.rooms) {
      if (['circ', 'exterieur'].includes(r.type)) continue;
      const l = new THREE.PointLight(0xffd2a0, 0, Math.max(r.w, r.d) * 1.4, 2);
      l.position.set(r.cx, H - 0.35, r.cz);
      l.userData.base = r.type === 'salon' || r.type === 'sejour' ? 9 : 5;
      scene.add(l);
      this.lamps.push(l);
    }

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
    this.canvas.setAttribute('aria-label', 'Visite 3D de l’appartement. À hauteur d’œil : flèches gauche et droite pour tourner, haut et bas pour avancer ou reculer.');
    this.canvas.addEventListener('keydown', (e) => this.onKey(e));
    this.canvas.addEventListener('wheel', (e) => {
      if (this.mode !== 'visite') return;
      e.preventDefault();
      camera.fov = THREE.MathUtils.clamp(camera.fov + Math.sign(e.deltaY) * 3, 28, 75);
      camera.updateProjectionMatrix();
      this.photo?.cameraMoved();
    }, { passive: false });
    this.floorMeshes = apt.group.children;

    THREE.DefaultLoadingManager.onProgress = (_u, l, t) => this.onProgress?.(l / t);
    await this.setAmbiance('jour', { instant: true });
    this.decors = await furnish(apt.furniture, M, this.plan);
    const s = this.plan.rooms.find((r) => r.id === 'sal');
    this.accent = new THREE.Mesh(new THREE.BoxGeometry(s.x1 - s.x0 - 0.5, H - 0.04, 0.012), M.accentWall);
    this.accent.position.set((s.x0 + s.x1) / 2 - 0.1, H / 2, s.z0 + 0.075);
    this.accent.receiveShadow = true;
    this.scene.add(this.accent);
    this.setDecor(this.decor);
    if (!this.skipBaked && this.aptId === 'F6') await this.loadBaked().catch((e) => console.warn('éclairage précalculé indisponible', e));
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
    this.sun.position.set(A.sunPos[0], A.sunPos[1], A.sunPos[2] - 8.4);
    this.renderer.toneMappingExposure = A.exposure;
    const from = this.lightsFactor ?? A.lights;
    const apply = (t) => {
      const n = from + (A.lights - from) * t;
      this.lightsFactor = n;
      this.sun.intensity = A.sunI;
      this.hemi.intensity = A.hemi;
      for (const l of this.lamps) l.intensity = l.userData.base * n;
      for (const l of this.rects) l.intensity = l.userData.base * A.rect;
      this.bloom.intensity = 0.2 + 0.5 * n;
    };
    if (instant) apply(1); else tween(600, apply);
    this.updateBaked();
    if (this.photo?.active) this.applyPT(true);
    this.photo?.sceneChanged();
  }

  /**
   * Éclairage précalculé dans Blender (lumière réelle, rebonds compris) : remplace la coque
   * procédurale par la coque dotée d'une seconde coordonnée de texture et de sa carte de lumière.
   */
  async loadBaked() {
    const base = import.meta.env.BASE_URL + 'assets/baked/';
    const res = await fetch(base + 'f6.json');
    if (!res.ok || !(res.headers.get('content-type') || '').includes('json')) return;
    const meta = await res.json();
    const [gltf, lm] = await Promise.all([
      new GLTFLoader().loadAsync(base + meta.model),
      new THREE.TextureLoader().loadAsync(base + meta.lightmap),
    ]);
    lm.flipY = false;
    lm.colorSpace = THREE.SRGBColorSpace;
    lm.channel = 1;
    lm.anisotropy = 4;
    const byName = new Map();
    const walk = (obj) => Object.values(obj).forEach((v) => {
      if (v?.isMaterial) byName.set(v.name, v);
      else if (Array.isArray(v)) v.forEach((m) => m?.isMaterial && byName.set(m.name, m));
    });
    walk(this.M); walk(this.M.D);
    // vitrages et rideaux procéduraux conservés
    const keep = this.shell.children.filter((m) => BAKE_EXCLUDE.has(m.material?.name));
    this.scene.remove(this.shell, this.ceiling);
    const shell = new THREE.Group(), ceil = new THREE.Group();
    keep.forEach((m) => shell.add(m));
    this.bakedMeshes = [];
    const floors = [];
    for (const node of [...gltf.scene.children]) {
      const isCeil = node.name.startsWith('Ceiling');
      node.traverse((o) => {
        if (!o.isMesh) return;
        const std = byName.get(o.material.name.replace(/\.\d+$/, '')) || this.M.paint;
        o.userData.std = std;
        o.userData.baked = new THREE.MeshBasicMaterial({ map: std.map || null, color: std.color.clone(), lightMap: lm, lightMapIntensity: meta.intensity });
        o.castShadow = o.receiveShadow = true;
        this.bakedMeshes.push(o);
        if (!isCeil) floors.push(o);
      });
      (isCeil ? ceil : shell).add(node);
    }
    this.scene.add(shell, ceil);
    this.shell = shell;
    this.ceiling = ceil;
    this.ceiling.visible = this.mode === 'visite';
    this.floorMeshes = floors;
    this.baked = true;
    this.updateBaked();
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
    this.canvas?.remove();
    this.labelsEl?.replaceChildren();
  }

  /** Points de vue de visite, un par pièce. */
  viewpoint(id) {
    const r = this.plan.rooms.find((x) => x.id === id);
    if (!r) return null;
    const custom = {
      sal: { p: [r.x0 + 0.6, r.z0 + 0.7], t: [r.x1 - 0.8, r.z1 - 1.2] },
      sej: { p: [r.x0 + 0.5, r.z1 - 0.5], t: [r.x1 - 0.4, r.z0 + 1.4] },
      cui: { p: [r.x1 - 0.5, r.z0 + 0.6], t: [r.x0 + 0.6, r.z1 - 0.6] },
      ter: { p: [r.x1 - 0.5, r.z0 + 0.7], t: [r.x0 + 0.8, r.z1 - 0.2] },
      ch3: { p: [r.x0 + 2.6, r.z0 + 0.5], t: [r.x0 + 0.4, r.z1 - 0.6] },
      sdb1: { p: [r.x1 - 0.4, r.z1 - 0.35], t: [r.x0 + 0.4, r.z0 + 0.8] },
    }[id];
    if (this.aptId === 'F4' && id === 'cui') return { pos: new THREE.Vector3(r.x1 - 0.6, EYE, r.z1 - 0.45), target: new THREE.Vector3(r.x0 + 0.7, 1.25, r.z0 + 0.6) };
    if (custom) return { pos: new THREE.Vector3(custom.p[0], EYE, custom.p[1]), target: new THREE.Vector3(custom.t[0], 1.25, custom.t[1]) };
    // porte d'accès de la pièce : la caméra se place juste à côté, du côté opposé au pivot du battant
    const onEdge = (d) => (d.dir === 'x'
      ? (Math.abs(d.at - r.z0) < 0.05 || Math.abs(d.at - r.z1) < 0.05) && Math.min(d.from, d.to) >= r.x0 - 0.05 && Math.max(d.from, d.to) <= r.x1 + 0.05
      : (Math.abs(d.at - r.x0) < 0.05 || Math.abs(d.at - r.x1) < 0.05) && Math.min(d.from, d.to) >= r.z0 - 0.05 && Math.max(d.from, d.to) <= r.z1 + 0.05);
    const door = this.plan.doors.find((d) => onEdge(d) && !d.glass);
    const clampX = (x) => THREE.MathUtils.clamp(x, r.x0 + 0.45, r.x1 - 0.45);
    const clampZ = (z) => THREE.MathUtils.clamp(z, r.z0 + 0.45, r.z1 - 0.45);
    let p, t;
    if (door && door.dir === 'x') {
      const inside = Math.abs(door.at - r.z0) < 0.05 ? 1 : -1;
      const a1 = Math.max(door.from, door.to);
      p = [clampX(a1 + 0.35), door.at + inside * 0.55];
      t = [p[0] < r.cx ? r.x1 - 0.4 : r.x0 + 0.4, inside > 0 ? r.z1 - 0.4 : r.z0 + 0.4];
    } else if (door) {
      const inside = Math.abs(door.at - r.x0) < 0.05 ? 1 : -1;
      const a1 = Math.max(door.from, door.to);
      p = [door.at + inside * 0.55, clampZ(a1 + 0.35)];
      t = [inside > 0 ? r.x1 - 0.4 : r.x0 + 0.4, p[1] < r.cz ? r.z1 - 0.4 : r.z0 + 0.4];
    } else {
      p = [r.x0 + 0.6, r.z1 - 0.6];
      t = [r.x1 - 0.5, r.z0 + 0.4];
    }
    return { pos: new THREE.Vector3(p[0], EYE, p[1]), target: new THREE.Vector3(t[0], 1.25, t[1]) };
  }

  setMode(mode, { instant = false, room = 'sal' } = {}) {
    this.mode = mode;
    const visit = mode === 'visite';
    this.ceiling.visible = visit;
    this.orbit.enabled = !visit;
    this.look.enabled = visit;
    this.container.classList.toggle('is-visit', visit);
    this.buildLabels(!visit);
    this.updateBaked();
    if (visit) return this.goToRoom(room, { instant });
    this.camera.fov = 38; this.camera.updateProjectionMatrix();
    const target = new THREE.Vector3(0, 0, -8.4);
    const k = Math.max(1, 1.35 / Math.max(this.camera.aspect, 0.3)); // recul sur écran vertical
    const pos = new THREE.Vector3(-12.5, 17, 9.5).sub(target).multiplyScalar(k).add(target);
    this.orbit.maxDistance = 40 * k;
    if (instant) { this.camera.position.copy(pos); this.orbit.target.copy(target); this.orbit.update(); return; }
    return this.fly(pos, target, () => this.orbit.update());
  }

  goToRoom(id, { instant = false } = {}) {
    const v = this.viewpoint(id);
    if (!v) return;
    this.currentRoom = id;
    this.adaptExposure();
    this.camera.fov = 62; this.camera.updateProjectionMatrix();
    const q1 = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(v.pos, v.target, new THREE.Vector3(0, 1, 0)));
    if (instant) { this.camera.position.copy(v.pos); this.camera.quaternion.copy(q1); this.look.setFromCamera(); this.photo?.cameraMoved(); return; }
    const p0 = this.camera.position.clone(), q0 = this.camera.quaternion.clone();
    return tween(1200, (t) => {
      this.camera.position.lerpVectors(p0, v.pos, t);
      this.camera.quaternion.slerpQuaternions(q0, q1, t);
    }, () => { this.look.setFromCamera(); this.photo?.cameraMoved(); });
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

  onKey(e) {
    if (this.mode !== 'visite') return;
    const k = e.key.toLowerCase();
    const turn = { arrowleft: 1, q: 1, a: 1, arrowright: -1, d: -1 }[k];
    const move = { arrowup: 1, z: 1, w: 1, arrowdown: -1, s: -1 }[k];
    if (!turn && !move) return;
    e.preventDefault();
    if (turn) { this.look.yaw += turn * 0.09; this.look.apply(); }
    if (move) {
      const step = 0.35 * move;
      const p = this.camera.position;
      p.x = THREE.MathUtils.clamp(p.x - Math.sin(this.look.yaw) * step, -7.05, 7.05);
      p.z = THREE.MathUtils.clamp(p.z - Math.cos(this.look.yaw) * step, -16.45, -0.25);
      this.photo?.cameraMoved();
    }
  }

  walkTo(e) {
    if (this.mode !== 'visite') return;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, this.camera);
    const hit = ray.intersectObjects(this.floorMeshes, false).find((h) => h.face && h.face.normal.y > 0.9 && h.point.y < 0.05);
    if (!hit) return;
    const target = new THREE.Vector3(hit.point.x, EYE, hit.point.z);
    const p0 = this.camera.position.clone();
    tween(900, (t) => this.camera.position.lerpVectors(p0, target, t), () => this.photo?.cameraMoved());
  }

  buildLabels(show) {
    if (!this.labelsEl) return;
    this.labelsEl.replaceChildren();
    this.labels = [];
    if (!show) return;
    for (const r of this.plan.rooms) {
      if (r.type === 'circ') continue;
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
      if (this.orbit.enabled) this.orbit.update();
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
