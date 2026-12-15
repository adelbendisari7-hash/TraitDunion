// (Le paquet est en module ES : copier ce fichier en .cjs pour l'exécuter, puis python tools/filtre_maquette_v2.py.)
// Exécute le script de la page etude-v2 dans Node avec un THREE et un DOM factices,
// pour récupérer les boîtes enregistrées par addBox (window.__REC). Usage : node export_node.js index.html out.json
const fs = require('fs');
const [, , src, out] = process.argv;
let html = fs.readFileSync(src, 'utf8');
let js = html.split(/<script>\s*/).pop().split('</script>')[0];
// étiquettes d'export (seulement dans la copie exécutée ici)
const rep = (a, b) => { if (js.split(a).length !== 2) throw new Error('motif introuvable : ' + a); js = js.replace(a, b); };
rep("const inside = buildFloor(false, false), insideF4 = buildFloor(false, true);",
  "TAG = 'in'; const inside = buildFloor(false, false); TAG = 'in4'; const insideF4 = buildFloor(false, true); TAG = '';");
rep("TAG = v.id; setPlane(1); base(v.lv[0], v);", "TAG = v.id + ':0'; setPlane(1); base(v.lv[0], v);");
rep("  const g = v.lv[li], y0 = LY(li), H = LH(li);", "  const g = v.lv[li], y0 = LY(li), H = LH(li); TAG = v.id + ':' + li;");
rep(" setPlane(7); sp.roof(v.lv[8]);", " TAG = v.id + ':8'; setPlane(7); sp.roof(v.lv[8]);");
rep("addBox(common[0], 0, 1.3, W, DR", "TAG = 'com:0'; addBox(common[0], 0, 1.3, W, DR");
rep("addBox(common[1], 0, 0, W, DB, T1 - .2, T1, MAT.slab);", "TAG = 'com:1'; addBox(common[1], 0, 0, W, DB, T1 - .2, T1, MAT.slab);");
rep("for (let li = 2; li <= 7; li++) addBox(common[li],", "for (let li = 2; li <= 7; li++) TAG = 'com:' + li, addBox(common[li],");
rep("addBox(common[8], .2, .3", "TAG = 'com:8'; addBox(common[8], .2, .3");
// arrêter après la construction des variantes (caméras, rendu : inutiles ici)
const cut = js.indexOf('/* ---------------- Caméras, vues, étiquettes');
if (cut < 0) throw new Error('fin de construction introuvable');
js = js.slice(0, cut) + '\nwindow.__EXTRA = { ROOMS, ZONES, F4R: F4.rooms, F4Z: F4.zones, SURF, F4S: F4.surf, LOWR: { ss: LOW.ss.rooms, rdc: LOW.rdc.rooms, mez: LOW.mez.rooms } };\n}';

function fake(name = 'x') {
  const store = new Map();
  const f = function () { };
  return new Proxy(f, {
    get(t, k) {
      if (k === Symbol.toPrimitive) return (hint) => (hint === 'string' ? '' : 0);
      if (k === Symbol.iterator) return function* () { };
      if (k === 'then') return undefined;
      if (k === 'length') return 0;
      if (k === 'push' || k === 'add' || k === 'append' || k === 'forEach' || k === 'map') return (...a) => { if (k === 'map') return []; };
      if (!store.has(k)) store.set(k, fake(name + '.' + String(k)));
      return store.get(k);
    },
    set(t, k, v) { store.set(k, v); return true; },
    apply() { return fake(name + '()'); },
    construct() { return fake('new ' + name); },
  });
}
global.window = global; global.__REC = [];
global.document = fake('document');
global.THREE = fake('THREE');
global.requestAnimationFrame = () => 0;
global.matchMedia = () => ({ matches: false, addEventListener() { } });
global.addEventListener = () => { };
global.ResizeObserver = class { observe() { } };
global.IntersectionObserver = class { observe() { } };
global.devicePixelRatio = 1;
global.innerWidth = 1200; global.innerHeight = 800;
global.location = { hash: '', search: '' };
global.history = fake('history');
global.localStorage = { getItem: () => null, setItem() { } };
try {
  (0, eval)(js);
} catch (e) {
  console.error('ERREUR', e.message, e.stack.split('\n').slice(0, 4).join('\n'));
}
fs.writeFileSync(out, JSON.stringify({ boxes: global.__REC, extra: global.__EXTRA }));
console.log('boîtes :', global.__REC.length);
