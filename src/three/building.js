// Modélisation procédurale de la Résidence Trait d'Union (R+7 + sous-sol + mezzanine)
// d'après la coupe A-A, les plans d'étages et les rendus de façade.
import * as THREE from 'three';
import { pbr, addBox, mergeByMaterial, textTexture, placeModel } from './common.js';
import { LEVELS, PLANS } from './apartment-data.js';
import { detailMaterials, acUnit, downpipe, dish, streetLife } from './details.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const X0 = -7.4, X1 = 7.4;
const LOGGIA_X = -2.65;   // limite baie gauche (loggias bardées bois)
const GREY_X = 2.37;      // limite enduit beige / bardage gris
const TOWER_X = 3.4;      // cage d'escalier émergente (côté droit)
const T = 0.3;            // épaisseur des murs de façade
const SLAB = 0.25;

/* ------------------------------------------------------------------ */
/* Matériaux                                                           */
/* ------------------------------------------------------------------ */
/** Grain d'enduit : variations douces de teinte (taches, coulures légères) sur 3 m. */
let grainTex = null;
function plasterGrain() {
  if (grainTex) return grainTex;
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#f4f4f4';
  ctx.fillRect(0, 0, 512, 512);
  const r = mulberry32(9);
  for (let i = 0; i < 260; i++) {
    const x = r() * 512, y = r() * 512, rad = 20 + r() * 90, v = 225 + Math.floor(r() * 30);
    const g = ctx.createRadialGradient(x, y, 0, x, y, rad);
    g.addColorStop(0, `rgba(${v},${v},${v},0.35)`);
    g.addColorStop(1, `rgba(${v},${v},${v},0)`);
    ctx.fillStyle = g;
    for (const [dx, dy] of [[0, 0], [512, 0], [-512, 0], [0, 512], [0, -512]]) { ctx.save(); ctx.translate(dx, dy); ctx.fillRect(x - rad, y - rad, rad * 2, rad * 2); ctx.restore(); }
  }
  const img = ctx.getImageData(0, 0, 512, 512);
  for (let i = 0; i < img.data.length; i += 4) { const n = (r() - 0.5) * 14; img.data[i] += n; img.data[i + 1] += n; img.data[i + 2] += n; }
  ctx.putImageData(img, 0, 0);
  grainTex = new THREE.CanvasTexture(c);
  grainTex.colorSpace = THREE.SRGBColorSpace;
  grainTex.wrapS = grainTex.wrapT = THREE.RepeatWrapping;
  grainTex.repeat.set(1 / 3, 1 / 3);
  grainTex.anisotropy = 8;
  return grainTex;
}

export function createMaterials() {
  const plaster = (color, ns = 0.55) => {
    const m = pbr('beige_wall_001', { maps: ['nor', 'rough'], color, tile: 1.6, normalScale: ns });
    m.map = plasterGrain();
    return m;
  };
  const massing = new THREE.MeshStandardMaterial({ color: 0xd8d6d1, roughness: 0.95 });
  const M = {
    white: plaster(0xf1f0ec),
    beige: plaster(0xe3c891, 0.7),
    party: plaster(0xe4ddd1),
    siding: pbr('exterior_wall_cladding', { maps: ['nor', 'rough'], tile: 0.9, color: 0x9da3a8 }),
    wood: pbr('dark_wooden_planks', { tile: 2.0, color: 0xc88f6c, roughness: 0.85 }),
    frame: new THREE.MeshStandardMaterial({ color: 0x3a2e28, metalness: 0.55, roughness: 0.38 }),
    glass: new THREE.MeshPhysicalMaterial({ color: 0xe9f1f1, metalness: 0, roughness: 0.02, transmission: 1, thickness: 0.008, ior: 1.52, specularIntensity: 1, envMapIntensity: 1.5 }),
    railGlass: new THREE.MeshPhysicalMaterial({ color: 0xdfeceb, metalness: 0, roughness: 0.03, transmission: 1, thickness: 0.012, ior: 1.52, envMapIntensity: 1.4 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xc2c6c9, metalness: 1, roughness: 0.25 }),
    darkSteel: new THREE.MeshStandardMaterial({ color: 0x2f3133, metalness: 0.7, roughness: 0.4 }),
    shutter: pbr('painted_metal_shutter', { tile: 1.3, color: 0xd4d8db, metalness: 0.45 }),
    sill: new THREE.MeshStandardMaterial({ color: 0xebe8e1, roughness: 0.55 }),
    slab: plaster(0xeceae5, 0.3),
    deck: pbr('marble_01', { tile: 1.8, color: 0xd6d2cb }),
    floorFinish: pbr('marble_01', { tile: 1.6, color: 0xf2eee8 }),
    parking: pbr('asphalt_02', { tile: 5, color: 0xb9bbbd }),
    interiorDark: new THREE.MeshStandardMaterial({ color: 0x2a2521, roughness: 1 }),
    interiorShop: new THREE.MeshStandardMaterial({ color: 0x6b655d, roughness: 1 }),
    interiorLit: new THREE.MeshStandardMaterial({ color: 0xd8cdbd, emissive: 0xffc58c, emissiveIntensity: 0, roughness: 0.95 }),
    shopLit: new THREE.MeshStandardMaterial({ color: 0xe9e6df, emissive: 0xfff0dc, emissiveIntensity: 0, roughness: 0.95 }),
    roomWalls: [0xe9e2d6, 0xd9d2c5, 0xe4ddd0, 0xcfc6b6, 0xdcd6cc].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.95 })),
    roomSideLit: new THREE.MeshStandardMaterial({ color: 0xe0d6c6, emissive: 0xffc58c, emissiveIntensity: 0, roughness: 0.95 }),
    roomCeil: new THREE.MeshStandardMaterial({ color: 0xf0eeea, roughness: 0.95 }),
    roomCeilLit: new THREE.MeshStandardMaterial({ color: 0xf0eeea, emissive: 0xffe0b8, emissiveIntensity: 0, roughness: 0.95 }),
    roomFloor: pbr('wood_floor', { tile: 1.8, color: 0xd9c4ae }),
    roomFurn: [0x6b5a4c, 0xb9ad9c, 0x4e5257, 0x8c7663].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.85 })),
    curtainExt: new THREE.MeshStandardMaterial({ color: 0xf1ece2, roughness: 1 }),
    curtainLit: new THREE.MeshStandardMaterial({ color: 0xf1ece2, emissive: 0xffcf9a, emissiveIntensity: 0, roughness: 1 }),
    partition: new THREE.MeshStandardMaterial({ color: 0xf5f3ef, roughness: 0.92 }),
    core: new THREE.MeshStandardMaterial({ color: 0xc9c6c0, roughness: 0.9 }),
    door: pbr('dark_wooden_planks', { tile: 1.2, color: 0xa66f55 }),
    downlight: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff0d2, emissiveIntensity: 0.4 }),
    sidewalk: pbr('patterned_paving', { maps: ['nor'], tile: 1.4, color: 0xe9e7e2, roughness: 0.9, normalScale: 0.6 }),
    curb: new THREE.MeshStandardMaterial({ color: 0xdedcd7, roughness: 0.85 }),
    asphalt: pbr('asphalt_02', { maps: ['nor'], tile: 6, color: 0xc9c7c2, roughness: 0.92, normalScale: 0.4 }),
    ground: new THREE.MeshStandardMaterial({ color: 0xd9d7d2, roughness: 0.97 }),
    marking: new THREE.MeshStandardMaterial({ color: 0xf7f6f3, roughness: 0.8 }),
    massing,
    road: new THREE.MeshStandardMaterial({ color: 0xc6c4bf, roughness: 0.95 }),
    massEdge: new THREE.LineBasicMaterial({ color: 0xa9a59d, transparent: true, opacity: 0.6 }),
    tank: new THREE.MeshStandardMaterial({ color: 0xe8e8e6, roughness: 0.5, metalness: 0.1 }),
    neighbour: [massing, massing, massing, massing], // contexte en maquette blanche
    neighbourWin: new THREE.MeshStandardMaterial({ color: 0x4a5056, metalness: 0.6, roughness: 0.2 }),
    neighbourWinLit: new THREE.MeshStandardMaterial({ color: 0x4a5056, emissive: 0xffc995, emissiveIntensity: 0, metalness: 0.4, roughness: 0.3 }),
  };
  const sign = textTexture('COMMERCE', { w: 1024, h: 160, font: '600 104px Archivo, Arial, sans-serif', color: '#ecd9b3' });
  M.sign = new THREE.MeshStandardMaterial({ map: sign, transparent: true, emissive: 0xffe2b0, emissiveMap: sign, emissiveIntensity: 0, roughness: 0.4, metalness: 0.6 });
  // les pièces vues à travers les vitres reçoivent peu de lumière du ciel (pas d'occlusion en temps réel)
  for (const m of [...M.roomWalls, ...M.roomFurn, M.roomSideLit, M.roomCeil, M.roomCeilLit, M.roomFloor, M.curtainExt, M.curtainLit, M.interiorLit, M.shopLit]) {
    m.envMapIntensity = 0.22;
    m.color.multiplyScalar(0.8);
  }
  M.D = detailMaterials();
  return M;
}

/* ------------------------------------------------------------------ */
/* Primitives : mur percé, fenêtre, garde-corps                         */
/* ------------------------------------------------------------------ */
/**
 * Mur plan. dir 'x' : mur dans le plan z = at (s'étend le long de x) ;
 * dir 'z' : mur dans le plan x = at. Le mur va de `at` vers `at - out*thick`.
 * holes : [{a0,a1,b0,b1}] (a = position le long du mur, b = altitude).
 */
export function wall(g, mat, { dir, at, out = 1, thick = T, a0, a1, y0, y1, holes = [] }) {
  const pts = [a0, a1];
  for (const h of holes) if (h.a1 > a0 && h.a0 < a1) pts.push(Math.max(a0, h.a0), Math.min(a1, h.a1));
  const xs = [...new Set(pts.map((v) => +v.toFixed(4)))].sort((p, q) => p - q);
  const seg = (s, e, b0, b1) => (dir === 'x'
    ? addBox(g, mat, s, b0, at, e, b1, at - out * thick)
    : addBox(g, mat, at, b0, s, at - out * thick, b1, e));
  for (let i = 0; i < xs.length - 1; i++) {
    const s = xs[i], e = xs[i + 1];
    if (e - s < 1e-3) continue;
    const mid = (s + e) / 2;
    const cov = holes.filter((h) => h.a0 < mid && h.a1 > mid).sort((p, q) => p.b0 - q.b0);
    let cur = y0;
    for (const h of cov) {
      if (h.b0 > cur + 1e-3) seg(s, e, cur, Math.min(h.b0, y1));
      cur = Math.max(cur, h.b1);
    }
    if (cur < y1 - 1e-3) seg(s, e, cur, y1);
  }
}

/** Boîte exprimée dans le repère d'un mur (a le long, b altitude, d profondeur depuis la face extérieure). */
export function wbox(g, mat, dir, at, out, a0, a1, b0, b1, d0, d1, opt) {
  return dir === 'x'
    ? addBox(g, mat, a0, b0, at - out * d0, a1, b1, at - out * d1, opt)
    : addBox(g, mat, at - out * d0, b0, a0, at - out * d1, b1, a1, opt);
}

let rng = mulberry32(11);
let CUR = null; // plancher / plafond du niveau en cours (pièces derrière les fenêtres)
function mulberry32(a) {
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** Menuiserie : cadre, meneaux, vitrage, appui, et fond intérieur (éclairable la nuit). */
export function windowAt(g, bp, M, { dir, at, out, a0, a1, b0, b1, panes = 2, inset = 0.15, shop = false, sill = true, room = null }) {
  const fw = 0.055, d0 = inset, d1 = inset + 0.07;
  const F = M.frame;
  wbox(g, F, dir, at, out, a0, a1, b0, b0 + fw, d0, d1);
  wbox(g, F, dir, at, out, a0, a1, b1 - fw, b1, d0, d1);
  wbox(g, F, dir, at, out, a0, a0 + fw, b0, b1, d0, d1);
  wbox(g, F, dir, at, out, a1 - fw, a1, b0, b1, d0, d1);
  for (let k = 1; k < panes; k++) {
    const m = a0 + ((a1 - a0) * k) / panes;
    wbox(g, F, dir, at, out, m - fw / 2, m + fw / 2, b0, b1, d0, d1);
  }
  wbox(g, M.glass, dir, at, out, a0 + fw, a1 - fw, b0 + fw, b1 - fw, d0 + 0.03, d0 + 0.04, { cast: false });
  if (sill) wbox(g, M.sill, dir, at, out, a0 - 0.04, a1 + 0.04, b0 - 0.05, b0, -0.05, d0 + 0.02);
  if (bp) {
    // pièce simulée derrière la vitre : murs, sol, plafond, rideaux, mobilier en silhouette
    const T0 = bp.rooms, o = { cast: false };
    const lit = rng() < (shop ? 0.75 : 0.55);
    const f = room?.floor ?? CUR?.floor ?? b0 - 0.9, c = room?.ceil ?? CUR?.ceil ?? b1 + 0.35, D = room?.depth ?? (shop ? 3.4 : 2.6);
    const w0 = a0 - 0.6, w1 = a1 + 0.6, d0 = T + 0.02;
    const pick = (arr) => arr[Math.floor(rng() * arr.length)];
    const back = lit ? (shop ? M.shopLit : M.interiorLit) : pick(M.roomWalls);
    const side = lit ? M.roomSideLit : pick(M.roomWalls);
    wbox(T0, back, dir, at, out, w0, w1, f, c, D, D + 0.02, o);
    wbox(T0, side, dir, at, out, w0 - 0.02, w0, f, c, d0, D, o);
    wbox(T0, side, dir, at, out, w1, w1 + 0.02, f, c, d0, D, o);
    wbox(T0, M.roomFloor, dir, at, out, w0, w1, f - 0.02, f, d0, D, o);
    wbox(T0, lit ? M.roomCeilLit : M.roomCeil, dir, at, out, w0, w1, c, c + 0.02, d0, D, o);
    if (!shop && rng() < 0.6) {
      const cw = (a1 - a0) * (0.22 + rng() * 0.25);
      const [s0, s1] = rng() < 0.5 ? [a0 + 0.05, a0 + 0.05 + cw] : [a1 - 0.05 - cw, a1 - 0.05];
      wbox(T0, lit ? M.curtainLit : M.curtainExt, dir, at, out, s0, s1, b0 + 0.02, b1 - 0.04, inset + 0.16, inset + 0.18, o);
    }
    if (rng() < 0.55) {
      const fx = w0 + 0.3 + rng() * Math.max(0.1, w1 - w0 - 2.2);
      const tall = rng() < 0.4;
      wbox(T0, pick(M.roomFurn), dir, at, out, fx, fx + (tall ? 0.9 : 1.8), f, f + (tall ? 1.9 : 0.8), D - (tall ? 0.6 : 0.9), D - 0.02, o);
    }
  }
}

export function railing(g, M, { dir, at, out = 1, a0, a1, y }) {
  const d = 0.06;
  wbox(g, M.railGlass, dir, at, out, a0, a1, y + 0.06, y + 1.0, d, d + 0.02, { cast: false });
  wbox(g, M.steel, dir, at, out, a0, a1, y + 1.0, y + 1.05, d - 0.02, d + 0.04);
  wbox(g, M.darkSteel, dir, at, out, a0, a1, y, y + 0.08, d - 0.03, d + 0.05);
}

function metalRail(g, M, { dir, at, out = 1, a0, a1, y, h = 0.95 }) {
  wbox(g, M.darkSteel, dir, at, out, a0, a1, y + h - 0.04, y + h, -0.02, 0.03);
  wbox(g, M.darkSteel, dir, at, out, a0, a1, y + h * 0.5 - 0.015, y + h * 0.5 + 0.015, -0.01, 0.02);
  wbox(g, M.darkSteel, dir, at, out, a0, a1, y + h * 0.25 - 0.015, y + h * 0.25 + 0.015, -0.01, 0.02);
  const n = Math.max(2, Math.round((a1 - a0) / 1.4));
  for (let i = 0; i <= n; i++) {
    const a = a0 + ((a1 - a0) * i) / n;
    wbox(g, M.darkSteel, dir, at, out, a - 0.025, a + 0.025, y, y + h, -0.02, 0.03);
  }
}

/* ------------------------------------------------------------------ */
/* Cloisons intérieures (vue éclatée)                                  */
/* ------------------------------------------------------------------ */
export function buildPartitions(plan, M, y, h, { withExterior = false, thick = 0.12 } = {}) {
  const g = new THREE.Group();
  const top = y + h - SLAB;
  for (const s of plan.segments) {
    if (s.exterior && !withExterior) continue;
    const a0 = Math.min(s.from, s.to), a1 = Math.max(s.from, s.to);
    wall(g, M.partition, { dir: s.dir, at: s.at + thick / 2, out: 1, thick, a0: a0 - thick / 2, a1: a1 + thick / 2, y0: y, y1: top });
  }
  for (const c of plan.core) {
    addBox(g, M.core, c.x0, y, c.z0, c.x1, top, c.z1);
  }
  return mergeByMaterial(g);
}

/* ------------------------------------------------------------------ */
/* Construction des niveaux                                            */
/* ------------------------------------------------------------------ */
export function buildBuilding(M) {
  rng = mulberry32(11);
  const root = new THREE.Group();
  root.name = 'residence';
  const levels = {};
  const lights = []; // ancres pour les éclairages nocturnes
  const deferred = {}; // objets à rattacher au niveau supérieur

  LEVELS.forEach((L, i) => {
    const g = new THREE.Group();
    g.name = L.id;
    g.userData.level = L;
    const bp = { rooms: new THREE.Group() };
    const next = LEVELS[i + 1];
    buildLevel(g, bp, M, L, next, lights, deferred);
    // fonds de fenêtres : regroupés et fusionnés à part (masqués en vue éclatée)
    const plates = new THREE.Group();
    plates.name = 'plates';
    mergeByMaterial(bp.rooms);
    bp.rooms.children.forEach((m) => { m.castShadow = false; });
    plates.add(bp.rooms);
    plates.userData.keep = true;
    mergeByMaterial(g);
    g.add(plates);
    g.userData.plates = plates;
    levels[L.id] = g;
    root.add(g);
  });
  for (const [id, objs] of Object.entries(deferred)) {
    if (levels[id]) objs.forEach((o) => levels[id].add(o));
  }
  return { root, levels, lights };
}

function buildLevel(g, bp, M, L, next, lights, deferred) {
  const y0 = L.y, y1 = L.y + L.h, D = L.depth;
  const kind = L.kind;
  CUR = { floor: y0, ceil: y1 - SLAB };

  /* ----- dalle (plancher de ce niveau) ----- */
  if (L.id !== 'toit') {
    addBox(g, M.slab, X0 + T, y0 - SLAB, -D + T, X1 - T, y0, -T);
    addBox(g, kind === 'parking' ? M.parking : M.floorFinish, X0 + T, y0, -D + T, X1 - T, y0 + 0.015, -T, { cast: false });
  }

  /* ----- murs mitoyens ----- */
  const frontRecess = kind === 'F6' ? PLANS.F6.rooms.find((r) => r.id === 'ter').z0 * -1
    : kind === 'F4' ? 0.69 : 0;
  if (L.id !== 'toit') {
    const zFrontL = frontRecess > 0 ? 0 : -T;
    wall(g, M.party, { dir: 'z', at: X0, out: -1, a0: -D + T, a1: zFrontL, y0, y1 });
    wall(g, M.party, { dir: 'z', at: X1, out: 1, a0: -D + T, a1: -T, y0, y1 });
  }

  switch (L.id) {
    case 'ss': return buildBasement(g, M, L);
    case 'rdc': return buildGround(g, bp, M, L, lights);
    case 'mez': return buildMezzanine(g, bp, M, L);
    case 'e1': case 'e2': return buildShopFloor(g, bp, M, L);
    case 'toit': return buildRoof(g, M, L);
    default: return buildApartmentFloor(g, bp, M, L, frontRecess, lights, deferred, next);
  }
}

/* ----- Sous-sol : parking ----- */
function buildBasement(g, M, L) {
  const { y, h, depth: D } = L;
  wall(g, M.core, { dir: 'x', at: 0, out: 1, a0: X0, a1: X1, y0: y, y1: y + h });
  wall(g, M.core, { dir: 'x', at: -D, out: -1, a0: X0, a1: X1, y0: y, y1: y + h });
  for (const x of [-3.0, 2.0]) for (const z of [-5.5, -10.8, -16.1]) addBox(g, M.core, x - 0.2, y, z - 0.2, x + 0.2, y + h - SLAB, z + 0.2);
  for (let i = 0; i < 6; i++) {
    const x = -6.9 + i * 2.5;
    addBox(g, M.marking, x, y + 0.016, -10.4, x + 0.08, y + 0.02, -5.4, { cast: false });
    addBox(g, M.marking, x, y + 0.016, -20.5, x + 0.08, y + 0.02, -15.5, { cast: false });
  }
  for (const c of PLANS.F6.core) addBox(g, M.core, c.x0, y, c.z0, c.x1, y + h - SLAB, c.z1);
}

/* ----- Rez-de-chaussée : commerces ----- */
function buildGround(g, bp, M, L, lights) {
  const { y, h, depth: D } = L;
  const openings = [
    { a0: -6.34, a1: -3.88, b0: 0, b1: 2.6, type: 'shutter' },
    { a0: -1.6, a1: 0.98, b0: 0, b1: 2.6, type: 'storefront' },
    { a0: 2.15, a1: 3.05, b0: 0, b1: 2.45, type: 'door' },
    { a0: 3.68, a1: 6.26, b0: 0, b1: 2.6, type: 'shutter' },
  ];
  wall(g, M.white, { dir: 'x', at: 0, out: 1, a0: X0, a1: X1, y0: y, y1: y + h, holes: openings });
  for (const o of openings) {
    if (o.type === 'shutter') {
      wbox(g, M.shutter, 'x', 0, 1, o.a0, o.a1, o.b0, o.b1, 0.16, 0.2);
      wbox(g, M.darkSteel, 'x', 0, 1, o.a0, o.a1, o.b1 - 0.22, o.b1, 0.08, 0.16); // coffre
    } else if (o.type === 'storefront') {
      wbox(g, M.darkSteel, 'x', 0, 1, o.a0, o.a1, o.b1 - 0.22, o.b1, 0.08, 0.16); // coffre du rideau relevé
      windowAt(g, bp, M, { dir: 'x', at: 0, out: 1, a0: o.a0, a1: o.a1, b0: o.b0 + 0.05, b1: o.b1 - 0.22, panes: 3, inset: 0.18, shop: true, sill: false, room: { floor: 0.02, ceil: 3.3, depth: 6 } });
    } else {
      wbox(g, M.door, 'x', 0, 1, o.a0, o.a1, o.b0, o.b1, 0.14, 0.2);
      wbox(g, M.steel, 'x', 0, 1, o.a1 - 0.18, o.a1 - 0.14, 0.7, 1.9, 0.08, 0.14); // poignée barre
      wbox(g, M.glass, 'x', 0, 1, o.a0 + 0.15, o.a0 + 0.3, 0.4, 2.1, 0.13, 0.14, { cast: false });
      addBox(g, M.sill, o.a0 - 0.1, 0, 0, o.a1 + 0.1, 0.16, 0.45); // marche
    }
  }
  // bandeau enseigne bois + lettrage
  wbox(g, M.wood, 'x', 0, 1, -6.98, 1.33, 2.72, 3.22, -0.1, 0);
  for (const cx of [-5.11, -0.31]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.375), M.sign);
    p.position.set(cx, 2.97, 0.105);
    p.userData.keep = true;
    g.add(p);
  }
  lights.push({ type: 'sign', pos: new THREE.Vector3(-2.8, 3.6, 1.2) });
  lights.push({ type: 'entry', pos: new THREE.Vector3(2.6, 2.7, 0.5) });
  // façade arrière (sur cour)
  wall(g, M.white, { dir: 'x', at: -D, out: -1, a0: X0, a1: X1, y0: y, y1: y + h });
  for (const c of PLANS.F6.core) addBox(g, M.core, c.x0, y, c.z0, c.x1, y + h - SLAB, c.z1);
}

/* ----- Mezzanine ----- */
function buildMezzanine(g, bp, M, L) {
  const { y, h, depth: D } = L;
  const wins = [[-6.4, -3.9], [-1.6, 0.98], [2.9, 5.4]].map(([a0, a1]) => ({ a0, a1, b0: y + 0.62, b1: y + 1.62 }));
  wall(g, M.white, { dir: 'x', at: 0, out: 1, a0: X0, a1: X1, y0: y, y1: y + h, holes: wins });
  wins.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: 0, out: 1, ...w, panes: 2, shop: true }));
  const back = [[-6.0, -4.4], [-1.6, 0.0], [1.8, 3.4]].map(([a0, a1]) => ({ a0, a1, b0: y + 0.6, b1: y + 1.8 }));
  wall(g, M.white, { dir: 'x', at: -D, out: -1, a0: X0, a1: X1, y0: y, y1: y + h, holes: back });
  back.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...w, panes: 2, shop: true }));
  // terrasse sur cour à +3,60 (toiture du RDC arrière)
  const zb = -21.08;
  addBox(g, M.slab, X0 + T, y - SLAB, zb + T, X1 - T, y, -D);
  addBox(g, M.deck, X0 + T, y, zb + T, X1 - T, y + 0.03, -D, { cast: false });
  wall(g, M.white, { dir: 'x', at: zb, out: -1, a0: X0, a1: X1, y0: y - SLAB, y1: y + 1.1 });
  wall(g, M.party, { dir: 'z', at: X0, out: -1, a0: zb + T, a1: -D, y0: y - SLAB, y1: y + 1.1 });
  wall(g, M.party, { dir: 'z', at: X1, out: 1, a0: zb + T, a1: -D, y0: y - SLAB, y1: y + 1.1 });
  addBox(g, M.sill, X0, y + 1.1, zb, X1, y + 1.16, zb + T);
  // jardinière
  addBox(g, M.white, 4.6, y, zb + T, X1 - T, y + 0.7, zb + T + 2.6);
  placeModel(g, 'planter_box_01', -5.6, y, zb + 0.9, 0, 1.4).catch(() => {});
  for (const c of PLANS.F6.core) addBox(g, M.core, c.x0, y, c.z0, c.x1, y + h - SLAB, c.z1);
}

/* ----- 1er et 2e étages : plateaux commerciaux encadrés de bois ----- */
function buildShopFloor(g, bp, M, L) {
  const { y, h, depth: D } = L;
  const wins = [[-6.86, -4.11], [-1.7, 1.05], [3.12, 5.89]].map(([a0, a1]) => ({ a0, a1, b0: y + 0.35, b1: y + 2.65 }));
  wall(g, M.white, { dir: 'x', at: 0, out: 1, a0: X0, a1: X1, y0: y, y1: y + h, holes: wins });
  wins.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: 0, out: 1, ...w, panes: 2, shop: true }));
  // cadre bois en saillie
  wbox(g, M.wood, 'x', 0, 1, X0, X0 + 0.45, y, y + h, -0.14, 0);
  wbox(g, M.wood, 'x', 0, 1, X1 - 0.5, X1, y, y + h, -0.14, 0);
  if (L.id === 'e1') wbox(g, M.wood, 'x', 0, 1, X0, X1, y - 0.12, y + 0.18, -0.14, 0);
  if (L.id === 'e2') wbox(g, M.wood, 'x', 0, 1, X0, X1, y + h - 0.5, y + h, -0.14, 0);
  // arrière : enduit beige, loggia à gauche
  const back = [[-1.2, 0.8], [3.0, 4.8]].map(([a0, a1]) => ({ a0, a1, b0: y + 0.9, b1: y + 2.4 }));
  const logg = { a0: -6.9, a1: -3.6, b0: y, b1: y + 2.5 };
  wall(g, M.beige, { dir: 'x', at: -D, out: -1, a0: X0, a1: X1, y0: y, y1: y + h, holes: [...back, logg] });
  back.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...w, panes: 2 }));
  windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...logg, panes: 3, sill: false, inset: 0.15 });
  wbox(g, M.wood, 'x', -D, -1, X0, X0 + 0.4, y, y + h, -0.12, 0);
  if (L.id === 'e2') wbox(g, M.wood, 'x', -D, -1, X0, X1, y + h - 0.45, y + h, -0.12, 0);
  for (const c of PLANS.F6.core) addBox(g, M.core, c.x0, y, c.z0, c.x1, y + h - SLAB, c.z1);
}

/* ----- Étages d'habitation (F6 aux 3e-4e, F4 aux 5e-7e) ----- */
function buildApartmentFloor(g, bp, M, L, recess, lights, deferred, next) {
  const { y, h, depth: D, kind } = L;
  const plan = PLANS[kind];
  const top = y + h;
  const winH = (w) => ({ b0: y + (w.sill ?? 0.95), b1: y + (w.top ?? 2.35) });

  // Façade sur rue : enduit beige (centre) et bardage gris (droite)
  const front = plan.windows.filter((w) => w.dir === 'x' && Math.abs(w.at) < 1e-3)
    .map((w) => ({ a0: w.from, a1: w.to, ...winH({ sill: 0.9, top: 2.75 }) }));
  wall(g, M.beige, { dir: 'x', at: 0, out: 1, a0: LOGGIA_X, a1: GREY_X, y0: y, y1: top, holes: front });
  wall(g, M.siding, { dir: 'x', at: 0.03, out: 1, thick: T + 0.03, a0: GREY_X, a1: X1, y0: y, y1: top, holes: front });
  front.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: 0, out: 1, ...w, panes: 3 }));

  // Loggia / terrasse en baie gauche (bardage bois)
  const zr = -recess;
  addBox(g, M.slab, X0 + T, y - SLAB, -T, LOGGIA_X, y, 0);
  addBox(g, M.deck, X0 + T, y, zr, LOGGIA_X, y + 0.03, 0, { cast: false });
  wbox(g, M.wood, 'x', 0, 1, X0, LOGGIA_X, y - SLAB - 0.05, y + 0.05, -0.04, 0.01); // nez de dalle bois
  // fond de loggia (cuisine/hall en F6, cuisine en F4)
  const backWins = plan.windows.filter((w) => w.dir === 'x' && Math.abs(w.at - zr) < 0.05)
    .map((w) => ({ a0: w.from, a1: w.to, ...winH(w) }));
  wall(g, M.white, { dir: 'x', at: zr, out: 1, thick: 0.25, a0: X0 + T, a1: LOGGIA_X, y0: y, y1: top, holes: backWins });
  backWins.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: zr, out: 1, ...w, panes: 2, sill: w.b0 > y + 0.1 }));
  // joue droite de la loggia (porte-fenêtre du hall en F6)
  const sideDoors = plan.doors.filter((d) => d.glass).map((d) => ({ a0: Math.min(d.from, d.to), a1: Math.max(d.from, d.to), b0: y, b1: y + 2.3 }));
  wall(g, M.wood, { dir: 'z', at: LOGGIA_X, out: -1, thick: 0.25, a0: zr, a1: -T, y0: y, y1: top, holes: sideDoors });
  sideDoors.forEach((d) => windowAt(g, bp, M, { dir: 'z', at: LOGGIA_X, out: -1, ...d, panes: 2, sill: false }));
  // habillage bois du mitoyen côté loggia
  addBox(g, M.wood, X0 + T, y, zr, X0 + T + 0.04, top, 0);
  // garde-corps vitré
  railing(g, M, { dir: 'x', at: 0, out: 1, a0: X0 + T + 0.04, a1: LOGGIA_X, y });
  // lames brise-vue en F4 (alternance des étages)
  if (kind === 'F4') {
    const odd = ['e5', 'e7'].includes(L.id);
    const [s0, s1] = odd ? [LOGGIA_X - 1.15, LOGGIA_X] : [X0 + T + 0.04, X0 + T + 1.1];
    for (let k = 0; k < 18; k++) {
      const yy = y + 0.12 + k * ((h - SLAB - 0.2) / 18);
      addBox(g, M.darkSteel, s0, yy, -0.12, s1, yy + 0.05, -0.02);
    }
  }
  // spots encastrés au plafond (rattachés à la dalle supérieure)
  const spots = [];
  const nx = kind === 'F6' ? 2 : 2, nz = kind === 'F6' ? 3 : 1;
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
    const x = X0 + T + ((LOGGIA_X - X0 - T) * (i + 0.5)) / nx;
    const z = zr + ((0 - zr) * (j + 0.5)) / nz;
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.01, 20), M.downlight);
    disc.position.set(x, top - SLAB - 0.006, z);
    disc.userData.keep = true;
    spots.push(disc);
  }
  if (next) (deferred[next.id] ||= []).push(...spots);
  lights.push({ type: 'loggia', pos: new THREE.Vector3((X0 + LOGGIA_X) / 2, top - SLAB - 0.4, zr / 2) });

  // loggias habitées
  const D2 = M.D;
  if (L.id === 'e3') placeModel(g, 'outdoor_table_chair_set_01', (X0 + LOGGIA_X) / 2, y + 0.03, zr / 2, 25, 1).catch(() => {});
  if (L.id === 'e3' || L.id === 'e4') placeModel(g, 'potted_plant_04', X0 + T + 0.5, y + 0.03, -0.55, 0, 1.6).catch(() => {});
  if (L.id === 'e4') placeModel(g, 'potted_plant_04', LOGGIA_X - 0.6, y + 0.03, -0.5, 40, 1.3).catch(() => {});
  if (L.id === 'e6' || L.id === 'e7') placeModel(g, 'potted_plant_04', LOGGIA_X - 0.45, y + 0.03, -0.35, 0, 1.0).catch(() => {});
  if (L.id === 'e6') { const u = acUnit(D2, 1); u.position.set(X0 + T + 0.55, y + 0.06, zr + 0.2); g.add(u); }

  // Façade arrière
  if (kind === 'F6') {
    const bw = plan.windows.filter((w) => w.dir === 'x' && Math.abs(w.at + D) < 0.05).map((w) => ({ a0: w.from, a1: w.to, ...winH(w) }));
    wall(g, M.siding, { dir: 'x', at: -D - 0.03, out: -1, thick: T + 0.03, a0: X0, a1: X1, y0: y, y1: top, holes: bw });
    bw.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...w, panes: 2 }));
    bw.forEach((w, k) => { if ((k + (L.id === 'e4' ? 1 : 0)) % 2 === 0) { const u = acUnit(D2, -1); u.position.set(w.a1 + 0.65, y + 1.5, -D - 0.32); g.add(u); } });
    g.add(downpipe(D2, X0 + 0.25, -D - 0.12, y, top), downpipe(D2, X1 - 0.25, -D - 0.12, y, top));
  } else {
    const bw = plan.windows.filter((w) => w.dir === 'x' && Math.abs(w.at + D) < 0.05).map((w) => ({ a0: w.from, a1: w.to, ...winH(w) }));
    const beigeW = bw.filter((w) => w.a1 <= TOWER_X), towerW = bw.filter((w) => w.a0 >= TOWER_X);
    wall(g, M.beige, { dir: 'x', at: -D, out: -1, a0: X0, a1: TOWER_X, y0: y, y1: top, holes: beigeW });
    const tw = [{ a0: 4.3, a1: 4.95, b0: y + 1.3, b1: y + 2.1 }, ...towerW.map((w) => ({ ...w, a0: 6.0, a1: 6.65, b0: y + 1.3, b1: y + 2.1 }))];
    wall(g, M.white, { dir: 'x', at: -D, out: -1, a0: TOWER_X, a1: X1, y0: y, y1: top, holes: tw });
    beigeW.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...w, panes: 2 }));
    tw.forEach((w) => windowAt(g, bp, M, { dir: 'x', at: -D, out: -1, ...w, panes: 1 }));
    wbox(g, M.wood, 'x', -D, -1, X0, X0 + 0.4, y, top, -0.12, 0);
    wbox(g, M.wood, 'x', -D, -1, TOWER_X - 0.4, TOWER_X, y, top, -0.12, 0);
    if (L.id !== 'e7') { const u = acUnit(D2, -1); u.position.set((beigeW[L.id === 'e5' ? 0 : 1]?.a1 ?? -3) + 0.7, y + 1.5, -D - 0.32); g.add(u); }
    g.add(downpipe(D2, X0 + 0.55, -D - 0.12, y, top));
  }

  // Terrasse arrière à +20,16 (toiture du 4e étage), portée par le 5e
  if (L.id === 'e5') {
    const z0 = -16.8, z1 = -D;
    addBox(g, M.slab, X0 + T, y - SLAB, z0 + T, X1 - T, y, z1);
    addBox(g, M.deck, X0 + T, y, z0 + T, X1 - T, y + 0.03, z1, { cast: false });
    wall(g, M.siding, { dir: 'x', at: z0, out: -1, a0: X0, a1: X1, y0: y - SLAB, y1: y + 0.45 });
    wall(g, M.party, { dir: 'z', at: X0, out: -1, a0: z0 + T, a1: z1, y0: y - SLAB, y1: y + 1.1 });
    wall(g, M.party, { dir: 'z', at: X1, out: 1, a0: z0 + T, a1: z1, y0: y - SLAB, y1: y + 1.1 });
    metalRail(g, M, { dir: 'x', at: z0 + 0.15, out: -1, a0: X0 + T, a1: X1 - T, y: y + 0.45, h: 0.65 });
    wbox(g, M.wood, 'x', z0, -1, X0, X1, y - SLAB - 0.4, y, -0.12, 0); // bandeau bois
    placeModel(g, 'outdoor_table_chair_set_01', -4.6, y + 0.03, -14.6, 20, 1).catch(() => {});
    // parasol
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.3, 10), M.steel);
    pole.position.set(-4.6, y + 1.18, -14.6); pole.castShadow = true; pole.userData.keep = true; g.add(pole);
    const canopy = new THREE.Mesh(new THREE.ConeGeometry(1.5, 0.45, 16, 1, true), new THREE.MeshStandardMaterial({ color: 0xece8df, roughness: 0.9, side: THREE.DoubleSide }));
    canopy.position.set(-4.6, y + 2.25, -14.6); canopy.castShadow = true; canopy.userData.keep = true; g.add(canopy);
  }

  for (const c of plan.core) addBox(g, M.core, c.x0, y, c.z0, c.x1, top - SLAB, c.z1);

  // cloisons (visibles uniquement en vue éclatée)
  const inside = buildPartitions(plan, M, y, h);
  inside.visible = false;
  inside.userData.keep = true;
  inside.name = 'inside';
  g.add(inside);
  g.userData.inside = inside;
}

/* ----- Toiture-terrasse et émergence de la cage d'escalier ----- */
function buildRoof(g, M, L) {
  const y = L.y, D = L.depth;
  addBox(g, M.slab, X0 + T, y - SLAB, -D + T, X1 - T, y, -T);
  addBox(g, M.slab, X0 + T, y - SLAB, -T, LOGGIA_X, y, 0);
  addBox(g, M.deck, X0 + T, y, -D + T, X1 - T, y + 0.03, -T, { cast: false });
  // corniche bois en façade + garde-corps métallique
  wbox(g, M.wood, 'x', 0, 1, X0 - 0.06, X1 + 0.06, y - SLAB - 0.3, y + 0.55, -0.16, T);
  metalRail(g, M, { dir: 'x', at: -0.1, out: 1, a0: X0 + 0.1, a1: X1 - 0.1, y: y + 0.55, h: 0.95 });
  // acrotères latéraux et arrière
  wall(g, M.party, { dir: 'z', at: X0, out: -1, a0: -D + T, a1: -T, y0: y - SLAB, y1: y + 1.1 });
  wall(g, M.party, { dir: 'z', at: X1, out: 1, a0: -D + T, a1: -T, y0: y - SLAB, y1: y + 1.1 });
  wall(g, M.beige, { dir: 'x', at: -D, out: -1, a0: X0, a1: TOWER_X, y0: y - SLAB, y1: y + 1.1 });
  wbox(g, M.wood, 'x', -D, -1, X0, TOWER_X, y - SLAB - 0.35, y + 0.05, -0.12, 0);
  addBox(g, M.sill, X0, y + 1.1, -D, X1, y + 1.16, -D + T);
  // émergence (cage d'escalier + machinerie ascenseur)
  const tz0 = -D, tz1 = -6.0, th = 3.1;
  const door = { a0: 5.0, a1: 5.95, b0: y, b1: y + 2.2 };
  wall(g, M.white, { dir: 'x', at: tz1, out: -1, a0: TOWER_X, a1: X1, y0: y, y1: y + th, holes: [door] });
  wbox(g, M.door, 'x', tz1, -1, door.a0, door.a1, door.b0, door.b1, 0.22, 0.27);
  const rw = [{ a0: 4.3, a1: 4.95, b0: y + 1.3, b1: y + 2.1 }, { a0: 6.0, a1: 6.65, b0: y + 1.3, b1: y + 2.1 }];
  wall(g, M.white, { dir: 'x', at: tz0, out: -1, a0: TOWER_X, a1: X1, y0: y, y1: y + th, holes: rw });
  rw.forEach((w) => windowAt(g, null, M, { dir: 'x', at: tz0, out: -1, ...w, panes: 1 }));
  wall(g, M.white, { dir: 'z', at: TOWER_X, out: -1, a0: tz0 + T, a1: tz1 - T, y0: y, y1: y + th });
  wall(g, M.party, { dir: 'z', at: X1, out: 1, a0: tz0 + T, a1: tz1 - T, y0: y + 1.1, y1: y + th });
  addBox(g, M.slab, TOWER_X, y + th - SLAB, tz0, X1, y + th, tz1);
  // bandeau bois et acrotère de l'émergence
  for (const [a, b, c, d] of [[TOWER_X - 0.05, y + th - 0.55, tz0 - 0.08, X1 + 0.02], ]) {
    addBox(g, M.wood, a, b, c, d, y + th - 0.2, c + 0.1);
    addBox(g, M.wood, a, b, tz1 - 0.02, d, y + th - 0.2, tz1 + 0.08);
    addBox(g, M.wood, a - 0.06, b, tz0 - 0.08, a + 0.04, y + th - 0.2, tz1 + 0.08);
  }
  addBox(g, M.white, TOWER_X - 0.05, y + th - 0.2, tz0 - 0.08, X1, y + th + 0.35, tz0 + 0.17);
  addBox(g, M.white, TOWER_X - 0.05, y + th - 0.2, tz1 - 0.17, X1, y + th + 0.35, tz1 + 0.08);
  addBox(g, M.white, TOWER_X - 0.05, y + th - 0.2, tz0, TOWER_X + 0.2, y + th + 0.35, tz1);
  // paraboles
  for (const [x, z] of [[-6.5, -11.5], [-2.6, -11.7], [1.4, -11.6]]) {
    const d = dish(M.D);
    d.position.set(x, y, z);
    d.rotation.y = Math.PI + (x * 0.05);
    g.add(d);
  }
  // réservoirs d'eau
  for (const [x, z] of [[-5.6, -10.6], [-4.0, -10.6]]) {
    const tank = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, 1.4, 28), M.tank);
    tank.position.set(x, y + 0.75, z); tank.castShadow = true; tank.receiveShadow = true; tank.userData.keep = true;
    g.add(tank);
  }
}

/* ------------------------------------------------------------------ */
/* Contexte urbain : rue, trottoirs, mitoyens, ville lointaine          */
/* ------------------------------------------------------------------ */
export function buildContext(M, { opposite = false, ring = false } = {}) {
  const g = new THREE.Group();
  g.name = 'context';
  // sol autour de l'emprise (laisse le sous-sol visible en vue éclatée)
  addBox(g, M.ground, -500, -0.4, -500, 500, -0.02, -22.4, { cast: false });
  addBox(g, M.ground, -500, -0.4, -22.4, X0, -0.02, 0, { cast: false });
  addBox(g, M.ground, X1, -0.4, -22.4, 500, -0.02, 0, { cast: false });
  addBox(g, M.ground, -500, -0.4, 25, 500, -0.02, 500, { cast: false });
  // boulevard Wahrani Boumediene : 27 m de façade à façade, 2 × 2 voies
  const L = 90;
  addBox(g, M.sidewalk, -L, -0.4, 0, L, 0.0, 4.0, { cast: false });
  addBox(g, M.curb, -L, -0.4, 4.0, L, 0.0, 4.18);
  addBox(g, M.asphalt, -L, -0.4, 4.18, L, -0.14, 20.82, { cast: false });
  addBox(g, M.curb, -L, -0.4, 20.82, L, 0.0, 21.0);
  addBox(g, M.sidewalk, -L, -0.4, 21.0, L, 0.0, 25, { cast: false });
  for (const zc of [12.34, 12.66]) addBox(g, M.marking, -L, -0.14, zc - 0.06, L, -0.13, zc + 0.06, { cast: false });
  for (const zl of [8.3, 16.7]) for (let x = -L + 2; x < L - 2; x += 7) addBox(g, M.marking, x, -0.14, zl - 0.06, x + 3, -0.13, zl + 0.06, { cast: false });
  // passage piéton
  for (let i = 0; i < 15; i++) addBox(g, M.marking, -16, -0.14, 4.7 + i * 1.07, -12.5, -0.13, 5.2 + i * 1.07, { cast: false });

  // mitoyens (volumes enduits avec fenêtres)
  const blocks = [
    { x0: -19.5, x1: X0 - 0.02, z0: -18.5, z1: 0, h: 10.2, m: 0 },
    { x0: X1 + 0.02, x1: 19.0, z0: -20.0, z1: 0, h: 7.0, m: 1 },
    { x0: -19.5, x1: 19.0, z0: -36, z1: -22.44, h: 9.6, m: 2 }, // fond de parcelle (programme 2026 : RDC sur 22,38 m)
    { x0: -34, x1: -19.6, z0: -20, z1: 0, h: 13.4, m: 3 },
    { x0: 19.1, x1: 33, z0: -19, z1: 0, h: 10.4, m: 2 },
    // front de rue opposé (dégagé au droit de la résidence pour les vues depuis la rue)
    { x0: -58, x1: -36, z0: 25.1, z1: 40, h: 16.8, m: 1, face: -1 },
    { x0: 36, x1: 58, z0: 25.1, z1: 40, h: 20.4, m: 3, face: -1 },
    ...(opposite ? [
      { x0: -35.9, x1: -12, z0: 25.1, z1: 39, h: 17.2, m: 0, face: -1 },
      { x0: -11.9, x1: 6, z0: 25.1, z1: 40, h: 14.0, m: 2, face: -1 },
      { x0: 6.1, x1: 35.9, z0: 25.1, z1: 39, h: 20.6, m: 1, face: -1 },
    ] : []),
  ];
  const edges = [];
  const edgeBox = (x0, y0, z0, x1, y1, z1) => {
    const e = new THREE.EdgesGeometry(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0));
    e.translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
    edges.push(e);
  };
  for (const b of blocks) {
    addBox(g, M.massing, b.x0, 0, b.z0, b.x1, b.h, b.z1);
    edgeBox(b.x0, 0, b.z0, b.x1, b.h, b.z1);
  }

  // ville lointaine générique (remplacée par le quartier réel quand il est chargé)
  const far = mulberry32(21);
  for (let i = 0; i < (ring ? 140 : 0); i++) {
    const a = far() * Math.PI * 2, r = 70 + far() * 160;
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (z > 0 && Math.abs(x) < z * 1.2 + 30) continue;
    const w = 10 + far() * 18, d = 10 + far() * 18, h = 8 + far() * 26;
    addBox(g, M.massing, x - w / 2, 0, z - d / 2, x + w / 2, h, z + d / 2);
    edgeBox(x - w / 2, 0, z - d / 2, x + w / 2, h, z + d / 2);
  }
  // arêtes fines des volumes (lecture « maquette d'architecte »)
  const pos = [];
  for (const e of edges) pos.push(...e.attributes.position.array);
  const eg = new THREE.BufferGeometry();
  eg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  const lines = new THREE.LineSegments(eg, M.massEdge);
  lines.userData.keep = true;
  g.add(lines);
  mergeByMaterial(g);
  return g;
}

/** Quartier réel (OpenStreetMap) : bâtiments en volumes de maquette, voies et repères. */
export function buildQuartier(M, data) {
  const g = new THREE.Group();
  g.name = 'quartier';
  const geos = [], edges = [];
  for (const b of data.buildings) {
    try {
      const shape = new THREE.Shape(b.p.map(([x, z]) => new THREE.Vector2(x, -z)));
      const geo = new THREE.ExtrudeGeometry(shape, { depth: b.h, bevelEnabled: false, curveSegments: 1 });
      geo.rotateX(-Math.PI / 2);
      geos.push(geo.index ? geo.toNonIndexed() : geo);
      edges.push(new THREE.EdgesGeometry(geo, 25));
    } catch { /* contour invalide ignoré */ }
  }
  if (geos.length) {
    const mesh = new THREE.Mesh(mergeGeometries(geos.map((x) => { x.deleteAttribute('uv'); return x; }), false), M.massing);
    mesh.castShadow = mesh.receiveShadow = true;
    g.add(mesh);
    const lines = new THREE.LineSegments(mergeGeometries(edges, false), M.massEdge);
    g.add(lines);
  }
  // voies (hors tronçon du boulevard déjà modélisé devant la résidence)
  const pos = [];
  data.roads.forEach((r, i) => {
    const y = -0.135 + (i % 40) * 0.0004, hw = r.w / 2;
    for (let k = 0; k < r.p.length - 1; k++) {
      const [x0, z0] = r.p[k], [x1, z1] = r.p[k + 1];
      const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2;
      if (Math.abs(mx) < 88 && mz > -2 && mz < 27) continue;
      const len = Math.hypot(x1 - x0, z1 - z0) || 1;
      const nx = -(z1 - z0) / len * hw, nz = (x1 - x0) / len * hw;
      pos.push(x0 + nx, y, z0 + nz, x0 - nx, y, z0 - nz, x1 + nx, y, z1 + nz, x1 + nx, y, z1 + nz, x0 - nx, y, z0 - nz, x1 - nx, y, z1 - nz);
    }
  });
  if (pos.length) {
    const rg = new THREE.BufferGeometry();
    rg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    const nrm = new Float32Array(pos.length);
    for (let i = 1; i < nrm.length; i += 3) nrm[i] = 1; // normales vers le haut
    rg.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
    const roads = new THREE.Mesh(rg, M.road);
    roads.receiveShadow = true;
    M.road.side = THREE.DoubleSide;
    g.add(roads);
  }
  return g;
}

/** Point de chaque rue nommée le plus proche de la résidence (pour les étiquettes du quartier). */
export function streetLabels(data, maxDist = 230) {
  const best = new Map();
  for (const r of data.roads) {
    const n = (r.n || '').replace(/^\d+\s+/, '').trim();
    if (!n) continue;
    for (let k = 0; k < r.p.length - 1; k++) {
      const [x0, z0] = r.p[k], [x1, z1] = r.p[k + 1];
      const x = (x0 + x1) / 2, z = (z0 + z1) / 2, d = Math.hypot(x, z - 10);
      if (d < maxDist && (!best.has(n) || d < best.get(n).d)) best.set(n, { n, x, z, d });
    }
  }
  return [...best.values()].sort((a, b) => a.d - b.d).slice(0, 9);
}

export async function addStreetFurniture(group, M) {
  if (M?.D) group.add(streetLife(M.D));
  await placeModel(group, 'planter_box_01', 3.7, 0, 0.55, 0, 1).catch(() => {});
  return [];
}
