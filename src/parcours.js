// Parcours guidé de l'accueil : façade (photo) → étage en coupe → pièces, et vue de la rue.
// Les vues en coupe et les photos des pièces sont rendues depuis les appartements 3D
// (tools/render-tour.html) : les repères tombent exactement sur les pièces du plan.
// Les passages d'une vue à l'autre sont des zooms en fondu ; dès que des vidéos de transition
// existent (ex. générées avec Higgsfield), il suffit de les déclarer dans VIDEOS.

/**
 * Vidéos de transition (MP4 dans public/video/), lues dans le cadre de la vue en coupe.
 * Chaque vidéo d'entrée se termine sur l'image de la vue en coupe « jour » ; la vidéo de sortie
 * est la même, à l'envers. Vide = zoom en fondu. Elles ne servent qu'en ambiance « Jour ».
 * Aujourd'hui : survols filmés dans la maquette 3D (tools/render-tour.html, flightFrame).
 */
export const VIDEOS = {
  'facade>F6': 'video/f6-entree.mp4',
  'F6>facade': 'video/f6-sortie.mp4',
  'facade>F4': 'video/f4-entree.mp4',
  'F4>facade': 'video/f4-sortie.mp4',
};

/** Position des pièces sur les vues en coupe (en % de l'image), relevée par tools/render-tour.html. */
const PINS = {
  F6: { ch1: [29.02, 39.08], ch2: [40.35, 29.88], chp: [52.03, 20.9], sdb1: [30.57, 53.92], wc: [35.93, 47.07], cui: [38.28, 62.54], sej: [48.03, 47.33], sdb2: [61.07, 28.5], ch3: [59.15, 72.05], sal: [70.27, 57.73], ter: [45.63, 81.15] },
  F4: { ch1: [32.23, 47.2], ch2: [43.73, 37.56], sdb2: [52.8, 22.47], wc: [34.65, 59.49], sdb: [36.71, 64.81], cui: [42.83, 74.04], ch3: [54.31, 61.62], sal: [66.45, 50.42], bal: [46.43, 83.18] },
};

/** Pièces, dans l'ordre de la galerie. `photo` = une image de la pièce existe. */
const ROOMS = {
  F6: [
    { id: 'sal', name: 'Salon', photo: true },
    { id: 'sej', name: 'Séjour', photo: true },
    { id: 'cui', name: 'Cuisine', photo: true },
    { id: 'ter', name: 'Terrasse couverte', photo: true },
    { id: 'chp', name: 'Chambre parentale et dressing', short: 'Suite parentale', photo: true },
    { id: 'ch1', name: 'Chambre 1', photo: true },
    { id: 'ch2', name: 'Chambre 2', photo: true },
    { id: 'ch3', name: 'Chambre 3', photo: true },
    { id: 'sdb1', name: 'Salle de bain', short: 'Bain' },
    { id: 'sdb2', name: 'Salle de bain parentale', short: 'Bain' },
    { id: 'wc', name: 'WC' },
  ],
  F4: [
    { id: 'sal', name: 'Salon', photo: true },
    { id: 'cui', name: 'Cuisine', photo: true },
    { id: 'ch1', name: 'Chambre 1', photo: true },
    { id: 'ch2', name: 'Chambre 2', photo: true },
    { id: 'ch3', name: 'Chambre 3', photo: true },
    { id: 'bal', name: 'Balcon' },
    { id: 'sdb', name: 'Salle de bain', short: 'Bain' },
    { id: 'sdb2', name: 'Salle de bain 2', short: 'Bain' },
    { id: 'wc', name: 'WC' },
  ],
};

const IMG = 'img/parcours/';
const reduce = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/**
 * Monte le parcours dans `hero`.
 * opts : photoStage (élément de la photo), lots, statuts, fmtPrice, onVisit(room, apt), onRequest(lot), onPlan(lot), onLot(id)
 */
export function mountTour(hero, opts) {
  const { photoStage, lots, statuts, fmtPrice } = opts;
  const byId = new Map(lots.map((l) => [l.id, l]));
  const apts = lots.filter((l) => l.categorie === 'appartement');
  let state = 'facade', lot = null, moment = 'jour', busy = false, poiList = null;

  const root = document.createElement('div');
  root.className = 'tour';
  root.hidden = true;
  root.innerHTML = `
    <div class="tour-stage" data-t-stage>
      <div class="tour-frame" data-t-frame>
        <img class="tour-img" data-t-img alt="">
        <img class="tour-img tour-img-next" data-t-img2 alt="" aria-hidden="true">
        <video class="tour-film" data-t-film muted playsinline preload="none" aria-hidden="true"></video>
        <div class="tour-pins" data-t-pins></div>
      </div>
    </div>
    <ol class="tour-floors" data-t-floors aria-label="Choisir un étage"></ol>
    <section class="tour-lot" data-t-lot aria-live="polite"></section>
    <div class="tour-peek" data-t-peek hidden></div>
    <p class="tour-note" data-t-note></p>`;
  const rue = document.createElement('div');
  rue.className = 'tour-rue';
  rue.hidden = true;
  rue.innerHTML = `<div class="tour-rue-pins" data-r-pins></div>
    <section class="tour-rue-bar"><h2>Au pied de la résidence</h2><ul data-r-pois></ul></section>`;
  const nav = document.createElement('nav');
  nav.className = 'tour-nav seg';
  nav.setAttribute('aria-label', 'Parcours');
  nav.innerHTML = `<button type="button" data-go="facade" aria-pressed="true">Façade</button>
    <button type="button" data-go="etage" aria-pressed="false">Appartements</button>
    <button type="button" data-go="rue" aria-pressed="false">Rue</button>`;
  const drawer = document.createElement('dialog');
  drawer.className = 'tour-room';
  drawer.setAttribute('aria-label', 'Pièce');
  hero.append(root, rue, nav, drawer);

  const $ = (s, el = root) => el.querySelector(s);
  const img = $('[data-t-img]'), img2 = $('[data-t-img2]'), frame = $('[data-t-frame]'), film = $('[data-t-film]');
  const pinsEl = $('[data-t-pins]'), floorsEl = $('[data-t-floors]'), lotEl = $('[data-t-lot]'), peek = $('[data-t-peek]');
  const svg = () => photoStage.querySelector('svg');

  const coupe = (type) => `${IMG}${type.toLowerCase()}-coupe-${moment === 'jour' ? 'jour' : 'soir'}.webp`;
  const roomImg = (type, id, small) => `${IMG}${type.toLowerCase()}-${id}${small ? '-s' : ''}.webp`;
  // précharge la vue en coupe dès le survol d'un étage
  const preload = (src) => { const i = new Image(); i.src = src; return i.decode?.().catch(() => {}) ?? Promise.resolve(); };

  /* ---------- étages (colonne de droite) ---------- */
  floorsEl.innerHTML = apts.map((l) => `<li><button type="button" data-floor="${l.id}" aria-pressed="false">
      <span class="tf-n">${l.etage.replace(' étage', '')}</span><span class="tf-t">${l.id}, ${l.type}</span>
      <i class="tf-st" style="--st:${statuts[l.statut].css}" title="${statuts[l.statut].label}"></i></button></li>`).join('');
  floorsEl.addEventListener('click', (e) => { const b = e.target.closest('[data-floor]'); if (b) showLot(b.dataset.floor); });

  /* ---------- fiche du lot (en bas à gauche) ---------- */
  function renderLot(l) {
    const st = statuts[l.statut];
    lotEl.innerHTML = `
      <p class="tl-kicker">${l.etage}</p>
      <div class="tl-head"><span class="tl-id">${l.id}</span><div><h2>Appartement ${l.type}</h2>
        <span class="status-chip" style="--st:${st.css}">${st.label}</span></div></div>
      <p class="tl-facts">≈ ${l.surface} m², ${l.pieces} pièces dont ${l.chambres} chambres, ${l.exterieur.toLowerCase()}</p>
      <p class="tl-price">${fmtPrice(l.prix)}</p>
      <div class="tl-actions">
        <button class="btn btn-solid" type="button" data-t-act="visite">Visite 3D</button>
        <button class="btn btn-ghost" type="button" data-t-act="plan">Plan</button>
        <button class="btn btn-ghost" type="button" data-t-act="demande">Demander ce lot</button>
      </div>`;
    $('[data-t-note]').textContent = l.type === 'F4'
      ? 'Vue 3D d’illustration du plan réel ; les 5e, 6e et 7e étages ont le même plan. Mobilier proposé.'
      : 'Vue 3D d’illustration du plan réel ; les 3e et 4e étages ont le même plan. Mobilier proposé.';
    for (const b of floorsEl.querySelectorAll('[data-floor]')) b.setAttribute('aria-pressed', String(b.dataset.floor === l.id));
  }
  lotEl.addEventListener('click', (e) => {
    const b = e.target.closest('[data-t-act]');
    if (!b || !lot) return;
    const l = byId.get(lot);
    if (b.dataset.tAct === 'visite') opts.onVisit('sal', l.type);
    if (b.dataset.tAct === 'plan') opts.onPlan(l);
    if (b.dataset.tAct === 'demande') opts.onRequest(l);
  });

  /* ---------- repères des pièces ---------- */
  function renderPins(type) {
    pinsEl.innerHTML = ROOMS[type].map((r, i) => {
      const [x, y] = PINS[type][r.id] || [];
      if (x == null) return '';
      const label = r.short || r.name;
      return r.photo
        ? `<button type="button" class="tour-pin" data-room="${r.id}" style="left:${x}%;top:${y}%;--i:${i}" aria-label="${esc(r.name)} : voir la pièce"><span class="tp-dot"></span><span class="tp-name">${esc(label)}</span></button>`
        : `<span class="tour-pin is-minor" style="left:${x}%;top:${y}%;--i:${i}"><span class="tp-name">${esc(label)}</span></span>`;
    }).join('');
  }
  const showPeek = (btn) => {
    const l = byId.get(lot); const r = ROOMS[l.type].find((x) => x.id === btn.dataset.room);
    peek.innerHTML = `<img src="${roomImg(l.type, r.id, true)}" alt=""><p>${esc(r.name)}<small>Cliquez pour agrandir</small></p>`;
    peek.hidden = false;
    const rb = btn.getBoundingClientRect(), hb = root.getBoundingClientRect();
    let x = rb.left - hb.left + 22, y = rb.top - hb.top - 60;
    if (x + 250 > hb.width - 12) x = rb.left - hb.left - 262;
    peek.style.transform = `translate(${Math.round(x)}px, ${Math.round(Math.max(70, y))}px)`;
  };
  pinsEl.addEventListener('pointerover', (e) => { const b = e.target.closest('.tour-pin[data-room]'); if (b) showPeek(b); });
  pinsEl.addEventListener('focusin', (e) => { const b = e.target.closest('.tour-pin[data-room]'); if (b) showPeek(b); });
  pinsEl.addEventListener('pointerout', (e) => { if (e.target.closest('.tour-pin')) peek.hidden = true; });
  pinsEl.addEventListener('focusout', () => { peek.hidden = true; });
  pinsEl.addEventListener('click', (e) => { const b = e.target.closest('.tour-pin[data-room]'); if (b) { peek.hidden = true; openRoom(b.dataset.room); } });

  /* ---------- pièce agrandie ---------- */
  function openRoom(id) {
    const l = byId.get(lot);
    const list = ROOMS[l.type].filter((r) => r.photo);
    const r = list.find((x) => x.id === id) || list[0];
    drawer.innerHTML = `
      <figure class="tr-photo"><img src="${roomImg(l.type, r.id)}" alt="${esc(r.name)}, appartement ${l.type} (image d’illustration)"></figure>
      <div class="tr-body">
        <header><p class="tl-kicker">${l.id}, appartement ${l.type}, ${l.etage}</p><h2>${esc(r.name)}</h2>
          <button class="icon-btn tr-close" type="button" data-tr-close aria-label="Fermer">×</button></header>
        <div class="tr-actions">
          <button class="btn btn-solid" type="button" data-tr-visit="${r.id}">Visiter cette pièce en 3D</button>
          <button class="btn btn-ghost" type="button" data-tr-request>Demander ce lot</button>
        </div>
        <ul class="tr-thumbs">${list.map((x) => `<li><button type="button" data-tr-room="${x.id}" aria-pressed="${x.id === r.id}"><img src="${roomImg(l.type, x.id, true)}" alt="" loading="lazy"><span>${esc(x.short || x.name)}</span></button></li>`).join('')}</ul>
        <p class="fine">Image d’illustration, mobilier et finitions non contractuels.</p>
      </div>`;
    if (!drawer.open) drawer.showModal();
    drawer.querySelector(`[data-tr-room="${r.id}"]`)?.focus({ preventScroll: true });
  }
  drawer.addEventListener('click', (e) => {
    const l = byId.get(lot);
    if (e.target === drawer || e.target.closest('[data-tr-close]')) return drawer.close();
    const t = e.target.closest('[data-tr-room]');
    if (t) return openRoom(t.dataset.trRoom);
    const v = e.target.closest('[data-tr-visit]');
    if (v) { drawer.close(); opts.onVisit(v.dataset.trVisit, l.type); }
    if (e.target.closest('[data-tr-request]')) { drawer.close(); opts.onRequest(l); }
  });

  /* ---------- transitions ---------- */
  // zoom de la photo vers un rectangle (coordonnées écran du héros) ; null = retour au cadrage normal
  function zoomPhoto(box, { scale, cx = 0.5, cy = 0.5, ms = 900 } = {}) {
    const s = svg();
    if (!s) return;
    s.style.transition = reduce() ? 'none' : `transform ${ms}ms cubic-bezier(.6,0,.2,1)`;
    if (!box) { s.style.transform = ''; return; }
    const hb = hero.getBoundingClientRect();
    const k = scale ?? Math.min(3.2, (hb.height * 0.5) / box.height);
    const bx = box.left - hb.left + box.width / 2, by = box.top - hb.top + box.height / 2;
    s.style.transformOrigin = '0 0';
    s.style.transform = `translate(${hb.width * cx - bx * k}px, ${hb.height * cy - by * k}px) scale(${k})`;
  }
  const polyBox = (ids) => {
    const s = svg();
    const tr = s?.style.transform;
    if (s) { s.style.transition = 'none'; s.style.transform = ''; }
    const rs = ids.map((id) => photoStage.querySelector(`polygon[data-lot="${id}"]`)?.getBoundingClientRect()).filter(Boolean);
    if (s) { s.style.transform = tr; s.getBoundingClientRect(); }
    if (!rs.length) return null;
    const l = Math.min(...rs.map((r) => r.left)), t = Math.min(...rs.map((r) => r.top));
    const r = Math.max(...rs.map((x) => x.right)), b = Math.max(...rs.map((x) => x.bottom));
    return { left: l, top: t, width: r - l, height: b - t, right: r, bottom: b };
  };
  const filmSrc = (key) => (moment === 'jour' && !reduce() ? VIDEOS[key] || '' : '');
  // prépare la vidéo (chargement + première image) ; renvoie false si elle n'est pas lisible
  async function loadFilm(key) {
    const src = filmSrc(key);
    if (!src) return false;
    if (!film.src.endsWith(src)) { film.src = src; film.load(); }
    film.currentTime = 0;
    try {
      await Promise.race([
        new Promise((r, j) => { if (film.readyState >= 3) r(); else { film.oncanplay = r; film.onerror = j; } }),
        wait(2500).then(() => { throw new Error('lent'); }),
      ]);
      return true;
    } catch { return false; }
  }
  async function runFilm() {
    root.classList.add('is-film');
    try { await film.play(); } catch { root.classList.remove('is-film'); return false; }
    await new Promise((r) => { film.onended = r; setTimeout(r, 8000); });
    return true;
  }
  const endFilm = () => { root.classList.remove('is-film'); film.pause(); };

  function setState(s) {
    state = s;
    if (s === 'facade') delete hero.dataset.tour; else hero.dataset.tour = s;
    for (const b of nav.querySelectorAll('[data-go]')) b.setAttribute('aria-pressed', String(b.dataset.go === s));
    opts.onState?.(s);
  }

  async function enter(id) {
    const l = byId.get(id);
    if (!l || l.categorie !== 'appartement' || busy) return;
    busy = true;
    const ready = preload(coupe(l.type));
    const fromFacade = state === 'facade';
    if (state === 'rue') leaveRue(false);
    lot = id;
    renderLot(l);
    renderPins(l.type);
    img.src = coupe(l.type);
    img.alt = `Étage ${l.type} vu en coupe, sans plafond, avec le mobilier`;
    root.dataset.type = l.type;
    setState('etage');
    if (fromFacade && await loadFilm(`facade>${l.type}`)) {
      // survol filmé : la vidéo apparaît en fondu pendant que la photo zoome sur l'étage
      root.classList.add('is-film');
      root.hidden = false;
      root.classList.remove('is-in');
      root.getBoundingClientRect();
      zoomPhoto(polyBox([id]), { scale: 1.8, ms: 900 });
      const playing = runFilm();
      root.classList.add('is-in');
      await playing;
      await ready;
      endFilm();
      zoomPhoto(null, { ms: 0 });
      busy = false;
      return;
    }
    if (fromFacade) {
      zoomPhoto(polyBox([id]), { scale: 2.6, ms: 1000 });
      await Promise.all([ready, wait(reduce() ? 0 : 420)]);
    } else await ready;
    root.hidden = false;
    root.classList.remove('is-in');
    root.getBoundingClientRect();
    root.classList.add('is-in');
    await wait(reduce() ? 0 : 900);
    zoomPhoto(null, { ms: 0 });
    busy = false;
  }

  async function showLot(id) {
    const l = byId.get(id);
    if (!lot || state !== 'etage') return enter(id);
    const prev = byId.get(lot);
    lot = id;
    renderLot(l);
    if (prev.type !== l.type) {
      await preload(coupe(l.type));
      img2.src = coupe(l.type);
      frame.classList.add('is-swapping');
      await wait(reduce() ? 0 : 450);
      img.src = img2.src; root.dataset.type = l.type;
      renderPins(l.type);
      frame.classList.remove('is-swapping');
    } else {
      pinsEl.classList.remove('is-pulse'); pinsEl.getBoundingClientRect(); pinsEl.classList.add('is-pulse');
    }
  }

  async function toFacade() {
    if (state === 'facade' || busy) return;
    if (state === 'rue') { leaveRue(true); setState('facade'); return; }
    busy = true;
    if (drawer.open) drawer.close();
    const type = byId.get(lot).type;
    if (await loadFilm(`${type}>facade`)) {
      // survol à l'envers, puis fondu vers la photo qui revient de son zoom
      await runFilm();
      zoomPhoto(polyBox([lot]), { scale: 1.8, ms: 0 });
      root.classList.remove('is-in');
      setState('facade');
      await wait(60);
      zoomPhoto(null, { ms: 900 });
      await wait(520);
      endFilm();
      root.hidden = true;
      busy = false;
      return;
    }
    // la photo repart du zoom sur l'étage et revient au cadrage normal
    zoomPhoto(polyBox([lot]), { scale: 2.6, ms: 0 });
    root.classList.remove('is-in');
    setState('facade');
    await wait(reduce() ? 0 : 380);
    zoomPhoto(null, { ms: 1000 });
    await wait(reduce() ? 0 : 500);
    root.hidden = true;
    busy = false;
  }

  /* ---------- la rue ---------- */
  async function toRue() {
    if (state === 'rue' || busy) return;
    busy = true;
    if (state === 'etage') { root.classList.remove('is-in'); await wait(reduce() ? 0 : 400); root.hidden = true; }
    setState('rue');
    const box = polyBox(['C1', 'C2']);
    const narrow = window.innerWidth <= 860;
    zoomPhoto(box, { scale: Math.min(narrow ? 2.4 : 2.1, (hero.clientHeight * 0.42) / (box?.height || 1)), cx: narrow ? 0.5 : 0.56, cy: 0.5, ms: 1100 });
    await wait(reduce() ? 50 : 1100);
    renderRue();
    rue.hidden = false;
    rue.getBoundingClientRect();
    rue.classList.add('is-in');
    busy = false;
  }
  function leaveRue(animate) {
    rue.classList.remove('is-in');
    rue.hidden = true;
    zoomPhoto(null, { ms: animate ? 1000 : 0 });
  }
  function renderRue() {
    const hb = hero.getBoundingClientRect();
    const pins = ['C1', 'C2'].map((id) => {
      const p = photoStage.querySelector(`polygon[data-lot="${id}"]`);
      const l = byId.get(id);
      if (!p || !l) return '';
      const b = p.getBoundingClientRect();
      return `<button type="button" class="tour-pin rue-pin" data-lot="${id}" style="left:${b.left - hb.left + b.width / 2}px;top:${b.top - hb.top + b.height * 0.42}px">
        <span class="tp-dot"></span><span class="tp-name">Commerce ${id}<small>${statuts[l.statut].label}</small></span></button>`;
    }).join('');
    rue.querySelector('[data-r-pins]').innerHTML = pins;
    const ul = rue.querySelector('[data-r-pois]');
    const fill = (list) => {
      ul.innerHTML = list.slice(0, 5).map((p) => `<li><b>${esc(p.n)}</b><small>${p.d < 30 ? 'voisin immédiat' : `à ${Math.round(p.d / 10) * 10} m`}</small></li>`).join('');
    };
    if (poiList) fill(poiList);
    else {
      ul.innerHTML = '<li><b>Boulevard Wahrani Boumediene</b><small>Haï Seddikia, Oran</small></li>';
      fetch('assets/context/quartier.json').then((r) => r.json()).then((d) => { poiList = (d.pois || []).filter((p) => !/trait d.union/i.test(p.n)); fill(poiList); }).catch(() => {});
    }
  }
  rue.addEventListener('click', (e) => { const b = e.target.closest('[data-lot]'); if (b) opts.onLot?.(b.dataset.lot); });

  /* ---------- navigation ---------- */
  nav.addEventListener('click', (e) => {
    const b = e.target.closest('[data-go]');
    if (!b) return;
    if (b.dataset.go === 'facade') toFacade();
    if (b.dataset.go === 'etage') enter(lot || 'A3');
    if (b.dataset.go === 'rue') toRue();
  });
  hero.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && state !== 'facade' && !drawer.open && !document.querySelector('dialog[open]')) toFacade();
  });
  window.addEventListener('resize', () => {
    if (state === 'rue') { zoomPhoto(null, { ms: 0 }); rue.classList.remove('is-in'); rue.hidden = true; state = 'facade'; toRue(); }
  });

  return {
    enter, toFacade, toRue,
    get state() { return state; },
    preload(id) {
      const l = byId.get(id);
      if (l?.categorie !== 'appartement') return;
      preload(coupe(l.type));
      const src = filmSrc(`facade>${l.type}`);
      if (src && !film.src.endsWith(src)) { film.preload = 'auto'; film.src = src; film.load(); }
    },
    setMoment(m) {
      moment = m;
      if (state === 'etage' && lot) { const src = coupe(byId.get(lot).type); preload(src).then(() => { img.src = src; }); }
    },
    /** Retour immédiat à la façade (sans animation), ex. à l'ouverture du configurateur. */
    reset() {
      if (drawer.open) drawer.close();
      root.classList.remove('is-in'); root.hidden = true;
      leaveRue(false);
      setState('facade');
      busy = false;
    },
    setVisible(on) { nav.hidden = !on; },
  };
}
