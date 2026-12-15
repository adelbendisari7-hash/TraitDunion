// Film d'accueil piloté par le défilement (index.html, page d'entrée du site).
// Une seule « caméra » parcourt la photo de la façade A ; les étages s'éclairent l'un après l'autre,
// on entre dans le plan du F3 traversant, puis dans les intérieurs, et la résidence s'allume le soir.
// Le défilement est mesuré en « unités » : 1 unité = une hauteur d'écran.
import { CONFIG } from './config.js';
import { planSVG } from './plans.js';
import POLYS from './photo-lots.json';

const IMG_W = 2720, IMG_H = 1536;
const T = 9.4; // durée du film (après le vol) en unités de défilement
// Vol de drone (public/film/vol/manifest.json) : séquence d'images avant la façade, VOL unités de défilement.
let VOL = 0, volSeq = null;
const TT = () => T + VOL;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

const $ = (id) => document.getElementById(id);
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lin = (u, a, b) => clamp((u - a) / (b - a));
const smooth = (t) => t * t * (3 - 2 * t);
const ramp = (u, a, b) => smooth(lin(u, a, b));
const mix = (a, b, t) => a + (b - a) * t;
// visible entre a et b, avec un fondu d'entrée et de sortie de longueur f
const band = (u, a, b, f = 0.18) => Math.min(ramp(u, a, a + f), 1 - ramp(u, b - f, b));

/* ---------------- Contact ---------------- */
const waMsg = `Bonjour, je souhaite prendre rendez-vous pour la ${CONFIG.nom}.`;
const contactHref = CONFIG.whatsapp ? `https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(waMsg)}` : 'residence.html#contact';
for (const a of [$('wa-top'), $('cta')]) {
  a.href = contactHref;
  if (CONFIG.whatsapp) { a.target = '_blank'; a.rel = 'noopener'; }
}

/* ---------------- Étages (contours projetés par la caméra du rendu) ---------------- */
const FLOORS = [
  { n: 1, label: '1er étage', lots: ['1-1', '1-2'] },
  { n: 2, label: '2e étage', lots: ['2-1', '2-2'] },
  { n: 3, label: '3e étage', lots: ['3-1', '3-2'] },
  { n: 4, label: '4e étage', lots: ['4-1', '4-2'] },
  { n: 5, label: '5e étage', lots: ['5-1', '5-2'] },
  { n: 6, label: '6e étage', lots: ['A6'] },
  { n: 7, label: '7e étage', lots: ['A7'] },
];
const floorsSvg = $('floors');
const polyEl = {};
for (const f of FLOORS) {
  for (const id of f.lots) {
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
    p.setAttribute('points', POLYS[id].map(([x, y]) => `${x},${y}`).join(' '));
    floorsSvg.appendChild(p);
    polyEl[id] = p;
  }
}
const centroid = (id) => {
  const pts = POLYS[id];
  return pts.reduce(([sx, sy], [x, y]) => [sx + x / pts.length, sy + y / pts.length], [0, 0]);
};
const [FOCUS_X, FOCUS_Y] = centroid('3-1'); // le F3 traversant du 3e, celui du plan

/* ---------------- Plan ---------------- */
$('plan-card').innerHTML = planSVG('L1');

/* ---------------- Titres ---------------- */
const CHAPTERS = [
  { a: 0, first: true, b: 1.15, t: 'Résidence Trait d’Union', s: 'Haï Seddikia, Oran. Sept étages sur le boulevard Wahrani Boumediene.' },
  { a: 1.2, b: 2.4, t: 'Douze appartements. Deux par étage.', s: 'Au-dessus de commerces en pied d’immeuble, avec parking en sous-sol.' },
  { a: 2.45, b: 4.15, t: 'Choisissez votre étage.', s: 'Du 1er au 5e, un F3 traversant et un F3 sur rue. Aux 6e et 7e, un grand F4 avec balcon.', cls: 'right' },
  { a: 4.45, b: 5.9, t: 'Le plan, pièce par pièce.', s: 'F3 traversant · ≈ 102 m² · 2 chambres · séjour sur l’arrière.', cls: 'dark' },
  { a: 6.0, b: 7.65, t: 'Entrez. Vous êtes chez vous.', s: 'Bois clair, lin et lumière naturelle : des intérieurs pensés pour la vie de famille.' },
  { a: 7.8, b: T + 0.4, t: 'Le soir, la résidence s’éclaire.', s: 'Maquette 3D, plans et visites à 360° : la suite vous attend.' },
];
const titlesEl = $('titles');
for (const c of CHAPTERS) {
  const h = document.createElement('h2');
  h.className = `ttl ${c.cls || ''}`;
  h.innerHTML = c.t.split(' ').map((w) => `<span class="w">${w}</span>`).join(' ') + `<small>${c.s}</small>`;
  titlesEl.appendChild(h);
  c.el = h;
  c.words = [...h.querySelectorAll('.w')];
  c.sub = h.querySelector('small');
}

/* ---------------- Caméra sur la façade ---------------- */
// clés : u (unités), x/y (point visé dans l'image), s (zoom par rapport au cadrage « couvrant »)
function camKeys(portrait) {
  const ty = portrait ? 610 : 790; // en portrait, la tour descend pour laisser la place aux titres
  return [
    { u: 0, x: 1400, y: portrait ? 640 : 820, s: 1.0 },
    { u: 1.2, x: 1430, y: portrait ? 620 : 800, s: portrait ? 1.08 : 1.18 },
    { u: 2.45, x: 1444, y: ty, s: portrait ? 1.0 : 1.32 },
    { u: 3.95, x: 1444, y: ty, s: portrait ? 1.06 : 1.4 },
    { u: 4.5, x: FOCUS_X, y: FOCUS_Y, s: 7 },
    // retour sur la façade, de nuit
    { u: 7.65, x: 1444, y: portrait ? 640 : 780, s: portrait ? 1.5 : 1.9 },
    { u: 9.0, x: 1420, y: portrait ? 650 : 820, s: 1.0 },
  ];
}
function camAt(keys, u) {
  if (u <= keys[0].u) return keys[0];
  for (let i = 1; i < keys.length; i++) {
    const k0 = keys[i - 1], k1 = keys[i];
    if (u <= k1.u) {
      const t = smooth((u - k0.u) / (k1.u - k0.u));
      // zoom interpolé en logarithme : vitesse perçue constante
      return { x: mix(k0.x, k1.x, t), y: mix(k0.y, k1.y, t), s: Math.exp(mix(Math.log(k0.s), Math.log(k1.s), t)) };
    }
  }
  return keys[keys.length - 1];
}

/* ---------------- Mise en page ---------------- */
const film = $('film'), stage = $('stage'), frame = $('frame');
let vw = 0, vh = 0, keys = [];
function layout(force) {
  const w = stage.clientWidth, h = stage.clientHeight;
  // sur téléphone, la barre d'adresse change la hauteur en défilant : on ignore les petites variations
  if (!force && w === vw && Math.abs(h - vh) < 140) return;
  vw = w; vh = h;
  keys = camKeys(vh > vw * 1.1);
  film.style.height = `${Math.round((TT() + 1) * vh)}px`;
}

/* ---------------- Rendu d'une position ---------------- */
const scFacade = $('sc-facade'), scPlan = $('sc-plan'), scInt = $('sc-int');
const planCard = $('plan-card');
const phSoir = frame.querySelector('.ph-soir'), phNuit = frame.querySelector('.ph-nuit');
const ints = [...scInt.querySelectorAll('.int')];
const INT_RANGES = [[6.0, 6.75], [6.6, 7.25], [7.1, 7.85]];
const veil = $('veil'), bar = $('fbar'), hint = $('hint');
const tag = $('floor-tag'), tagLevel = $('ft-level'), tagLots = $('ft-lots');
const lotsText = (n) => (n <= 5 ? 'F3 traversant ≈ 102 m² · F3 sur rue ≈ 64 m²' : 'F4 ≈ 146 m² · balcon');

let lastTag = '';
function render(uAll) {
  renderVol(uAll);
  const u = uAll - VOL;
  // façade
  const cam = camAt(keys, u);
  const base = Math.max(vw / IMG_W, vh / IMG_H);
  const S = base * cam.s;
  const tx = clamp(vw / 2 - cam.x * S, vw - IMG_W * S, 0);
  const ty = clamp(vh / 2 - cam.y * S, vh - IMG_H * S, 0);
  frame.style.transform = `translate3d(${tx.toFixed(1)}px, ${ty.toFixed(1)}px, 0) scale(${S.toFixed(5)})`;
  const facadeOn = 1 - ramp(u, 4.2, 4.5) + ramp(u, 7.6, 7.95);
  scFacade.style.opacity = clamp(facadeOn);
  phSoir.style.opacity = ramp(u, 7.6, 8.1);
  phNuit.style.opacity = ramp(u, 8.2, 8.9);

  // étages : on monte du 1er au 7e, on redescend, et on s'arrête sur le F3 traversant du 3e
  let sel = 0; // étage éclairé (1..7), 0 = aucun
  const UP = [2.6, 3.4], DOWN = [3.4, 3.75];
  if (u >= UP[0] && u < UP[1]) sel = 1 + Math.min(6, Math.floor(lin(u, UP[0], UP[1]) * 7));
  else if (u >= DOWN[0] && u < DOWN[1]) sel = 7 - Math.min(4, Math.floor(lin(u, DOWN[0], DOWN[1]) * 5));
  else if (u >= DOWN[1] && u < 4.5) sel = 3;
  const locked = u >= DOWN[1];
  const floorsFade = 1 - ramp(u, 4.15, 4.45);
  for (const f of FLOORS) {
    for (const id of f.lots) {
      const p = polyEl[id];
      let fill = 0, stroke = 0;
      if (f.n === sel && (!locked || id === '3-1')) { fill = 0.5; stroke = 0.9; }
      else if (locked && f.n === 3) { fill = 0.12; stroke = 0.3; }
      p.style.fillOpacity = (fill * floorsFade).toFixed(3);
      p.style.strokeOpacity = (stroke * floorsFade).toFixed(3);
    }
  }
  const tagOn = band(u, 2.6, 4.2, 0.12);
  tag.style.opacity = tagOn;
  tag.style.transform = `translateY(${((1 - tagOn) * 10).toFixed(1)}px)`;
  if (sel) {
    const f = FLOORS[sel - 1];
    const txt = locked ? `${f.label} · F3 traversant` : f.label;
    if (txt !== lastTag) {
      lastTag = txt;
      tagLevel.textContent = txt;
      tagLots.textContent = locked ? '≈ 102 m² · traversant rue / arrière' : lotsText(sel);
    }
  }

  // plan : il arrive « dans » l'étage zoomé, puis on plonge dans le séjour
  const planOn = ramp(u, 4.25, 4.55) * (1 - ramp(u, 5.85, 6.15));
  scPlan.style.opacity = planOn;
  scPlan.style.visibility = planOn > 0.001 ? 'visible' : 'hidden';
  const planScale = mix(1.8, 1, ramp(u, 4.25, 5.0)) * mix(1, 2.4, ramp(u, 5.8, 6.2));
  planCard.style.transform = `scale(${planScale.toFixed(4)})`;

  // intérieurs : fondus enchaînés avec un lent travelling
  const intOn = ramp(u, 5.9, 6.15) * (1 - ramp(u, 7.65, 7.95));
  scInt.style.opacity = intOn;
  scInt.style.visibility = intOn > 0.001 ? 'visible' : 'hidden';
  ints.forEach((img, i) => {
    const [a, b] = INT_RANGES[i];
    const o = i === 0 ? 1 - ramp(u, b - 0.15, b) : band(u, a, b, 0.15);
    img.style.opacity = i === ints.length - 1 ? ramp(u, a, a + 0.15) : o;
    const k = lin(u, a - 0.2, b + 0.2);
    img.style.transform = reduce ? '' : `scale(${mix(1.12, 1.0, k).toFixed(4)}) translateX(${mix(i % 2 ? -1.5 : 1.5, 0, k).toFixed(2)}%)`;
  });

  // voile sombre : plus léger sur le plan clair
  veil.style.opacity = (1 - planOn * 0.9).toFixed(3);

  // titres : les mots montent un à un, puis tout s'efface ensemble
  for (const c of CHAPTERS) {
    const out = 1 - ramp(u, c.b - 0.16, c.b);
    const instant = c.first && VOL === 0;   // sans vol, le premier titre est là dès l'ouverture
    const vis = out > 0 && (instant || u > c.a - 0.05);
    c.el.style.visibility = vis ? 'visible' : 'hidden';
    if (!vis) continue;
    const start = c.a;
    c.words.forEach((w, i) => {
      const t = instant ? 1 : ramp(u, start + i * 0.035, start + i * 0.035 + 0.16);
      const o = t * out;
      w.style.opacity = o.toFixed(3);
      if (!reduce) w.style.transform = `translateY(${((1 - t) * 0.35 - (1 - out) * 0.2).toFixed(3)}em)`;
    });
    c.sub.style.opacity = ((instant ? 1 : ramp(u, start + 0.12, start + 0.3)) * out * 0.92).toFixed(3);
  }

  bar.style.width = `${(clamp(uAll / TT()) * 100).toFixed(2)}%`;
  hint.style.opacity = (1 - ramp(uAll, 0.05, 0.25)) * 0.85;
  document.body.classList.toggle('at-end', uAll > TT() - 0.05);
}

/* ---------------- Boucle ---------------- */
let target = 0, cur = 0, last = performance.now(), running = false;
const readScroll = () => { target = window.scrollY / Math.max(1, vh); };
function tick(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  cur = reduce ? target : cur + (target - cur) * (1 - Math.exp(-dt * 9));
  if (Math.abs(target - cur) < 0.0005) cur = target;
  render(Math.min(cur, TT() + 1));
  if (cur !== target) requestAnimationFrame(tick);
  else running = false;
}
function wake() {
  readScroll();
  if (!running) { running = true; last = performance.now(); requestAnimationFrame(tick); }
}
addEventListener('scroll', wake, { passive: true });
addEventListener('resize', () => { layout(false); readScroll(); render(cur); });

$('fskip').addEventListener('click', (e) => {
  e.preventDefault();
  $('fin').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
});

/* ---------------- Vol de drone ---------------- */
// La dernière image du vol est exactement le cadrage de la photo de façade : le passage ne se voit pas.
const volCanvas = $('vol'), volCtx = volCanvas.getContext('2d');
const VOL_TITLES = [
  { a: 0.15, b: 1.05, t: 'Oran, El Bahia.', s: 'Au-dessus de la Méditerranée, la baie d’Oran.' },
  { a: 1.15, b: 2.05, t: 'Face à la mer.', s: 'Santa Cruz veille sur la ville depuis le Murdjadjo.' },
  { a: 2.15, b: 2.95, t: 'Haï Seddikia.', s: 'Sur le boulevard Wahrani Boumediene.', cls: 'right' },
];
function renderVol(uAll) {
  if (!volSeq) return;
  const on = 1 - ramp(uAll, VOL - 0.3, VOL);
  volCanvas.style.opacity = on.toFixed(3);
  volCanvas.style.visibility = on > 0.001 ? 'visible' : 'hidden';
  if (on <= 0.001) return;
  const want = Math.round(clamp(uAll / (VOL - 0.25)) * (volSeq.n - 1));
  // image chargée la plus proche (les images arrivent 1 sur 8, puis 1 sur 4…)
  let k = want;
  for (let d = 0; d < volSeq.n; d++) {
    if (volSeq.img[want - d]?.ok) { k = want - d; break; }
    if (volSeq.img[want + d]?.ok) { k = want + d; break; }
  }
  const im = volSeq.img[k];
  if (!im?.ok || volSeq.drawn === k && volSeq.w === vw && volSeq.h === vh) return;
  volSeq.drawn = k; volSeq.w = vw; volSeq.h = vh;
  const dpr = Math.min(2, devicePixelRatio || 1);
  if (volCanvas.width !== Math.round(vw * dpr)) { volCanvas.width = Math.round(vw * dpr); volCanvas.height = Math.round(vh * dpr); }
  const cw = volCanvas.width, ch = volCanvas.height, iw = im.naturalWidth, ih = im.naturalHeight;
  const s = Math.max(cw / iw, ch / ih);
  // même point visé que la caméra de la façade au début du film (x 1400 / 2720)
  const fx = volSeq.mobile ? 0.5 : 1400 / 2720;
  const dx = clamp(cw / 2 - fx * iw * s, cw - iw * s, 0), dy = (ch - ih * s) / 2;
  volCtx.drawImage(im, dx, dy, iw * s, ih * s);
}
async function loadVol() {
  try {
    const man = await (await fetch('film/vol/manifest.json', { cache: 'no-cache' })).json();
    const mobile = vh > vw * 1.1;
    const dir = mobile ? man.mobile : man.desktop;
    volSeq = { n: man.frames, img: [], mobile, drawn: -1 };
    VOL = 3.2;
    for (const c of VOL_TITLES) {   // titres du vol, avant ceux de la façade (en unités relatives négatives)
      const h = document.createElement('h2');
      h.className = `ttl ${c.cls || ''}`;
      h.innerHTML = c.t.split(' ').map((w) => `<span class="w">${w}</span>`).join(' ') + `<small>${c.s}</small>`;
      titlesEl.appendChild(h);
      CHAPTERS.push({ ...c, a: c.a - VOL, b: c.b - VOL, el: h, words: [...h.querySelectorAll('.w')], sub: h.querySelector('small') });
    }
    layout(true); readScroll(); cur = target; render(cur);
    const order = []; const seen = new Set();
    for (const step of [8, 4, 2, 1]) for (let i = 0; i < man.frames; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); }
    let next = 0;
    const pump = () => {
      if (next >= order.length) return;
      const i = order[next++];
      const im = new Image(); im.decoding = 'async';
      im.onload = () => { im.ok = true; if (Math.abs(i - (volSeq.drawn ?? -99)) < 9) { volSeq.drawn = -1; render(cur); } pump(); };
      im.onerror = pump;
      im.src = `${dir}${String(i + 1).padStart(4, '0')}.${man.ext}`;
      volSeq.img[i] = im;
    };
    for (let p = 0; p < 6; p++) pump();
  } catch { /* pas de vol : le film commence sur la façade */ }
}

/* ---------------- Démarrage ---------------- */
loadVol();
layout(true);
readScroll();
cur = target;
render(cur);
const ready = [document.fonts?.ready, frame.querySelector('.ph-jour').decode?.()].filter(Boolean);
Promise.race([Promise.allSettled(ready), new Promise((r) => setTimeout(r, 2500))])
  .then(() => document.body.classList.remove('is-loading'));
// les images de la suite se chargent pendant qu'on regarde le début
addEventListener('load', () => {
  for (const img of [phSoir, phNuit, ...ints]) img.loading = 'eager';
});
