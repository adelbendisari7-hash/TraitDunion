import { createServer } from 'file:///C:/Users/Adel/Desktop/immobillier/site/node_modules/vite/dist/node/index.js';
const ctx2d = () => new Proxy(function () {}, { get: (t, k) => (k === 'getImageData' || k === 'createImageData' ? (x, y, w = 1, h = 1) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h }) : k === 'measureText' ? () => ({ width: 10 }) : ctx2d()), set: () => true, apply: () => ctx2d() });
const el = () => ({ addEventListener() {}, removeEventListener() {}, setAttribute() {}, style: {}, width: 1, height: 1, getContext: () => ctx2d() });
globalThis.document = { createElementNS: el, createElement: el }; globalThis.self = globalThis;
const vite = await createServer({ root: 'C:/Users/Adel/Desktop/immobillier/site', server: { middlewareMode: true, hmr: false }, appType: 'custom', logLevel: 'error' });
try {
  const THREE = await vite.ssrLoadModule('three');
  const m = await vite.ssrLoadModule('/src/three/interior-v2.js');
  const M = m._interiorMaterials();
  for (const id of ['L1', 'L2', 'F4']) {
    const a = m._buildApartment(M, id);
    await Promise.race([m._furnish(a.furniture, M, a.plan), new Promise((r) => setTimeout(r, 1500))]);
    let n = 0, f = 0; a.group.traverse((o) => { if (o.isMesh) n++; }); a.furniture.traverse((o) => { if (o.isMesh) f++; });
    const box = new THREE.Box3().setFromObject(a.group);
    console.log(id, 'coque', n, 'meubles', f, 'pièces', a.plan.rooms.map((r) => r.name).join(', '), '| fenêtres', a.plan.windows.length, '| y', box.min.y.toFixed(2), box.max.y.toFixed(2), 'z', box.min.z.toFixed(2));
  }
} catch (e) { console.error('ERREUR', e); } finally { await vite.close(); }
