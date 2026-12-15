// Maquette v2 de la résidence (programme 2026) : façade A « Cadres ivoire » retenue.
// Étages 1 à 5 : 2 logements par niveau (nouveau plan du BET, bande arrière conservée) ;
// étages 6 et 7 : F4 d'origine du permis. Les volumes viennent de l'étude etude-v2/index.html
// (export des boîtes, voir LISEZMOI) : maquette-v2.json, en mètres, repère du plan
// (x de 0 à 14,80 depuis le mitoyen gauche, y vers l'arrière depuis la façade sur rue).
import * as THREE from 'three';
import { pbr, addBox, mergeByMaterial } from './common.js';
import { LEVELS } from './apartment-data.js';
import MODEL from './maquette-v2.json';

const HALF = 7.4;
const SPLIT_MEZ = 3.4; // la base (RDC + mezzanine) est coupée sous la dalle de la mezzanine
const PAGE_LEVEL = { 1: 'e1', 2: 'e2', 3: 'e3', 4: 'e4', 5: 'e5', 6: 'e6', 7: 'e7', 8: 'toit' };

/** Matériaux de la façade A, rapprochés des textures du site. */
export function facadeMaterials(M) {
  const plaster = (color, ns = 0.5) => pbr('beige_wall_001', { maps: ['nor', 'rough'], color, tile: 1.6, normalScale: ns });
  const metal = new THREE.MeshStandardMaterial({ color: 0x24272b, metalness: 0.55, roughness: 0.38 });
  return {
    '#ECE8E1': plaster(0xece8e1),
    '#DCD7CE': plaster(0xdcd7ce),
    '#F7F5F0': plaster(0xf7f5f0, 0.35),
    '#2C3035': plaster(0x34383d, 0.6),
    '#23262A': metal,
    '#1E1F21': metal,
    '#D6C4A5': pbr('marble_01', { tile: 1.1, color: 0xdcc9a6 }),
    '#A97B4F': M.wood,
    '#d9d5cc': M.sill,
    '#cfccc6': M.slab,
    '#cdc7bd': M.parking,
    '#b9b4ab': M.slab,
    '#cbbfae': M.deck,
    '#7f9bab': new THREE.MeshPhysicalMaterial({ color: 0x9fb1ba, metalness: 0.1, roughness: 0.03, transparent: true, opacity: 0.5, depthWrite: false, envMapIntensity: 1.8, specularIntensity: 1 }),
    '#b9d0da': M.railGlass,
  };
}

export function buildBuilding(M) {
  const FM = facadeMaterials(M);
  const cache = new Map();
  const matOf = (key) => {
    const hex = key.split('|')[0];
    if (FM[hex]) return FM[hex];
    if (!cache.has(key)) {
      const [, r, m, o] = key.split('|').map(Number);
      cache.set(key, new THREE.MeshStandardMaterial({ color: hex, roughness: r, metalness: m, transparent: o < 1, opacity: o, depthWrite: o >= 1 }));
    }
    return cache.get(key);
  };

  const root = new THREE.Group();
  root.name = 'residence';
  const levels = {};
  for (const L of LEVELS) {
    const g = new THREE.Group();
    g.name = L.id;
    g.userData.level = L;
    levels[L.id] = g;
    root.add(g);
  }
  // boîte du plan -> monde (x centré, z vers l'arrière négatif, y = altitude)
  const put = (g, b, h0, h1, opt) => {
    const [, x0, y0, x1, y1, , , key] = b;
    const mat = matOf(key);
    return addBox(g, mat, x0 - HALF, h0, -y1, x1 - HALF, h1, -y0, { cast: !mat.transparent, ...opt });
  };

  for (const b of MODEL.boxes) {
    const [tag, , , , , h0, h1] = b;
    const [kind, li] = tag.split(':');
    if (kind === 'a' || kind === 'com') {
      if (li === '0' && h0 >= 6.0) put(levels.e1, b, h0, h1); // toiture de la mezzanine (+6,12) : avec le 1er étage
      else if (li === '0') { // RDC et mezzanine : découpe à la dalle de la mezzanine
        if (h0 < SPLIT_MEZ) put(levels.rdc, b, h0, Math.min(h1, SPLIT_MEZ));
        if (h1 > SPLIT_MEZ) put(levels.mez, b, Math.max(h0, SPLIT_MEZ), h1);
      } else put(levels[PAGE_LEVEL[li]], b, h0, h1);
    }
  }

  // sous-sol : enveloppe du parking (plan du permis : de la file 5, y = 1,30, au fond de parcelle, y = 22,38) ;
  // l'intérieur (rampe, places, local de désenfumage, noyau) vient de l'étude (boîtes « inss »)
  const ss = LEVELS.find((l) => l.id === 'ss');
  const gs = levels.ss, D = 22.38, F0 = 1.3;
  addBox(gs, M.parking, -HALF, ss.y - 0.25, -D, HALF, ss.y, -F0);
  addBox(gs, M.core, -HALF, ss.y, -D, -HALF + 0.3, 0, -F0);
  addBox(gs, M.core, HALF - 0.3, ss.y, -D, HALF, 0, -F0);
  addBox(gs, M.core, -HALF, ss.y, -D, HALF, 0, -D + 0.3);
  addBox(gs, M.core, -HALF, ss.y, -F0 - 0.3, HALF, -0.05, -F0);

  // intérieurs des étages (cloisons, escalier, mobilier, teintes par logement), montrés en vue éclatée
  for (const L of LEVELS) {
    const src = L.kind === 'L' ? 'in' : L.kind === 'F4' ? 'in4' : L.id === 'rdc' ? 'inrdc' : L.id === 'ss' ? 'inss' : L.id === 'mez' ? 'inmez' : null;
    if (!src) continue;
    const inside = new THREE.Group();
    inside.name = 'inside';
    for (const b of MODEL.boxes) {
      const t = b[0];
      if (t !== src && t !== src + '_meuble' && t !== src + '_tint') continue;
      const top = Math.min(b[6], L.h - 0.2);
      if (top - b[5] < 0.01) continue; // au-dessus du niveau (conduits sous les dalles hautes de la rampe)
      put(inside, b, L.y + b[5], L.y + top, { cast: false });
    }
    mergeByMaterial(inside);
    inside.visible = false;
    inside.userData.keep = true;
    levels[L.id].userData.inside = inside;
    levels[L.id].add(inside);
  }

  // fonds de pièces derrière les vitrages : de jour, une pièce sombre ; de nuit, environ une
  // fenêtre sur deux s'allume (matériaux « Lit » pilotés par exterior.js), vitrines éclairées au RDC
  const plates = Object.fromEntries(LEVELS.map((L) => { const p = new THREE.Group(); p.name = 'plates'; p.userData.keep = true; return [L.id, p]; }));
  let seed = 7;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (const b of MODEL.boxes) {
    const [tag, x0, y0, x1, y1, h0, h1, key] = b;
    if (!key.startsWith('#7f9bab') || !tag.startsWith('a:')) continue;
    const li = +tag.slice(2);
    const lvl = li === 0 ? (h0 < SPLIT_MEZ ? 'rdc' : 'mez') : PAGE_LEVEL[li];
    if (!lvl || lvl === 'toit') continue;
    const L = LEVELS.find((l) => l.id === lvl);
    const front = y1 < L.depth / 2;
    const dir = front ? 1 : -1; // vers l'intérieur, en y du plan
    const face = front ? y1 : y0;
    const X0 = x0 - HALF + 0.02, X1 = x1 - HALF - 0.02;
    const top = Math.min(h1 + 0.05, L.y + L.h - 0.22), bot = Math.max(h0 - 0.05, L.y + 0.02);
    const z = (yy) => -yy;
    const P = plates[lvl];
    if (li === 0) { // vitrines des commerces : fond clair éclairé le soir
      const d = 2.2;
      addBox(P, M.shopLit, X0, bot, z(face + dir * (d + 0.05)), X1, top, z(face + dir * d), { cast: false });
      addBox(P, M.roomCeil, X0, top - 0.02, Math.min(z(face), z(face + dir * d)), X1, top, Math.max(z(face), z(face + dir * d)), { cast: false });
      continue;
    }
    const lit = rnd() < 0.55;
    const d = 1.1 + rnd() * 0.8;
    const zA = z(face + dir * 0.04), zB = z(face + dir * d);
    const zmin = Math.min(zA, zB), zmax = Math.max(zA, zB);
    // mur du fond, plafond, sol, rideau partiel côté gauche ou droit
    addBox(P, lit ? M.interiorLit : M.roomWalls[Math.floor(rnd() * M.roomWalls.length)], X0, bot, z(face + dir * (d + 0.03)), X1, top, zB, { cast: false });
    addBox(P, lit ? M.roomCeilLit : M.roomCeil, X0, top - 0.02, zmin, X1, top, zmax, { cast: false });
    addBox(P, M.roomFloor, X0, bot, zmin, X1, bot + 0.02, zmax, { cast: false });
    const cw = Math.min(0.55, (X1 - X0) * 0.3), left = rnd() < 0.5;
    const cz0 = z(face + dir * 0.14), cz1 = z(face + dir * 0.17);
    addBox(P, lit ? M.curtainLit : M.curtainExt, left ? X0 : X1 - cw, bot + 0.02, Math.min(cz0, cz1), left ? X0 + cw : X1, top - 0.04, Math.max(cz0, cz1), { cast: false });
  }

  for (const L of LEVELS) {
    const g = levels[L.id];
    mergeByMaterial(g);
    mergeByMaterial(plates[L.id]);
    g.add(plates[L.id]);
    g.userData.plates = plates[L.id];
  }
  return { root, levels, lights: [] };
}

/** Pièces et zones des logements, pour les étiquettes et les volumes de lots (repère monde). */
const toWorld = ([name, area, x, y, lg]) => ({ name, area, lg, cx: x - HALF, cz: -y });
// pièces du sous-sol et du RDC (plans du permis), pour les étiquettes de la maquette
export const MODEL_LOW = MODEL.lowrooms || {};

export const ROOMS_V2 = {
  L: MODEL.rooms.map(toWorld),
  F4: MODEL.f4rooms.map(toWorld),
};
const rect = ([x0, y0, x1, y1]) => ({ x0: x0 - HALF, x1: x1 - HALF, z0: -y1, z1: -y0 });
export const ZONES_V2 = {
  L: Object.fromEntries(Object.entries(MODEL.zones).map(([k, v]) => [k, v.map(rect)])),
  F4: Object.fromEntries(Object.entries(MODEL.f4zones).map(([k, v]) => [k, v.map(rect)])),
};
