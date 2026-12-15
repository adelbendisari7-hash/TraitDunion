// Test sans navigateur : charge les modules du site via Vite (SSR), construit l'immeuble v2,
// vérifie niveaux / emprises / intérieurs, et écrit les plans SVG pour contrôle.
import { createServer } from 'file:///C:/Users/Adel/Desktop/immobillier/site/node_modules/vite/dist/node/index.js';
import fs from 'node:fs';
const root = process.argv[2], outDir = process.argv[3];
// DOM minimal pour les chargeurs de textures
const ctx2d = () => new Proxy(function () {}, {
  get: (t, k) => (k === 'getImageData' || k === 'createImageData' ? (x, y, w = 1, h = 1) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h }) : k === 'measureText' ? () => ({ width: 10 }) : ctx2d()),
  set: () => true, apply: () => ctx2d(),
});
const el = () => ({ addEventListener() {}, removeEventListener() {}, setAttribute() {}, style: {}, width: 1, height: 1, getContext: () => ctx2d() });
globalThis.document = { createElementNS: el, createElement: el };
globalThis.self = globalThis;
const vite = await createServer({ root, server: { middlewareMode: true, hmr: false }, appType: 'custom', logLevel: 'error' });
try {
  const THREE = await vite.ssrLoadModule('three');
  const { createMaterials } = await vite.ssrLoadModule('/src/three/building.js');
  const { buildBuilding, ZONES_V2, ROOMS_V2 } = await vite.ssrLoadModule('/src/three/building-v2.js');
  const { LEVELS } = await vite.ssrLoadModule('/src/three/apartment-data.js');
  let M;
  try { M = createMaterials(); } catch (e) { console.log('createMaterials (textures) :', e.message); }
  const { root: r, levels } = buildBuilding(M);
  for (const L of LEVELS) {
    const g = levels[L.id];
    const box = new THREE.Box3().setFromObject(g);
    const ins = g.userData.inside;
    let n = 0; g.traverse((o) => { if (o.isMesh) n++; });
    console.log(L.id.padEnd(5), 'maillages', String(n).padStart(3), 'x', box.min.x.toFixed(2), box.max.x.toFixed(2), 'y', box.min.y.toFixed(2), box.max.y.toFixed(2), 'z', box.min.z.toFixed(2), box.max.z.toFixed(2), ins ? 'intérieur ok' : '');
  }
  console.log('zones L', Object.keys(ZONES_V2.L), 'F4', Object.keys(ZONES_V2.F4), 'pièces', ROOMS_V2.L.length, ROOMS_V2.F4.length);
  const { planSVG, coupeSVG } = await vite.ssrLoadModule('/src/plans.js');
  for (const id of ['L1', 'L2', 'F4', 'RDC']) fs.writeFileSync(`${outDir}/plan-${id}.svg`, planSVG(id));
  fs.writeFileSync(`${outDir}/coupe.svg`, coupeSVG());
  const { LOTS } = await vite.ssrLoadModule('/src/lots.js');
  console.log('lots', LOTS.map((l) => l.id).join(' '));
} finally { await vite.close(); }
