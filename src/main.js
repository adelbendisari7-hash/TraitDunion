import { applyDocument, isAR, otherLangHref } from './i18n.js';
import { CONFIG } from './config.js';
import { TYPOLOGIES } from './three/apartment-data.js';
import { planSVG, coupeSVG } from './plans.js';
import { LOTS, STATUTS, ORIENTATION, POINTS_FORTS } from './lots.js';
import { mountPhotoHero } from './photo-hero.js';
import ROOMS_V2 from './three/rooms-v2.json';
import { mountFiche, favs } from './fiche.js';
import { mountPresentation } from './presentation.js';


const $ = (s, r = document) => r.querySelector(s);
applyDocument();
{
  const lb = document.querySelector('[data-lang]');
  lb.href = otherLangHref();
  const ln = document.querySelector('[data-lang-nav]');
  ln.href = lb.href;
  if (isAR) { ln.textContent = 'Français'; ln.lang = 'fr'; ln.hreflang = 'fr'; }
  if (isAR) { lb.innerHTML = '<span class="lb-long">Français</span><span class="lb-short" aria-hidden="true">FR</span>'; lb.lang = 'fr'; lb.hreflang = 'fr'; lb.setAttribute('aria-label', 'Français'); }
}
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const press = (group, attr, value) => $$(`[${attr}]`, group).forEach((b) => b.setAttribute('aria-pressed', String(b.getAttribute(attr) === value)));

function hasWebGL() {
  try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; }
}
function flash(container, text, ms = 6000) {
  const el = document.createElement('p');
  el.className = 'viewer-message';
  el.setAttribute('role', 'status');
  el.textContent = text;
  container.append(el);
  setTimeout(() => el.remove(), ms);
}
const formatHour = (h) => { const hh = Math.floor(h), mm = Math.round((h - hh) * 60) % 60; return `${hh} h ${String(mm).padStart(2, '0')}`; };
const WEBGPU_MSG = 'Le rendu photoréaliste demande un navigateur compatible WebGPU, comme Chrome ou Edge sur ordinateur.';

/* ---------- En-tête & navigation ---------- */
const header = $('[data-header]');
const onScroll = () => header.classList.toggle('is-solid', window.scrollY > 40);
onScroll();
window.addEventListener('scroll', onScroll, { passive: true });
const navToggle = $('[data-nav-toggle]'), nav = $('#nav');
navToggle.addEventListener('click', () => {
  const open = nav.classList.toggle('is-open');
  navToggle.setAttribute('aria-expanded', String(open));
});
$$('#nav a').forEach((a) => a.addEventListener('click', () => { nav.classList.remove('is-open'); navToggle.setAttribute('aria-expanded', 'false'); }));

/* ---------- Coordonnées (config.js) ---------- */
const phone = $('[data-phone]');
phone.textContent = CONFIG.telephone;
phone.href = `tel:${CONFIG.telephone.replace(/[^\d+]/g, '')}`;
const mail = $('[data-email]');
mail.textContent = CONFIG.email;
mail.href = `mailto:${CONFIG.email}`;
$('[data-hours]').textContent = CONFIG.horaires;
$('[data-address]').textContent = CONFIG.adresse;
$('[data-footer-address]').textContent = CONFIG.adresse;
$('[data-footer-archi]').textContent = `Conception architecturale : ${CONFIG.architecte}`;
$('[data-credit-archi]').textContent = CONFIG.architecte;
$('[data-map]').src = `https://www.google.com/maps?q=${CONFIG.ville3d.lat},${CONFIG.ville3d.lon}&z=18&output=embed`;

/* ---------- Configurateur 3D (maquette extérieure) ---------- */
const hero = $('[data-hero]');
const extEl = $('[data-ext-viewer]');
const panel = $('[data-cfg-panel]');
const card = $('[data-lot-card]');
const menu = $('[data-cfg-menu]');
const topBar = $('[data-cfg-top]');
let ext = null;
const lotById = new Map(LOTS.map((l) => [l.id, l]));
// étages 1 à 5 (deux logements) : la coupe ouvre l'étage en vue éclatée plutôt qu'un lot
const LEVEL_TO_LOT = { e7: 'A7', e6: 'A6', mez: 'C1', rdc: 'C1' };
const store = {
  get fav() { return favs.get(); },
  set fav(v) { favs.set(v); },
};
const compare = new Set();
let currentTab = 'lots';
let selected = null;
let filter = 'tous';
let showAll = false;

// chargée à la première demande : rien de lourd pendant la lecture de la page
let extPromise = null;
const getExt = () => (extPromise ??= (async () => {
  extEl.classList.add('is-loading');
  if (!hasWebGL()) {
    $('[data-ext-loading]').textContent = 'La maquette 3D n’est pas disponible sur cet appareil.';
    return null;
  }
  try {
    const { ExteriorViewer } = await import('./three/exterior.js');
    ext = new ExteriorViewer(extEl, {
      labelsEl: $('[data-ext-labels]'),
      onProgress: (p) => { $('[data-ext-bar]').style.width = `${Math.round(p * 100)}%`; },
    });
    await ext.init();
    ext.paused = !hero.classList.contains('is-exploring');
    if (reduceMotion) ext.sway = false;
    if (window.innerWidth > 860 && !hero.classList.contains('is-exploring')) { ext.shift = 0.2; ext.applyShift(); }
    ext.onLotClick = (id) => (id ? selectLot(id) : closeCard());
    ext.onFrame = placeCard;
    extEl.classList.add('is-ready');
    return ext;
  } catch (e) {
    console.error(e);
    $('[data-ext-loading]').textContent = 'La maquette 3D n’a pas pu se charger. Les rendus restent visibles dans la galerie.';
    return null;
  }
})());

extEl.addEventListener('pointerdown', () => $('[data-hero-hint]').classList.add('is-hidden'), { once: true });
extEl.addEventListener('city', (e) => {
  const c = $('[data-city-credit]');
  c.hidden = false;
  c.textContent = `Ville 3D : Google${e.detail.attributions ? ` ; ${e.detail.attributions}` : ''}`;
});

const fmtPrice = (p) => (p ? `${p.toLocaleString('fr-FR')} DA` : 'Prix sur demande');
const lotTitle = (l) => (l.categorie === 'appartement' ? `Appartement ${l.type}` : l.nom);

async function setExplore(on) {
  if (on) tour.reset();
  hero.classList.toggle('is-exploring', on);
  photo.setVisible(!on);
  document.body.classList.toggle('is-exploring', on);
  header.classList.toggle('is-forced', on || (hero.dataset.moment || 'jour') !== 'jour');
  [topBar, menu, panel].forEach((el) => { el.hidden = !on; });
  if (!on) closeCard();
  const v = await getExt();
  if (!v) return;
  v.setExplore(on);
  v.paused = !on;
  if (on) v.start();
  if (window.innerWidth > 860) v.setShift(on ? -0.1 : 0.2);
  if (on) { openTab(currentTab); if (currentTab === 'lots') v.setView('lots'); }
  else { v.setLotsVisible(false); v.showQuartier(false); v.focusLevel(null); v.setView('hero'); }
}

/* ----- onglets du menu ----- */
async function openTab(tab) {
  const prev = currentTab;
  currentTab = tab;
  press(menu, 'data-tab', tab);
  const v = await getExt();
  v?.setLotsVisible(tab === 'lots' || tab === 'comparer');
  if (tab !== 'quartier') v?.showQuartier(false);
  panel.hidden = false;
  if (tab === 'lots') { renderLots(); if (prev === 'quartier') v?.setView('lots'); }
  else if (tab === 'comparer') renderCompare();
  else if (tab === 'quartier') { renderQuartier(); closeCard(); v?.showQuartier(true); }
  else if (tab === 'atouts') renderAtouts();
  else if (tab === 'galerie') { panel.hidden = true; openGallery(0); press(menu, 'data-tab', 'lots'); currentTab = 'lots'; v?.setLotsVisible(true); }
  else if (tab === 'visite') { goVisit(); }
}
menu.addEventListener('click', (e) => {
  const b = e.target.closest('[data-tab]');
  if (b) openTab(b.dataset.tab);
});

function legend() {
  const counts = Object.fromEntries(Object.keys(STATUTS).map((k) => [k, LOTS.filter((l) => l.statut === k).length]));
  return `<ul class="legend">${Object.entries(STATUTS).map(([k, s]) => `<li><i style="background:${s.css}"></i>${s.label} <span>${counts[k]}</span></li>`).join('')}</ul>`;
}

function renderLots() {
  const list = LOTS.filter((l) => filter === 'tous' || l.categorie === filter);
  const fav = store.fav;
  panel.innerHTML = `
    <div class="panel-head"><h2>Lots</h2><button class="link" type="button" data-overview>Vue d’ensemble</button></div>
    <div class="seg seg-small" role="group" aria-label="Filtrer">
      ${[['tous', 'Tous'], ['appartement', 'Appartements'], ['commerce', 'Commerces']].map(([k, t]) => `<button type="button" data-filter="${k}" aria-pressed="${filter === k}">${t}</button>`).join('')}
    </div>
    <label class="switch"><input type="checkbox" data-showall ${showAll ? 'checked' : ''}> Afficher la disponibilité sur la maquette</label>
    ${legend()}
    <ol class="lot-list">${list.map((l) => `
      <li><button type="button" data-lot="${l.id}" aria-pressed="${selected === l.id}">
        <i style="background:${STATUTS[l.statut].css}"></i>
        <span class="ll-id">${l.id}</span>
        <span class="ll-main">${lotTitle(l)}<small>${l.etage}${l.surface ? `, ≈ ${l.surface} m²` : ''}</small></span>
        ${fav.has(l.id) ? '<span class="ll-fav" aria-label="Favori">♥</span>' : ''}
      </button></li>`).join('')}
    </ol>
    <p class="panel-note">Voir aussi : <button class="link" type="button" data-level="ss">parking en sous-sol</button>, <button class="link" type="button" data-level="toit">terrasse en toiture</button>.</p>`;
}

function renderCompare() {
  const ids = [...compare];
  if (ids.length < 2) {
    panel.innerHTML = `<div class="panel-head"><h2>Comparer</h2></div><p class="panel-note">Ouvrez la fiche d’un lot et choisissez « Comparer » : ajoutez au moins deux lots (trois au plus).</p>${ids.length ? `<p class="panel-note">Sélectionné : ${ids.join(', ')}</p>` : ''}`;
    return;
  }
  const L = ids.map((id) => lotById.get(id));
  const row = (label, f) => `<tr><th scope="row">${label}</th>${L.map((l) => `<td>${f(l) ?? '—'}</td>`).join('')}</tr>`;
  panel.innerHTML = `
    <div class="panel-head"><h2>Comparer</h2><button class="link" type="button" data-compare-clear>Vider</button></div>
    <table class="compare"><thead><tr><th></th>${L.map((l) => `<th scope="col">${l.id}</th>`).join('')}</tr></thead><tbody>
      ${row('Type', (l) => l.type)}
      ${row('Étage', (l) => l.etage)}
      ${row('Surface', (l) => (l.surface ? `≈ ${l.surface} m²` : 'Sur demande'))}
      ${row('Pièces', (l) => l.pieces)}
      ${row('Chambres', (l) => l.chambres)}
      ${row('Salles de bain', (l) => l.sdb)}
      ${row('Extérieur', (l) => l.exterieur)}
      ${row('Statut', (l) => STATUTS[l.statut].label)}
      ${row('Prix', (l) => fmtPrice(l.prix))}
    </tbody></table>`;
}

function renderQuartier() {
  const pois = ext?.quartier?.pois || [];
  panel.innerHTML = `
    <div class="panel-head"><h2>Quartier</h2></div>
    <p class="panel-lead">${CONFIG.adresse}</p>
    <ul class="poi-list">${pois.slice(0, 10).map((p) => `<li><span>${p.n}</span><small>${Math.max(10, Math.round(p.d / 10) * 10)} m</small></li>`).join('')}</ul>
    <p class="panel-note"><a href="https://www.google.com/maps/search/?api=1&query=${CONFIG.ville3d.lat},${CONFIG.ville3d.lon}" target="_blank" rel="noopener">Ouvrir dans Google Maps</a></p>
    <p class="panel-note fine">Rues et repères : © contributeurs OpenStreetMap.</p>`;
}

function renderAtouts() {
  panel.innerHTML = `<div class="panel-head"><h2>Points forts</h2></div>
    <ul class="atouts">${POINTS_FORTS.map((p) => `<li>${p}</li>`).join('')}</ul>
    <p class="panel-note">${ORIENTATION}</p>`;
}

panel.addEventListener('change', async (e) => {
  if (e.target.matches('[data-showall]')) { showAll = e.target.checked; (await getExt())?.setShowAll(showAll); }
});
panel.addEventListener('click', async (e) => {
  const t = e.target.closest('button');
  if (!t) return;
  if (t.dataset.lot) selectLot(t.dataset.lot);
  else if (t.dataset.filter) { filter = t.dataset.filter; renderLots(); }
  else if (t.hasAttribute('data-overview')) { closeCard(); const v = await getExt(); v?.focusLevel(null); v?.setView('lots'); }
  else if (t.dataset.level) { closeCard(); const v = await getExt(); v?.focusLevel(t.dataset.level); }
  else if (t.hasAttribute('data-compare-clear')) { compare.clear(); updateCompareBadge(); renderCompare(); }
});

/* ----- fiche d'un lot ----- */
async function selectLot(id) {
  const l = lotById.get(id);
  if (!l) return;
  selected = id;
  const v = await getExt();
  if (currentTab !== 'lots' && currentTab !== 'comparer') await openTab('lots');
  v?.focusLevel(null);
  v?.select(id);
  v?.flyToLot(id);
  if (currentTab === 'lots') renderLots();
  renderCard(l);
}

function renderCard(l) {
  const st = STATUTS[l.statut];
  const fav = store.fav.has(l.id);
  card.innerHTML = `
    <header class="card-head">
      <div><h3>${l.id}</h3><p>${lotTitle(l)}, ${l.etage}</p></div>
      <button class="icon-btn card-close" type="button" data-card-close aria-label="Fermer la fiche">×</button>
    </header>
    <span class="status-chip" style="--st:${st.css}">${st.label}</span>
    ${l.plan ? `<button class="card-plan" type="button" data-act="plan" aria-label="Agrandir le plan">${planSVG(l.plan)}<span class="card-plan-hint">Agrandir le plan</span></button>` : ''}
    <dl class="card-facts">
      <div><dt>Surface</dt><dd>${l.surface ? `≈ ${l.surface} m²` : 'Sur demande'}</dd></div>
      ${l.pieces ? `<div><dt>Pièces</dt><dd>${l.pieces}</dd></div>` : ''}
      ${l.chambres ? `<div><dt>Chambres</dt><dd>${l.chambres}</dd></div>` : ''}
      ${l.exterieur ? `<div><dt>Extérieur</dt><dd>${l.exterieur}</dd></div>` : ''}
    </dl>
    <p class="card-price">${fmtPrice(l.prix)}</p>
    <div class="card-actions">
      ${l.visite ? '<button class="btn btn-solid" type="button" data-act="visite">Visite 3D</button>' : ''}
      ${hero.classList.contains('is-exploring') ? (l.level ? '<button class="btn btn-ghost" type="button" data-act="etage">Voir l’intérieur de l’étage</button>' : '') : '<button class="btn btn-ghost" type="button" data-act="voir3d">Voir en 3D</button>'}
      <button class="icon-btn" type="button" data-act="fav" aria-pressed="${fav}" aria-label="${fav ? 'Retirer des favoris' : 'Ajouter aux favoris'}">${fav ? '♥' : '♡'}</button>
      <button class="icon-btn" type="button" data-act="compare" aria-pressed="${compare.has(l.id)}" aria-label="Comparer">⇄</button>
    </div>
    <button class="link card-fiche" type="button" data-act="fiche">Fiche complète, photos et partage</button>
    <button class="btn btn-solid card-request" type="button" data-act="demande">Demander ce lot</button>`;
  card.hidden = false;
  card.dataset.lot = l.id;
  placeCard();
  card.querySelector('[data-card-close]').focus({ preventScroll: true });
}

function placeCard() {
  if (card.hidden || window.innerWidth <= 860) { card.style.transform = ''; return; }
  if (!hero.classList.contains('is-exploring')) {
    const poly = $(`[data-photo-stage] polygon[data-lot="${card.dataset.lot}"]`);
    if (!poly) return;
    const b = poly.getBoundingClientRect(), r = extEl.getBoundingClientRect();
    const w = card.offsetWidth, h = card.offsetHeight;
    let x = b.right - r.left + 24;
    if (x + w > r.width - 16) x = b.left - r.left - w - 24;
    const y = Math.max(80, Math.min(b.top - r.top + b.height / 2 - h / 2, r.height - h - 24));
    card.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
    return;
  }
  if (!ext) return;
  const p = ext.projectLot(card.dataset.lot);
  if (!p) return;
  const w = card.offsetWidth, h = card.offsetHeight, W = extEl.clientWidth, H = extEl.clientHeight;
  let x = p.right + 28, y = p.y - h / 2;
  const panelLeft = panel.hidden ? W : panel.getBoundingClientRect().left - extEl.getBoundingClientRect().left;
  if (x + w > panelLeft - 16) x = p.x - w - 140;
  x = Math.max(16, Math.min(x, panelLeft - w - 16));
  const topLimit = topBar.hidden ? 80 : topBar.getBoundingClientRect().bottom - extEl.getBoundingClientRect().top + 12;
  y = Math.max(topLimit, Math.min(y, H - h - 96));
  card.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
}

function closeCard() {
  card.hidden = true;
  selected = null;
  ext?.select(null);
  if (currentTab === 'lots' && !panel.hidden) renderLots();
}

function updateCompareBadge() {
  const b = $('[data-compare-count]');
  b.hidden = compare.size === 0;
  b.textContent = compare.size;
}

card.addEventListener('click', async (e) => {
  const t = e.target.closest('button');
  if (!t) return;
  const l = lotById.get(card.dataset.lot);
  if (t.hasAttribute('data-card-close')) return closeCard();
  const act = t.dataset.act;
  if (act === 'fav') { const f = store.fav; f.has(l.id) ? f.delete(l.id) : f.add(l.id); store.fav = f; renderCard(l); if (currentTab === 'lots') renderLots(); }
  if (act === 'compare') {
    if (compare.has(l.id)) compare.delete(l.id);
    else { if (compare.size >= 3) compare.delete(compare.values().next().value); compare.add(l.id); }
    updateCompareBadge(); renderCard(l);
    if (currentTab === 'comparer') renderCompare();
  }
  if (act === 'etage') { card.hidden = true; const v = await getExt(); v?.focusLevel(l.level); }
  if (act === 'visite') goVisit(null, l.plan);
  if (act === 'voir3d') { await setExplore(true); selectLot(l.id); }
  if (act === 'demande') requestLot(l);
  if (act === 'plan') openPlan(l);
  if (act === 'fiche') fiche.open(l.id);
});

/* ----- plan agrandi (zoom + déplacement) ----- */
const pm = $('[data-plan-modal]'), pmBody = $('[data-pm-body]');
let pmZoom = 1;
function setPlanZoom(z) {
  pmZoom = Math.min(4, Math.max(1, z));
  const svg = pmBody.querySelector('svg');
  if (svg) svg.style.width = `${pmZoom * 100}%`;
  pmBody.classList.toggle('is-zoomed', pmZoom > 1);
}
function openPlan(l) {
  $('[data-pm-title]').textContent = `${l.id}, ${lotTitle(l)}, ${l.etage}${l.surface ? ` (≈ ${l.surface} m²)` : ''}`;
  pmBody.innerHTML = planSVG(l.plan);
  setPlanZoom(1);
  pm.showModal();
}
pm.addEventListener('click', (e) => {
  const z = e.target.closest('[data-pm-zoom]');
  if (z) setPlanZoom(pmZoom + (+z.dataset.pmZoom) * 0.75);
  else if (e.target.closest('[data-pm-close]') || e.target === pm) pm.close();
});
pmBody.addEventListener('wheel', (e) => { e.preventDefault(); setPlanZoom(pmZoom - Math.sign(e.deltaY) * 0.25); }, { passive: false });
pmBody.addEventListener('dblclick', () => setPlanZoom(pmZoom > 1 ? 1 : 2.2));
let pmDrag = null;
pmBody.addEventListener('pointerdown', (e) => { if (pmZoom > 1) { pmDrag = { x: e.clientX, y: e.clientY, l: pmBody.scrollLeft, t: pmBody.scrollTop }; pmBody.setPointerCapture(e.pointerId); } });
pmBody.addEventListener('pointermove', (e) => { if (pmDrag) { pmBody.scrollLeft = pmDrag.l - (e.clientX - pmDrag.x); pmBody.scrollTop = pmDrag.t - (e.clientY - pmDrag.y); } });
pmBody.addEventListener('pointerup', () => { pmDrag = null; });

function requestLot(l) {
  const L = Array.isArray(l) ? l : [l];
  l = L[0];
  const sel = $('#f-bien');
  sel.selectedIndex = { L1: 0, L2: 1, F4: 2 }[l.plan] ?? 3;
  $('#f-msg').value = L.length > 1
    ? `Je suis intéressé par les logements ${L.map((x) => `${x.id} (${lotTitle(x)}, ${x.etage})`).join(', ')}.`
    : `Je suis intéressé par le lot ${l.id} (${lotTitle(l)}, ${l.etage}).`;
  setFormLot(l);
  setExplore(false);
  $('#contact').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });
  setTimeout(() => $('#f-nom').focus({ preventScroll: true }), 700);
}

function goVisit(room = null, apt = intApt) {
  setExplore(false);
  $('#visite').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });
  setTimeout(async () => {
    const v = await loadInterior(apt);
    if (v) visitRoom(room || v.mainRoom, apt);
  }, 400);
}

/* ----- accueil photo (rendus de la façade A) : étages cliquables ----- */
const tour = { state: 'facade', reset() {}, enter() {}, preload() {}, setMoment() {} };
const photo = mountPhotoHero($('[data-photo-stage]'), {
  lots: LOTS, statuts: STATUTS,
  onSelect: async (id) => {
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    await setExplore(true);
    selectLot(id);
  },
});
const forceHeader = () => header.classList.toggle('is-forced',
  hero.classList.contains('is-exploring') || (hero.dataset.moment || 'jour') !== 'jour');
/* ----- plaque d'immeuble : les étages, du 7e au rez-de-chaussée ----- */
{
  const ETAGES = [['e7', '7e'], ['e6', '6e'], ['e5', '5e'], ['e4', '4e'], ['e3', '3e'], ['e2', '2e'], ['e1', '1er'], ['mez', 'Mezz.'], ['rdc', 'RDC'], ['ss', 'Sous-sol']];
  const list = $('[data-plaque-list]');
  const fmtM2 = (n) => `${Math.round(n)} m²`;
  list.innerHTML = ETAGES.map(([lv, nom]) => {
    const lots = LOTS.filter((l) => l.level === lv);
    const libre = lots.filter((l) => l.statut === 'disponible').length;
    const quoi = lv === 'ss' ? 'Parking, 6 places' : lv === 'mez' ? 'Commerces, 209,94 m²' : lv === 'rdc' ? 'Commerces, 238,60 m²'
      : lots.map((l) => `${l.type}${l.surface ? ` ${fmtM2(l.surface)}` : ''}`).join(' et ');
    const etat = lv === 'ss' || lv === 'mez' ? '' : libre ? `${libre} disponible${libre > 1 ? 's' : ''}` : 'Complet';
    return `<li><button type="button" data-plaque-level="${lv}">
      <span class="pl-etage">${nom}</span><span class="pl-quoi">${quoi}</span>
      <span class="pl-etat${libre ? '' : ' is-full'}">${etat}</span></button></li>`;
  }).join('');
  const polys = (lv) => [...document.querySelectorAll('.photo-floor[data-lot]')].filter((p) => lotById.get(p.dataset.lot)?.level === lv);
  const hl = (lv, on) => polys(lv).forEach((p) => p.classList.toggle('is-hl', on));
  const lvOf = (e) => e.target.closest('[data-plaque-level]')?.dataset.plaqueLevel;
  list.addEventListener('pointerover', (e) => { const lv = lvOf(e); if (lv) hl(lv, true); });
  list.addEventListener('pointerout', (e) => { const lv = lvOf(e); if (lv) hl(lv, false); });
  list.addEventListener('focusin', (e) => { const lv = lvOf(e); if (lv) hl(lv, true); });
  list.addEventListener('focusout', (e) => { const lv = lvOf(e); if (lv) hl(lv, false); });
  list.addEventListener('click', async (e) => {
    const lv = lvOf(e);
    if (!lv) return;
    hl(lv, false);
    const lots = LOTS.filter((l) => l.level === lv);
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    await setExplore(true);
    if (lots.length === 1) selectLot(lots[0].id);
    else { await openTab('lots'); (await getExt())?.focusLevel(lv); }
  });
}

const moments = $('[data-moments]');
moments.addEventListener('click', (e) => {
  const b = e.target.closest('[data-moment]');
  if (!b) return;
  press(moments, 'data-moment', b.dataset.moment);
  photo.setMoment(b.dataset.moment);
  tour.setMoment(b.dataset.moment);
  hero.dataset.moment = b.dataset.moment;
  forceHeader();
});
window.addEventListener('resize', () => placeCard());

/* ----- heure et météo ----- */
const timeInput = $('[data-time]'), timeOut = $('[data-time-out]');
timeInput.addEventListener('input', async () => {
  const h = +timeInput.value;
  timeOut.textContent = formatHour(h);
  (await getExt())?.setTime(h, { final: false });
});
timeInput.addEventListener('change', async () => (await getExt())?.setTime(+timeInput.value, { final: true }));
topBar.addEventListener('click', async (e) => {
  const w = e.target.closest('[data-weather]');
  if (!w) return;
  press(topBar, 'data-weather', w.dataset.weather);
  (await getExt())?.setWeather(w.dataset.weather);
});

/* ----- mode borne : plein écran + retour à l'accueil après inactivité ----- */
let idleTimer = null;
const resetIdle = () => {
  clearTimeout(idleTimer);
  if (!document.fullscreenElement) return;
  idleTimer = setTimeout(async () => {
    closeCard(); filter = 'tous'; compare.clear(); updateCompareBadge();
    timeInput.value = 16.5; timeOut.textContent = formatHour(16.5);
    const v = await getExt();
    v?.setTime(16.5); v?.focusLevel(null); openTab('lots'); v?.setView('lots');
  }, 120000);
};
['pointerdown', 'keydown', 'wheel'].forEach((ev) => hero.addEventListener(ev, resetIdle, { passive: true }));
$('[data-fullscreen]').addEventListener('click', async () => {
  if (document.fullscreenElement) await document.exitFullscreen();
  else await hero.requestFullscreen?.().catch(() => {});
  resetIdle();
});

$$('[data-explore]').forEach((b) => b.addEventListener('click', (e) => {
  e.preventDefault();
  window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  setExplore(true);
}));
$('[data-explore-exit]').addEventListener('click', () => setExplore(false));
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !card.hidden) closeCard(); });

function wirePhoto(btn, getViewer, container) {
  if (!navigator.gpu) { btn.disabled = true; btn.title = WEBGPU_MSG; return; }
  btn.addEventListener('click', async () => {
    const v = await getViewer();
    if (!v) return;
    btn.disabled = true;
    try {
      const on = await v.togglePhoto();
      btn.setAttribute('aria-pressed', String(on));
      btn.textContent = on ? 'Revenir à la 3D interactive' : 'Rendu photoréaliste';
    } catch (e) {
      console.warn(e);
      flash(container, WEBGPU_MSG);
    } finally { btn.disabled = false; }
  });
}
wirePhoto($('[data-photo="ext"]'), () => getExt(), extEl);

/* ---------- Coupe ---------- */
const coupe = $('[data-coupe]');
coupe.innerHTML = coupeSVG();
const openLevel = async (g) => {
  window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  await setExplore(true);
  const lot = LEVEL_TO_LOT[g.dataset.level];
  if (lot) selectLot(lot);
  else { await openTab('lots'); (await getExt())?.focusLevel(g.dataset.level); }
};
coupe.addEventListener('click', (e) => { const g = e.target.closest('.lvl'); if (g) openLevel(g); });
coupe.addEventListener('keydown', (e) => {
  const g = e.target.closest('.lvl');
  if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openLevel(g); }
});

const APT_TITLES = { L1: 'F3 traversant (étages 1 à 5)', L2: 'F3 sur rue (étages 1 à 5)', F4: 'F4 des 6e et 7e étages', IMM: 'l’immeuble entier, de la rue au 7e' };
const ETAGES_IMM = ['1er', '2e', '3e', '4e', '5e', '6e', '7e'];
const IMM_DEST = [
  { id: 'rue', name: 'Boulevard' }, { id: 'hall', name: 'Hall d’entrée' }, { id: 'mez', name: 'Mezzanine' },
  ...ETAGES_IMM.map((n, i) => ({ id: `p-e${i + 1}`, name: `Palier ${n}` })),
  { id: 'e3:l1-sejour', name: 'Séjour du F3 traversant (3e)' }, { id: 'e3:l2-sejour', name: 'Séjour du F3 sur rue (3e)' }, { id: 'e6:l1-salon', name: 'Salon du F4 (6e)' },
];
const aptRooms = (apt) => (apt === 'IMM' ? IMM_DEST : ROOMS_V2[apt === 'F4' ? 'F4' : 'L'].rooms.filter((r) => r.lg === (apt === 'L2' ? 2 : 1)));
/* ---------- Visite intérieure (chargée à l'approche) : F3 traversant, F3 sur rue, F4 des 6e-7e ---------- */
const intEl = $('[data-int-viewer]');
let intViewer = null;
let intPromise = null;
let intApt = 'L1';
let intDecor = 'japandi';
function loadInterior(apt = intApt) {
  if (intPromise && apt === intApt) return intPromise;
  if (intViewer && apt !== intApt) {
    intViewer.dispose();
    intViewer = null;
    intEl.classList.remove('is-ready');
    $('[data-int-bar]').style.width = '0%';
  }
  intApt = apt;
  renderRoomChips();
  $('[data-visite-title]').textContent = `Maquette 3D à parcourir : ${APT_TITLES[apt]}`;
  press($('[data-int-controls]'), 'data-int-apt', apt);
  press($('[data-int-controls]'), 'data-int-mode', 'plan');
  press($('[data-int-controls]'), 'data-int-amb', 'jour');
  $('[data-int-start]').hidden = true;
  intEl.classList.add('is-loading');
  intPromise = (async () => {
    if (!hasWebGL()) { $('[data-int-loading]').textContent = 'La visite 3D n’est pas disponible sur cet appareil.'; return null; }
    try {
      const { InteriorViewer } = await import('./three/interior-v2.js');
      const v = new InteriorViewer(intEl, {
        apt,
        labelsEl: $('[data-int-labels]'),
        onProgress: (p) => { $('[data-int-bar]').style.width = `${Math.round(p * 100)}%`; },
      });
      v.decor = intDecor;
      intViewer = v;
      await v.init();
      if (intViewer !== v) return null; // remplacé entre-temps
      intEl.classList.add('is-ready');
      return v;
    } catch (e) {
      console.error(e);
      $('[data-int-loading]').textContent = 'La visite 3D n’a pas pu se charger.';
      return null;
    }
  })();
  return intPromise;
}
// démarrage au clic (bouton sur l'image), pour ne pas figer la page pendant le défilement
$('[data-int-start]').addEventListener('click', () => loadInterior());

const roomsEl = $('[data-rooms]');
function renderRoomChips() {
  roomsEl.replaceChildren();
  for (const r of aptRooms(intApt).filter((x) => x.type !== 'circ')) {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.room = r.id;
    b.setAttribute('aria-pressed', 'false');
    b.textContent = r.name;
    roomsEl.append(b);
  }
}
renderRoomChips();
async function visitRoom(id, apt = intApt) {
  const v = await loadInterior(apt);
  if (!v) return;
  press(roomsEl, 'data-room', id);
  press($('[data-int-controls]'), 'data-int-mode', 'visite');
  if (v.mode !== 'visite') v.setMode('visite', { room: id }); else v.goToRoom(id);
}
roomsEl.addEventListener('click', (e) => { const b = e.target.closest('[data-room]'); if (b) visitRoom(b.dataset.room); });
intEl.addEventListener('room', (e) => visitRoom(e.detail));
intEl.addEventListener('roomchange', (e) => press(roomsEl, 'data-room', e.detail));
intEl.addEventListener('tour', (e) => {
  const b = $('[data-int-tour]');
  b.setAttribute('aria-pressed', String(e.detail));
  b.textContent = e.detail ? 'Arrêter la visite guidée' : 'Visite guidée';
  if (e.detail) press($('[data-int-controls]'), 'data-int-mode', 'visite');
});
$('[data-int-controls]').addEventListener('click', async (e) => {
  const mode = e.target.closest('[data-int-mode]');
  const amb = e.target.closest('[data-int-amb]');
  const apt = e.target.closest('[data-int-apt]');
  const deco = e.target.closest('[data-int-decor]');
  const tourBtn = e.target.closest('[data-int-tour]');
  if (tourBtn) { const v = await loadInterior(); v?.toggleTour(); return; }
  if (apt) { loadInterior(apt.dataset.intApt); return; }
  if (deco) {
    intDecor = deco.dataset.intDecor;
    press($('[data-int-controls]'), 'data-int-decor', intDecor);
    intViewer?.setDecor(intDecor);
    return;
  }
  const v = await loadInterior();
  if (!v) return;
  if (mode) {
    press($('[data-int-controls]'), 'data-int-mode', mode.dataset.intMode);
    if (mode.dataset.intMode === 'visite') { const room = v.currentRoom || v.mainRoom; press(roomsEl, 'data-room', room); v.setMode('visite', { room }); }
    else { press(roomsEl, 'data-room', ''); v.setMode('plan'); }
  }
  if (amb) { press($('[data-int-controls]'), 'data-int-amb', amb.dataset.intAmb); v.setAmbiance(amb.dataset.intAmb); }
});
wirePhoto($('[data-photo="int"]'), () => loadInterior(), intEl);


/* ---------- Visite photoréaliste à 360° (panoramas Cycles, un par pièce) ---------- */
const panoEl = $('[data-pano-viewer]'), panoRooms = $('[data-pano-rooms]');
const PANO_START = { L1: 'l1-sejour', L2: 'l2-sejour', F4: 'l1-salon' };
let pano = null, panoData = null, panoApt = 'L1', panoAmb = 'japandi', panoRoom = null;
async function loadPanoData() {
  if (!panoData) {
    panoData = await fetch('img/360/pano.json').then((r) => r.json());
    // image d'origine (Japandi) mémorisée : les ambiances remplacent room.img
    Object.values(panoData.logements).forEach((a) => a.pieces.forEach((p) => { p.img0 = p.img; }));
  }
  return panoData;
}
function applyAmbiance() {
  Object.values(panoData.logements).forEach((a) => a.pieces.forEach((p) => {
    const ok = panoAmb !== 'japandi' && p.amb?.includes(panoAmb);
    p.img = ok ? p.img0.replace('.webp', `_${panoAmb}.webp`) : p.img0;
  }));
  const room = panoData.logements[panoApt].pieces.find((p) => p.id === panoRoom);
  $('[data-amb-note]').hidden = panoAmb === 'japandi' || !!room?.amb?.includes(panoAmb);
  panoRooms.querySelectorAll('[data-pano-room]').forEach((b) => {
    const p = panoData.logements[panoApt].pieces.find((x) => x.id === b.dataset.panoRoom);
    b.classList.toggle('has-amb', panoAmb !== 'japandi' && !!p?.amb?.includes(panoAmb));
  });
}
$('[data-pano-ambs]').addEventListener('click', async (e) => {
  const b = e.target.closest('[data-pano-amb]');
  if (!b) return;
  panoAmb = b.dataset.panoAmb;
  press($('[data-pano-ambs]'), 'data-pano-amb', panoAmb);
  await loadPanoData();
  if (!pano) { await startPano(panoApt, panoRoom); return; }
  applyAmbiance();
  pano.show(panoApt, panoRoom, { keepView: true });
});
async function renderPanoChips() {
  const d = await loadPanoData();
  panoRooms.innerHTML = d.logements[panoApt].pieces.map((p) => `<button type="button" data-pano-room="${p.id}" aria-pressed="false">${p.nom}</button>`).join('');
}
async function startPano(apt = panoApt, room = null) {
  panoApt = apt;
  press($('.visite-bar [data-pano-apt]').parentElement, 'data-pano-apt', apt);
  $('[data-pano-start]').hidden = true;
  panoEl.classList.add('is-loading');
  await renderPanoChips();
  const id = room || PANO_START[apt];
  panoRoom = id;
  applyAmbiance();
  if (!pano) {
    const { PanoViewer } = await import('./three/pano.js');
    pano = new PanoViewer(panoEl, {
      onRoom: (r) => { panoRoom = r.id; press(panoRooms, 'data-pano-room', r.id); $('[data-pano-title]').textContent = r.nom; applyAmbiance(); },
    });
    await pano.init(panoData, apt, id);
    panoEl.classList.add('is-ready');
  } else await pano.show(apt, id);
}
$('[data-pano-start]').addEventListener('click', () => startPano());
document.addEventListener('click', (e) => {
  const a = e.target.closest('[data-pano-apt]');
  if (a) { startPano(a.dataset.panoApt); return; }
  const r = e.target.closest('[data-pano-room]');
  if (r) startPano(panoApt, r.dataset.panoRoom);
});
renderPanoChips().catch(() => {});

/* ---------- Intérieurs : proposition Japandi économique (rendus Blender) ---------- */
const INTERIEURS = [
  ['int-l2_sejour', 'Logement 2 (F3) : séjour'],
  ['int-l2_cuisine', 'Logement 2 (F3) : repas et cuisine ouverte'],
  ['int-f3t_sejour', 'Logement 1 (F3 traversant) : séjour'],
  ['int-f3t_cuisine', 'Logement 1 (F3 traversant) : cuisine et table'],
  ['int-f3t_chambre', 'Logement 1 (F3 traversant) : chambre 2'],
];
const intGal = $('[data-interieurs]');
if (intGal) intGal.innerHTML = INTERIEURS.map(([f, t], i) => `<figure${i === 0 ? ' class="int-wide"' : ''}><img src="img/interieurs/${f}.webp" alt="${t}" loading="lazy" decoding="async" width="1800" height="1200"><figcaption>${t}</figcaption></figure>`).join('');

/* ---------- Plans ---------- */
const planSvg = $('[data-plan-svg]'), planInfo = $('[data-plan-info]');
function showPlan(id) {
  $$('[data-plan]').forEach((t) => {
    const sel = t.dataset.plan === id;
    t.setAttribute('aria-selected', String(sel));
    t.tabIndex = sel ? 0 : -1;
  });
  $('#panel-plan').setAttribute('aria-labelledby', `tab-${id}`);
  planSvg.innerHTML = planSVG(id);
  const t = TYPOLOGIES.find((x) => x.id === id);
  if (t) {
    planInfo.innerHTML = `<h3>${t.name}</h3><p class="where">${t.floors}, ${t.count} logements</p>
      <p class="surface">≈ ${t.surface}</p><p class="surface-l">surface des pièces</p>
      <ul>${t.pieces.map((p) => `<li>${p}</li>`).join('')}</ul>
      ${lotChips(id)}
      <a class="btn btn-solid" href="#contact">Demander ce plan</a>`;
  } else {
    // niveaux bas : surfaces du plan des surfaces du permis
    const N = {
      SS: ['Sous-sol', 'Parking à −3,06', '237,48 m²', ['6 places', 'Rampe d’accès depuis la rue', 'Local et gaines de désenfumage', 'Bâche à eau', 'Ascenseur et escalier vers les logements']],
      RDC: ['Commerces', 'Rez-de-chaussée', '238,60 m²', ['Deux vitrines sur rue', 'Commerce avant à +0,54, arrière à +1,08', 'Deux escaliers et deux ascenseurs vers la mezzanine', 'Hall d’entrée de la résidence', 'Rampe d’accès au parking']],
      MEZ: ['Commerces', 'Mezzanine à +3,60', '209,94 m²', ['Reliée au rez-de-chaussée par deux escaliers et deux ascenseurs', 'WC', 'Porte double sur une cour de 46,63 m² à +3,60', 'Vide sur le hall des logements']],
    }[id] || ['Commerces', 'Rez-de-chaussée et mezzanine', '', []];
    planInfo.innerHTML = `<h3>${N[0]}</h3><p class="where">${N[1]}</p>
      ${N[2] ? `<p class="surface">${N[2]}</p><p class="surface-l">surface au plan du permis</p>` : ''}
      <ul>${N[3].map((p) => `<li>${p}</li>`).join('')}</ul>
      ${id === 'SS' ? '' : lotChips('RDC')}
      <a class="btn btn-solid" href="#contact">Se renseigner</a>`;
  }
}
function lotChips(plan) {
  const L = LOTS.filter((l) => l.plan === plan);
  return `<p class="plan-lots-t">Les logements de ce type</p><ul class="plan-lots">${L.map((l) => `<li><button type="button" data-fiche="${l.id}" title="${l.etage}, ${STATUTS[l.statut].label}"><i style="background:${STATUTS[l.statut].css}"></i>${l.id}</button></li>`).join('')}</ul>`;
}
planInfo.addEventListener('click', (e) => { const b = e.target.closest('[data-fiche]'); if (b) fiche.open(b.dataset.fiche); });
const tabs = $('[data-plan-tabs]');
tabs.addEventListener('click', (e) => { const b = e.target.closest('[data-plan]'); if (b) showPlan(b.dataset.plan); });
tabs.addEventListener('keydown', (e) => {
  const list = $$('[data-plan]');
  const i = list.indexOf(document.activeElement);
  if (i < 0 || !['ArrowRight', 'ArrowLeft'].includes(e.key)) return;
  const n = list[(i + (e.key === 'ArrowRight' ? 1 : -1) + list.length) % list.length];
  n.focus(); showPlan(n.dataset.plan);
});
showPlan('L1');

/* ---------- Galerie ---------- */
const RENDERS = [
  ['rendus/a-34', 'Perspective depuis le boulevard'], ['rendus/a-front', 'Façade principale'],
  ['rendus/a-rdc', 'Commerces et revêtement aspect travertin'],
  ['rendus/bas-rue', 'Vitrines et entrée depuis le trottoir'], ['rendus/bas-commerce', 'Commerce sur rue'],
  ['rendus/bas-commerce_arr', 'Commerce arrière et escalier vers la mezzanine'], ['rendus/bas-mez', 'Mezzanine, vers les vitrines'],
  ['rendus/bas-mez_cour', 'Mezzanine, vers la cour'], ['rendus/bas-hall', 'Hall d’entrée des logements'],
  ['rendus/bas-parking', 'Parking du sous-sol'], ['rendus/bas-rampe', 'Rampe d’accès au parking'],
  ['interieurs/int-l2_sejour', 'Intérieur Japandi : séjour du F3'], ['interieurs/int-l2_cuisine', 'Intérieur Japandi : cuisine ouverte du F3'],
  ['interieurs/int-f3t_sejour', 'Intérieur Japandi : séjour du F3 traversant'], ['interieurs/int-f3t_cuisine', 'Intérieur Japandi : cuisine du F3 traversant'],
  ['interieurs/int-f3t_chambre', 'Intérieur Japandi : chambre du F3 traversant'],
];
const src = (n) => `img/${n}.webp`;
const gallery = $('[data-gallery]');
RENDERS.forEach(([n, alt], i) => {
  const li = document.createElement('li');
  li.innerHTML = `<button type="button" data-idx="${i}" aria-label="Agrandir : ${alt}"><img src="${src(n)}" alt="${alt}" loading="lazy" decoding="async" width="800" height="533"></button>`;
  gallery.append(li);
});
const lb = $('[data-lightbox]'), lbImg = $('[data-lightbox-img]'), lbCount = $('[data-lightbox-count]');
let lbIdx = 0;
const showLb = (i) => {
  lbIdx = (i + RENDERS.length) % RENDERS.length;
  const [n, alt] = RENDERS[lbIdx];
  lbImg.src = src(n);
  lbImg.alt = alt;
  lbCount.textContent = `${lbIdx + 1} / ${RENDERS.length}, ${alt}`;
};
gallery.addEventListener('click', (e) => { const b = e.target.closest('[data-idx]'); if (!b) return; showLb(+b.dataset.idx); lb.showModal(); });
function openGallery(i) { showLb(i); lb.showModal(); }
lb.addEventListener('click', (e) => {
  const nav = e.target.closest('[data-lb]');
  if (nav) showLb(lbIdx + +nav.dataset.lb);
  else if (e.target.closest('[data-lb-close]') || e.target === lb) lb.close();
});
lb.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowRight') showLb(lbIdx + 1);
  if (e.key === 'ArrowLeft') showLb(lbIdx - 1);
});

/* ---------- Conditions d'achat & chantier ---------- */
const fmtDA = (n) => `${n.toLocaleString('fr-FR')} DA`;
$$('[data-demo-note]').forEach((el) => { el.hidden = !CONFIG.demo; });
{
  const A = CONFIG.achat;
  const prix = (k) => (A.prixAPartirDe[k] ? `À partir de ${fmtDA(A.prixAPartirDe[k])}` : 'Prix sur demande');
  $('[data-achat-facts]').innerHTML = `
    <div><dt>Livraison prévue</dt><dd>${A.livraison}</dd></div>
    <div><dt>F3 traversant, 1er au 5e (≈ 102 m²)</dt><dd>${prix('L1')}</dd></div>
    <div><dt>F3 sur rue, 1er au 5e (≈ 64 m²)</dt><dd>${prix('L2')}</dd></div>
    <div><dt>F4, 6e et 7e (≈ 146 m²)</dt><dd>${prix('F4')}</dd></div>
    <div><dt>Commerces</dt><dd>${prix('commerce')}</dd></div>
    <div><dt>Promoteur</dt><dd>${CONFIG.promoteur}</dd></div>
    <div><dt>Autorisation</dt><dd>${A.permis}</dd></div>`;
  const shades = ['#2c3035', '#4a4f55', '#7d7566', '#b09d80', '#d6c4a5'];
  $('[data-ech-bar]').innerHTML = A.echeancier.map((e, i) => `<i style="flex:${e.part};background:${shades[i % shades.length]}"><b>${e.part} %</b></i>`).join('');
  let cum = 0;
  $('[data-ech-list]').innerHTML = A.echeancier.map((e, i) => {
    cum += e.part;
    return `<li><span class="ech-dot" style="background:${shades[i % shades.length]}"></span><span class="ech-main"><b>${e.etape}</b><small>${e.detail}</small></span><span class="ech-part">${e.part} %<small>cumul ${cum} %</small></span></li>`;
  }).join('');

  const steps = CONFIG.chantier;
  const done = steps.filter((s) => s.statut === 'fait').length + steps.filter((s) => s.statut === 'en-cours').reduce((a, s) => a + (s.avancement || 50) / 100, 0);
  const pct = Math.round((done / steps.length) * 100);
  $('[data-progress-label]').textContent = `Avancement global : ${pct} %`;
  $('[data-progress-bar]').style.width = `${pct}%`;
  const LBL = { fait: 'Terminé', 'en-cours': 'En cours', 'a-venir': 'À venir' };
  $('[data-timeline]').innerHTML = steps.map((st) => `
    <li class="tl-${st.statut}">
      <span class="tl-dot" aria-hidden="true"></span>
      <div class="tl-body">
        <p class="tl-date">${st.date}</p>
        <h3>${st.etape}</h3>
        <p class="tl-status">${LBL[st.statut]}${st.statut === 'en-cours' && st.avancement ? `, ${st.avancement} %` : ''}</p>
        ${st.statut === 'en-cours' && st.avancement ? `<span class="tl-bar"><i style="width:${st.avancement}%"></i></span>` : ''}
        ${st.photos?.length ? `<div class="tl-photos">${st.photos.map((ph) => `<img src="${ph}" alt="${st.etape}" loading="lazy">`).join('')}</div>` : ''}
      </div>
    </li>`).join('');
}

/* ---------- Bouton WhatsApp ---------- */
const waFab = $('[data-wa-fab]');
function waLink(extra = '') {
  const msg = `Bonjour, je souhaite des informations sur la ${CONFIG.nom}${extra}.`;
  return CONFIG.whatsapp ? `https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(msg)}` : '#contact';
}
waFab.href = waLink();
if (CONFIG.whatsapp) { waFab.target = '_blank'; waFab.rel = 'noopener'; }

/* ---------- Contact ---------- */
const form = $('[data-form]');
const formErr = $('[data-form-error]');
const formOk = $('[data-form-ok]');
$('[data-form-note]').textContent = CONFIG.formulaire.endpoint
  ? 'Votre demande nous parvient directement ; nous vous rappelons rapidement.'
  : CONFIG.whatsapp
    ? 'L’envoi ouvre WhatsApp avec votre demande pré-remplie.'
    : 'L’envoi ouvre votre messagerie avec votre demande pré-remplie.';
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  const missing = [];
  for (const [k, label] of [['nom', 'votre nom'], ['tel', 'votre téléphone']]) {
    const input = form.elements[k];
    const bad = !String(data[k] || '').trim();
    input.setAttribute('aria-invalid', String(bad));
    if (bad) missing.push(label);
  }
  if (missing.length) {
    formErr.hidden = false;
    formErr.textContent = `Indiquez ${missing.join(' et ')} pour que nous puissions vous rappeler.`;
    form.elements[missing[0] === 'votre nom' ? 'nom' : 'tel'].focus();
    return;
  }
  formErr.hidden = true;
  data.lot = form.dataset.lot || '';
  data.page = location.href;
  const text = [
    `Bonjour, je souhaite un rendez-vous pour la ${CONFIG.nom}.`,
    `Nom : ${data.nom}`, `Téléphone : ${data.tel}`, data.email ? `E-mail : ${data.email}` : '',
    `Intérêt : ${data.bien}`, data.lot ? `Lot : ${data.lot}` : '', data.message ? `Message : ${data.message}` : '',
  ].filter(Boolean).join('\n');
  if (CONFIG.formulaire.endpoint) {
    const btn = form.querySelector('[type=submit]');
    btn.disabled = true;
    try {
      await fetch(CONFIG.formulaire.endpoint, { method: 'POST', mode: 'no-cors', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(data) });
      formOk.hidden = false;
      formOk.textContent = `Merci ${data.nom.split(' ')[0]}, votre demande est envoyée. Nous vous rappelons au ${data.tel}.`;
      form.reset();
      setFormLot(null);
    } catch {
      formErr.hidden = false;
      formErr.textContent = 'L’envoi n’a pas abouti. Vérifiez votre connexion ou écrivez-nous sur WhatsApp.';
    } finally { btn.disabled = false; }
    return;
  }
  if (CONFIG.whatsapp) window.open(`https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
  else window.location.href = `mailto:${CONFIG.email}?subject=${encodeURIComponent(`Demande de rendez-vous, ${CONFIG.nom}`)}&body=${encodeURIComponent(text)}`;
});

function setFormLot(l) {
  const el = $('[data-form-lot]');
  form.dataset.lot = l ? l.id : '';
  el.hidden = !l;
  if (l) el.innerHTML = `Lot choisi : <b>${l.id}</b>, ${lotTitle(l)}, ${l.etage} <button class="link" type="button" data-lot-clear>retirer</button>`;
  waFab.href = waLink(l ? `, lot ${l.id} (${lotTitle(l)}, ${l.etage})` : '');
}
$('[data-form-lot]').addEventListener('click', (e) => { if (e.target.closest('[data-lot-clear]')) setFormLot(null); });

/* ---------- Fiche logement, « Ma sélection », adresses directes ---------- */
/* ---------- Vue depuis chaque étage (panoramas devant la façade, scène du quartier) ---------- */
const VUE_ETAGES = [['e1', '1er'], ['e2', '2e'], ['e3', '3e'], ['e4', '4e'], ['e5', '5e'], ['e6', '6e'], ['e7', '7e']];
const vueEl = $('[data-vue-viewer]'), vueFloors = $('[data-vue-floors]');
let vue = null, vueLevel = 'e5', vueSide = 'rue';
const vueData = { logements: { VUE: { pieces: VUE_ETAGES.map(([lv, n]) => ({
  id: `${lv}-rue`, nom: `${n} étage, côté boulevard`, img: `vue_${lv}-rue.webp`, regard: 0.5, liens: [],
})) } } };
vueFloors.innerHTML = VUE_ETAGES.map(([lv, n]) => `<button type="button" data-i18n data-vue-level="${lv}" aria-pressed="${lv === vueLevel}">${n.replace(/(er|e)$/, '<sup>$1</sup>')} étage</button>`).join('');
async function showVue(level = vueLevel, side = vueSide) {
  vueLevel = level; vueSide = side;
  press(vueFloors, 'data-vue-level', level);
  $('[data-vue-start]').hidden = true;
  vueEl.classList.add('is-loading');
  const id = `${level}-${side}`;
  if (!vue) {
    const { PanoViewer } = await import('./three/pano.js');
    vue = new PanoViewer(vueEl, { onRoom: (r) => { $('[data-vue-title]').textContent = r.nom; } });
    await vue.init(vueData, 'VUE', id);
    vueEl.classList.add('is-ready');
  } else await vue.show('VUE', id);
}
$('[data-vue-start]').addEventListener('click', () => showVue());
vueFloors.addEventListener('click', (e) => { const b = e.target.closest('[data-vue-level]'); if (b) showVue(b.dataset.vueLevel, vueSide); });
if (CONFIG.vuesEtages) $('[data-vue-block]').hidden = false;
function openFloorView(l) {
  setExplore(false);
  $('#vue-etage').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });
  showVue(l.level, 'rue');
}

const fiche = mountFiche({
  lots: LOTS, statuts: STATUTS, typologies: TYPOLOGIES, planSVG, fmtPrice,
  headerButton: $('[data-sel-open]'),
  onPano: (plan, room) => {
    setExplore(false);
    $('#visite').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });
    startPano(plan, room || null);
  },
  onVisit3D: (plan) => goVisit(null, plan),
  onPlan: (l) => openPlan(l),
  onRequest: (L) => requestLot(L),
  brochure: (l) => `brochures/trait-d-union-${l.id}${isAR ? '-ar' : ''}.pdf`,
  hasFloorView: (l) => CONFIG.vuesEtages && /^e[1-7]$/.test(l.level || ''),
  onFloorView: (l) => { fiche.close(); openFloorView(l); },
});
fiche.route({ initial: true });

/* ---------- Mode présentation et mode hors ligne ---------- */
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
mountPresentation({
  fiche,
  home: async () => { fiche.close(); await setExplore(false); window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' }); await pause(500); },
  moment: (m) => $(`[data-moment="${m}"]`)?.click(),
  highlightPlaque: (on) => $('[data-plaque]').classList.toggle('is-shown', on),
  explore: async (on) => { if (on) window.scrollTo({ top: 0 }); await setExplore(on); },
  selectLot: (id) => selectLot(id),
  go: async (sel) => { $(sel)?.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' }); await pause(800); },
  pano: (apt, room) => startPano(apt, room),
  ambiance: (a) => $(`[data-pano-amb="${a}"]`)?.click(),
  vue: (lv, side) => showVue(lv, side),
  vuesEtages: CONFIG.vuesEtages,
  walk: async () => { const v = await loadInterior('L1'); if (v && !v.touring) v.toggleTour(); },
  stopWalk: () => { if (intViewer?.touring) intViewer.stopTour(); },
});
// carte Google : remplacée par un lien quand la connexion manque
if (!navigator.onLine) {
  const m = $('[data-map]');
  m.replaceWith(Object.assign(document.createElement('p'), { className: 'map-off', textContent: 'La carte s’affiche avec une connexion internet.' }));
}
// outils de test : ?debug expose les visionneuses à la console
if (new URLSearchParams(location.search).has('debug')) window.__tdu = { get int() { return intViewer; }, get pano() { return pano; }, fiche };
