// Planches PNG des plans 2D, un appartement seul par planche (F3 sur rue, F3 traversant, F4 des 6e-7e).
// Les plans viennent de src/plans.js (mêmes données que le site), découpés sur la zone du logement.
// Usage : node tools/export-plans-png.mjs <dossier de sortie> [dossier minicartes]
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const OUT = path.resolve(process.argv[2] || 'plans-png');
const ONLY = (process.argv.find((v) => v.startsWith('--only=')) || '').slice(7).split(',').filter(Boolean);
const MINI = process.argv[3] && !process.argv[3].startsWith('--') ? path.resolve(process.argv[3]) : null;
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1')), '..');

const vite = await createServer({ root: ROOT, server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
const { planSVG } = await vite.ssrLoadModule('/src/plans.js');
const MODEL = (await vite.ssrLoadModule('/src/three/maquette-v2.json')).default;
await vite.close();

const font = (f) => `data:font/woff2;base64,${fs.readFileSync(path.join(ROOT, 'public/fonts', f)).toString('base64')}`;
const logo = `data:image/webp;base64,${fs.readFileSync(path.join(ROOT, 'public/img/bendi/lockup-or.webp')).toString('base64')}`;

const S = 40, M = 46; // échelle et marge de planV2SVG
const APTS = [
  { id: 'L2', dir: '1 - F3 (étages 1 à 5)', file: 'Plan F3 - etages 1 a 5.png', type: 'F3', nom: 'Appartement F3 sur rue', etages: 'Étages 1 à 5, 5 logements', zones: MODEL.zones['2'], rooms: MODEL.rooms.filter((r) => r[4] === 2), D: 13.84, desc: '2 chambres · 1 salle de bain · WC séparé · cuisine ouverte' },
  { id: 'L1', dir: '2 - F3 traversant (étages 1 à 5)', file: 'Plan F3 traversant - etages 1 a 5.png', type: 'F3', nom: 'Appartement F3 traversant', etages: 'Étages 1 à 5, 5 logements', zones: MODEL.zones['1'], rooms: MODEL.rooms.filter((r) => r[4] === 1), D: 13.84, desc: '2 chambres · 1 salle de bain · WC séparé · rangement' },
  { id: 'F4', dir: '3 - F4 (6e et 7e étages)', file: 'Plan F4 - 6e et 7e etages.png', type: 'F4', nom: 'Appartement F4 en attique', etages: '6e et 7e étages, 2 logements', zones: [...MODEL.f4zones['1'], ...MODEL.f4zones['3']], rooms: MODEL.f4rooms.filter((r) => r[4] === 1), D: 13.65, desc: '3 chambres · 2 salles de bain · balcon' },
  // niveaux bas (plans du permis modificatif) : surfaces du plan des surfaces du permis
  { id: 'RDC', dir: '4 - Rez-de-chaussée (commerces)', file: 'Plan RDC - commerces et hall.png', type: 'RDC', h1: 96, nom: 'Commerces et hall d’entrée', etages: 'Rez-de-chaussée, ±0,00', zones: [[0, 1.3, 14.8, 22.38]], rooms: [], D: 22.38,
    desc: 'Deux vitrines sur rue · commerce avant à +0,54, arrière à +1,08 · deux escaliers et deux ascenseurs vers la mezzanine · hall des logements · rampe du parking',
    table: [['Commerce', '238,60'], ['Hall, escalier et ascenseur des logements', '—'], ['Rampe d’accès au parking', '—']], totalLabel: 'Surface commerciale', total: '238,60' },
  { id: 'MEZ', dir: '5 - Mezzanine (commerces)', file: 'Plan mezzanine - commerces.png', type: 'Mezzanine', h1: 66, nom: 'Commerces en mezzanine', etages: 'Mezzanine, +3,60', zones: [[0, 1.3, 14.8, 22.38]], rooms: [], D: 22.38,
    desc: 'Reliée au rez-de-chaussée par deux escaliers et deux ascenseurs · WC · vide sur le hall des logements · porte double sur la cour',
    table: [['Commerce', '209,94']], totalLabel: 'Surface commerciale', total: '209,94', ext: [['Cour à +3,60', '46,63']] },
  { id: 'SS', dir: '6 - Sous-sol (parking)', file: 'Plan sous-sol - parking.png', type: 'Sous-sol', h1: 72, nom: 'Parking', etages: 'Sous-sol, −3,06', zones: [[0, 1.3, 14.8, 22.38]], rooms: [], D: 22.38,
    desc: '6 places · rampe d’accès depuis la rue · local et gaines de désenfumage · bâche à eau · ascenseur et escalier vers les logements',
    table: [['Parking', '237,48']], totalLabel: 'Surface du niveau', total: '237,48' },
];

const num = (s) => parseFloat(String(s).replace(',', '.')) || 0;
const fr = (n) => n.toFixed(2).replace('.', ',');

function isolate(a) {
  const svg = planSVG(a.id);
  // sans les libellés grisés du logement voisin (ils débordent sinon dans le découpage)
  const inner = svg.slice(svg.indexOf('>') + 1, svg.lastIndexOf('</svg>')).replace(/<text[^>]*fill="#8c847b"[^>]*>[^<]*<\/text>/g, '');
  const e = 0.25; // mètres ajoutés autour de chaque zone (épaisseur des murs)
  const rects = a.zones.map(([x0, y0, x1, y1]) => [x0 - e, y0 - e, x1 + e, y1 + e]);
  const bx0 = Math.min(...rects.map((r) => r[0])), by0 = Math.min(...rects.map((r) => r[1]));
  const bx1 = Math.max(...rects.map((r) => r[2])), by1 = Math.max(...rects.map((r) => r[3]));
  const X = (x) => x * S + M, Y = (y) => (a.D - y) * S + M;
  const clip = rects.map(([x0, y0, x1, y1]) => `<rect x="${X(x0)}" y="${Y(y1)}" width="${(x1 - x0) * S}" height="${(y1 - y0) * S}"/>`).join('');
  const vb = [X(bx0), Y(by1), (bx1 - bx0) * S, (by1 - by0) * S];
  const body = `<defs><clipPath id="apt-${a.id}">${clip}</clipPath></defs><g clip-path="url(#apt-${a.id})">${inner}</g>`;
  return { body, vb, bbox: [bx0, by0, bx1, by1] };
}

const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1800, height: 1200 }, deviceScaleFactor: 2 });
const miniInfo = {};

for (const a of APTS.filter((x) => !ONLY.length || ONLY.includes(x.id))) {
  const { body, vb, bbox } = isolate(a);
  const wm = bbox[2] - bbox[0], hm = bbox[3] - bbox[1];
  const ppm = Math.min(1060 / wm, 1000 / hm); // px CSS par mètre
  const w = wm * ppm, h = hm * ppm;
  const list = a.rooms.filter((r) => r[1]);
  const ext = list.filter((r) => /balcon/i.test(r[0]));
  const hab = list.filter((r) => !/balcon/i.test(r[0]));
  const total = hab.reduce((t, r) => t + num(r[1]), 0);
  const rows = a.table
    ? a.table.map((r) => `<tr><td>${r[0]}</td><td>${r[1] === '—' ? '' : r[1] + ' m²'}</td></tr>`).join('')
      + `<tr class="tot"><td>${a.totalLabel}</td><td>${a.total} m²</td></tr>`
      + (a.ext || []).map((r) => `<tr class="ext"><td>${r[0]} (extérieur)</td><td>${r[1]} m²</td></tr>`).join('')
    : hab.map((r) => `<tr><td>${r[0]}</td><td>${r[1]} m²</td></tr>`).join('')
    + `<tr class="tot"><td>Total des pièces</td><td>${fr(total)} m²</td></tr>`
    + ext.map((r) => `<tr class="ext"><td>${r[0]} (extérieur)</td><td>${r[1]} m²</td></tr>`).join('');
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Archivo;font-weight:300 700;font-stretch:62% 125%;src:url(${font('Archivo-latin.woff2')}) format('woff2')}
@font-face{font-family:Archivo;font-weight:300 700;font-stretch:62% 125%;src:url(${font('Archivo-latin-ext.woff2')}) format('woff2');unicode-range:U+0100-02FF}
*{box-sizing:border-box;margin:0}
body{font-family:Archivo,sans-serif;color:#2c3035;background:#f1f1ee}
.sheet{width:1800px;height:1200px;display:grid;grid-template-columns:1180px 1fr;background:#f1f1ee}
.plan{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:40px;background:#fbfaf7;border-right:1px solid #dcd8cf}
.plan svg{display:block}
.rue{margin-top:18px;font-size:15px;letter-spacing:.02em;color:#6c6660;display:flex;align-items:center;gap:10px}
.rue:before,.rue:after{content:"";width:70px;height:1px;background:#b8b2a8}
.scale{position:absolute;left:40px;bottom:34px;display:flex;align-items:center;gap:10px;font-size:14px;color:#5a514a}
.bar{display:flex;height:6px}.bar i{display:block;height:6px;background:#2c3035}.bar i:nth-child(2n){background:#a9a39a}
.north{position:absolute;right:40px;bottom:30px;font-size:13px;color:#6c6660;text-align:center}
.side{padding:64px 56px 48px;display:flex;flex-direction:column}
.kicker{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:#a97b4f;font-weight:600}
h1{font-size:96px;line-height:.95;font-weight:700;font-stretch:125%;margin-top:14px;letter-spacing:-.01em}
h2{font-size:27px;font-weight:500;margin-top:10px}
.where{font-size:18px;color:#6c6660;margin-top:8px}
.desc{font-size:16px;color:#2c3035;margin-top:22px;padding:12px 0;border-top:1px solid #d6d1c6;border-bottom:1px solid #d6d1c6}
table{width:100%;border-collapse:collapse;margin-top:24px;font-size:17px}
td{padding:7px 0;border-bottom:1px solid #e2ded5}td:last-child{text-align:right;font-variant-numeric:tabular-nums;color:#4a4540}
tr.tot td{font-weight:700;color:#2c3035;border-top:2px solid #2c3035;border-bottom:none;padding-top:11px}
tr.ext td{color:#6c6660;font-size:15px;border-bottom:none}
.foot{margin-top:auto;display:flex;align-items:flex-end;justify-content:space-between;gap:20px}
.foot img{height:60px}
.foot p{font-size:12px;color:#8a837b;line-height:1.45;max-width:300px;text-align:right}
</style></head><body><div class="sheet">
<div class="plan">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb.join(' ')}" width="${w.toFixed(1)}" height="${h.toFixed(1)}">${body}</svg>
<div class="rue">Façade sur le boulevard Wahrani Boumediene</div>
<div class="scale"><div class="bar">${[0, 1, 2, 3, 4].map(() => `<i style="width:${ppm.toFixed(2)}px"></i>`).join('')}</div>5 m</div>
</div>
<div class="side">
<div class="kicker">Résidence Trait d'Union</div>
<h1${a.h1 ? ` style="font-size:${a.h1}px"` : ''}>${a.type}</h1>
<h2>${a.nom}</h2>
<p class="where">${a.etages}</p>
<p class="desc">${a.desc}</p>
<table>${rows}</table>
<div class="foot"><img src="${logo}" alt="Bendi Consult"></div>
</div></div></body></html>`;
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  const dir = path.join(OUT, a.dir);
  fs.mkdirSync(dir, { recursive: true });
  await page.locator('.sheet').screenshot({ path: path.join(dir, a.file) });
  console.log('planche', a.id, '->', path.join(dir, a.file), `(${a.total || fr(total)} m²)`);

  if (MINI) {
    // plan seul pour la minicarte de la vidéo, à échelle connue
    const mppm = Math.min(520 / wm, 520 / hm);
    const mw = Math.round(wm * mppm), mh = Math.round(hm * mppm);
    await page.setViewportSize({ width: mw, height: mh });
    await page.setContent(`<!doctype html><html><head><style>
@font-face{font-family:Archivo;font-weight:300 700;src:url(${font('Archivo-latin.woff2')}) format('woff2')}
*{margin:0}body{background:transparent}</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb.join(' ')}" width="${mw}" height="${mh}">${body}</svg></body></html>`, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    fs.mkdirSync(MINI, { recursive: true });
    await page.screenshot({ path: path.join(MINI, `${a.id}.png`), omitBackground: true });
    miniInfo[a.id] = { bbox, ppm: mppm, w: mw, h: mh, scale: 2, dir: a.dir };
    await page.setViewportSize({ width: 1800, height: 1200 });
  }
}
if (MINI) fs.writeFileSync(path.join(MINI, 'mini.json'), JSON.stringify(miniInfo, null, 1));
await browser.close();
