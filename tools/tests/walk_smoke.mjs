import { createServer } from 'file:///C:/Users/Adel/Desktop/immobillier/site/node_modules/vite/dist/node/index.js';
const ctx2d = () => new Proxy(function () {}, { get: (t, k) => (k === 'getImageData' || k === 'createImageData' ? (x, y, w = 1, h = 1) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h }) : k === 'measureText' ? () => ({ width: 10 }) : ctx2d()), set: () => true, apply: () => ctx2d() });
const el = () => ({ addEventListener() {}, removeEventListener() {}, setAttribute() {}, style: {}, width: 1, height: 1, getContext: () => ctx2d() });
globalThis.document = { createElementNS: el, createElement: el }; globalThis.self = globalThis;
const vite = await createServer({ root: 'C:/Users/Adel/Desktop/immobillier/site', server: { middlewareMode: true, hmr: false }, appType: 'custom', logLevel: 'error' });
try {
  const m = await vite.ssrLoadModule('/src/three/interior-v2.js');
  const M = m._interiorMaterials();
  for (const id of ['L1', 'L2', 'F4', 'IMM']) {
    const t0 = Date.now();
    const a = m._buildApartment(M, id);
    const W = a.walk;
    let free = 0; W.hm.forEach((h) => h.forEach((v) => { if (!Number.isNaN(v)) free++; }));
    console.log(id, 'construit en', Date.now() - t0, 'ms ; niveaux', W.storeys.length, '; cases marchables', free);
    const test = (name, A, B) => {
      const t = Date.now(); const p = W.path(A, B);
      console.log('  ', name, 'it', W.lastIt, p ? `OK ${p.length} points, arrivée y=${p[p.length - 1][2].toFixed(2)}, ${Date.now() - t} ms` : 'AUCUN TRAJET');
    };
    if (id === 'IMM') {
      test('rue -> mez', [10.3, -2.4, 0], [10.55, 7.6, 3.6]);
      test('hall -> palier 1er', [10.3, 2.2, 0], [10.55, 7.4, 6.12]);
      test('hall(5.0) -> palier 1er', [10.3, 5.0, 0], [10.55, 7.4, 6.12]);
      test('palier rdc -> palier 1er', [10.55, 7.6, 0], [10.55, 7.4, 6.12]);
      test('rue -> hall', [10.3, -2.4, 0], [10.3, 2.2, 0]);
      test('hall -> mezzanine', [10.3, 2.2, 0], [10.55, 7.6, 3.6]);
      test('mez -> palier 1er', [10.55, 7.6, 3.6], [10.55, 7.4, 6.12]);
      test('palier 1er -> palier 2e', [10.55, 7.4, 6.12], [10.55, 7.4, 9.72]);
      test('rue -> palier 1er', [10.3, -2.4, 0], [10.55, 7.4, 6.12]);
      test('rue -> palier 3e', [10.3, -2.4, 0], [10.55, 7.4, 13.32]);
      test('palier 3e -> séjour F4 (3e)', [10.55, 7.4, 13.32], [7.2, 12.9, 13.32]);
      test('palier 3e -> séjour F3 (3e)', [10.55, 7.4, 13.32], [7.1, 2.75, 13.32]);
      test('palier 5e -> palier 6e', [10.55, 7.4, 20.16], [10.55, 7.4, 23.58]);
      test('rue -> salon F4 (6e)', [10.3, -2.4, 0], [14.05, 6.1, 23.58]); // point de vue (le centre est sous la table basse)
      test('palier 6e -> palier 7e', [10.55, 7.4, 23.58], [10.55, 7.4, 27.0]);
    } else {
      for (const r of a.plan.rooms) {
        const p = [r.view.p[0] + 7.4, -r.view.p[1]];
        const s = W.surface(p[0], p[1], 0);
        if (!s) console.log('   point de vue hors circulation :', r.name);
      }
      const e = a.plan.rooms.find((r) => /^(Entrée|Hall|Dégagement)/.test(r.name)) || a.plan.rooms[0];
      const ep = [e.view.p[0] + 7.4, -e.view.p[1], 0];
      const ko = a.plan.rooms.filter((r) => !W.path(ep, [r.view.p[0] + 7.4, -r.view.p[1], 0])).map((r) => r.name);
      console.log('   pièces atteintes depuis', e.name, ':', a.plan.rooms.length - ko.length, '/', a.plan.rooms.length, ko.length ? 'injoignables : ' + ko.join(', ') : '');
    }
  }
} catch (e) { console.error('ERREUR', e); } finally { await vite.close(); }
