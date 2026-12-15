// Fiche d'un logement (ouvrable par lien direct #logement-<id>) et « Ma sélection »
// (favoris, comparaison, partage par lien #selection-<id>,<id>).
import { t, fmtNum } from './i18n.js';

const $ = (s, r = document) => r.querySelector(s);
const KEY = 'tdu-favoris';
export const favs = {
  get() { try { return new Set(JSON.parse(localStorage.getItem(KEY) || '[]')); } catch { return new Set(); } },
  set(v) { localStorage.setItem(KEY, JSON.stringify([...v])); window.dispatchEvent(new CustomEvent('tdu-fav')); },
  toggle(id) { const f = this.get(); f.has(id) ? f.delete(id) : f.add(id); this.set(f); return f.has(id); },
};

// photos calculées dans Blender (tools/blender-v3/render_photos.py) : [fichier, pièce du 360°, légende]
export const PHOTOS = {
  L1: [['l_l1-sejour', 'l1-sejour', 'Séjour sur l’arrière'], ['l_l1-cuisine', 'l1-cuisine', 'Cuisine et coin repas'], ['l_l1-ch-1', 'l1-ch-1', 'Chambre 1 sur rue'], ['l_l1-ch-2', 'l1-ch-2', 'Chambre 2 sur l’arrière'], ['l_l1-salle-de-bain', 'l1-salle-de-bain', 'Salle de bain']],
  L2: [['l_l2-sejour', 'l2-sejour', 'Séjour sur rue'], ['l_l2-cuisine-ouverte', 'l2-cuisine-ouverte', 'Cuisine ouverte sur le séjour'], ['l_l2-ch-1', 'l2-ch-1', 'Chambre 1'], ['l_l2-sdb', 'l2-sdb', 'Salle de bain']],
  F4: [['f4_l1-salon', 'l1-salon', 'Salon'], ['f4_l1-cuisine', 'l1-cuisine', 'Cuisine'], ['f4_l1-ch-1', 'l1-ch-1', 'Chambre 1']],
};
const photoSrc = (f) => `img/photos/${f}.webp`;
const ORIENT = {
  L1: 'Traversant : rue à l’ouest, arrière à l’est',
  L2: 'Sur rue, à l’ouest (soleil l’après-midi)',
  F4: 'Rue à l’ouest et arrière à l’est, balcon',
};
const TITRES = { L1: 'Appartement F3 traversant', L2: 'Appartement F3 sur rue', F4: 'Appartement F4 avec balcon' };
export const lotName = (l) => (l.categorie === 'appartement' ? t(TITRES[l.plan] || `Appartement ${l.type}`) : t(l.nom));
export const lotWhere = (l) => t('Lot {id}, {etage}', { id: l.id, etage: t(l.etage) });
export const lotUrl = (id) => `${location.origin}${location.pathname}${location.search}#logement-${id}`;
const heart = (on) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.2C1.5 8.2 3.4 4.5 7 4.5c2 0 3.4 1.1 5 3 1.6-1.9 3-3 5-3 3.6 0 5.5 3.7 4.3 6.8-1.8 4.6-9.3 9.2-9.3 9.2z" fill="${on ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>`;
const shareIco = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3.5M7.5 8 12 3.5 16.5 8M5 12.5V20h14v-7.5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';

export function mountFiche(opts) {
  const { lots, statuts, typologies, planSVG, fmtPrice } = opts;
  const byId = new Map(lots.map((l) => [l.id, l]));
  const typo = (l) => typologies.find((x) => x.id === l.plan);

  /* ---------- éléments ---------- */
  const dlg = document.createElement('dialog');
  dlg.className = 'fiche'; dlg.setAttribute('aria-labelledby', 'fiche-title');
  document.body.append(dlg);
  const sel = document.createElement('dialog');
  sel.className = 'fiche selection'; sel.setAttribute('aria-labelledby', 'sel-title');
  document.body.append(sel);
  let current = null, pushed = false;

  /* ---------- fiche ---------- */
  function photosHTML(l) {
    const list = PHOTOS[l.plan];
    if (!list) return `<figure class="fiche-hero"><img src="img/photo/jour.webp" alt="${t('Façade de la résidence sur le boulevard')}"></figure>`;
    return `<div class="fiche-gallery" data-gallery tabindex="0" aria-label="${t('Photos du logement')}">
      ${list.map(([f, room, cap], i) => `<figure><img src="${photoSrc(f)}" alt="${t(cap)}" ${i ? 'loading="lazy"' : ''} width="1800" height="1200">
        <figcaption><span>${t(cap)}</span><button class="link" type="button" data-pano="${room}">${t('Voir cette pièce en 360°')}</button></figcaption></figure>`).join('')}
    </div>
    <div class="fiche-dots" aria-hidden="true">${list.map((_, i) => `<i${i ? '' : ' class="on"'}></i>`).join('')}</div>`;
  }

  function render(l) {
    const st = statuts[l.statut];
    const ty = typo(l);
    const fav = favs.get().has(l.id);
    const facts = [
      ['Surface', l.surface ? `≈ ${fmtNum(l.surface)} m²` : t('Sur demande')],
      ['Étage', t(l.etage)],
      l.pieces && ['Pièces', l.pieces],
      l.chambres && ['Chambres', l.chambres],
      l.sdb && ['Salles de bain', l.sdb],
      ORIENT[l.plan] && ['Orientation', t(ORIENT[l.plan])],
    ].filter(Boolean);
    dlg.innerHTML = `
      <button class="icon-btn fiche-close" type="button" data-close aria-label="${t('Fermer')}">×</button>
      <div class="fiche-scroll">
        ${photosHTML(l)}
        <header class="fiche-head">
          <p class="fiche-ref">${lotWhere(l)}</p>
          <h2 id="fiche-title">${lotName(l)}</h2>
          <div class="fiche-meta">
            <span class="status-chip" style="--st:${st.css}">${t(st.label)}</span>
            <span class="fiche-price">${fmtPrice(l.prix)}</span>
          </div>
        </header>
        ${l.visite ? `<div class="fiche-visits">
          <button class="btn btn-solid" type="button" data-act="pano">${t('Visite 360°')}</button>
          <button class="btn btn-ghost" type="button" data-act="visite3d">${t('Visite 3D')}</button>
          ${opts.hasFloorView?.(l) ? `<button class="btn btn-ghost" type="button" data-act="vue">${t('Vue depuis l’étage')}</button>` : ''}
        </div>` : ''}
        <dl class="fiche-facts">${facts.map(([k, v]) => `<div><dt>${t(k)}</dt><dd>${v}</dd></div>`).join('')}</dl>
        ${l.plan ? `<section class="fiche-sec"><h3>${t('Plan')}</h3>
          <button class="fiche-plan" type="button" data-act="plan" aria-label="${t('Agrandir le plan')}">${planSVG(l.plan)}</button></section>` : ''}
        ${ty ? `<section class="fiche-sec"><h3>${t('Pièces')}</h3><ul class="fiche-rooms">${ty.pieces.map((p) => `<li>${t(p)}</li>`).join('')}</ul></section>` : ''}
        ${opts.brochure?.(l) ? `<a class="fiche-brochure" href="${opts.brochure(l)}" download>${t('Télécharger la brochure (PDF)')}</a>` : ''}
        <p class="fine fiche-fine">${t('Surfaces relevées sur les plans de l’architecte. Visuels et aménagements non contractuels.')}</p>
      </div>
      <footer class="fiche-foot">
        <button class="icon-btn fiche-fav" type="button" data-act="fav" aria-pressed="${fav}" aria-label="${fav ? t('Retirer de ma sélection') : t('Ajouter à ma sélection')}" title="${fav ? t('Retirer de ma sélection') : t('Ajouter à ma sélection')}">${heart(fav)}</button>
        <button class="icon-btn" type="button" data-act="share" aria-label="${t('Partager ce logement')}" title="${t('Partager ce logement')}">${shareIco}</button>
        <button class="btn btn-solid fiche-cta" type="button" data-act="demande">${t('Demander ce logement')}</button>
        <div class="share-pop" data-share-pop hidden></div>
      </footer>`;
    wireGallery(dlg);
  }

  function wireGallery(root) {
    const g = $('[data-gallery]', root);
    if (!g) return;
    const dots = [...root.querySelectorAll('.fiche-dots i')];
    g.addEventListener('scroll', () => {
      const i = Math.round(Math.abs(g.scrollLeft) / g.clientWidth);
      dots.forEach((d, k) => d.classList.toggle('on', k === i));
    }, { passive: true });
    g.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const dir = (e.key === 'ArrowRight' ? 1 : -1) * (document.dir === 'rtl' ? -1 : 1);
      g.scrollBy({ left: dir * g.clientWidth, behavior: 'smooth' });
      e.preventDefault();
    });
  }

  function open(id, { push = true, modal = true } = {}) {
    const l = byId.get(id);
    if (!l) return;
    current = l;
    render(l);
    if (sel.open) sel.close();
    if (dlg.open && dlg.matches(':modal') !== modal) dlg.close();
    if (!dlg.open) { if (modal) dlg.showModal(); else dlg.show(); }
    $('.fiche-scroll', dlg).scrollTop = 0;
    const h = `#logement-${id}`;
    if (location.hash !== h) {
      if (push) { history.pushState({ fiche: id }, '', h); pushed = true; } else history.replaceState(null, '', h);
    }
    opts.onOpen?.(l);
  }
  function clearHash() {
    if (!/^#(logement|selection)-/.test(location.hash)) return;
    if (pushed) { pushed = false; history.back(); } else history.replaceState(null, '', location.pathname + location.search);
  }
  function close() { if (dlg.open) dlg.close(); }
  dlg.addEventListener('close', () => { current = null; if (!sel.open) clearHash(); });
  dlg.addEventListener('click', (e) => { if (e.target === dlg) close(); });

  async function share(l, pop) {
    const url = l ? lotUrl(l.id) : selUrl();
    const text = l
      ? t('Résidence Trait d’Union, Oran : {nom}, {where}, ≈ {s} m².', { nom: lotName(l), where: lotWhere(l), s: l.surface ?? '—' })
      : t('Résidence Trait d’Union, Oran : ma sélection de logements.');
    if (navigator.share) {
      try { await navigator.share({ title: t('Résidence Trait d’Union'), text, url }); return; } catch (e) { if (e.name === 'AbortError') return; }
    }
    pop.hidden = !pop.hidden;
    pop.innerHTML = `
      <a class="share-wa" href="https://wa.me/?text=${encodeURIComponent(`${text}\n${url}`)}" target="_blank" rel="noopener">${t('Envoyer par WhatsApp')}</a>
      <button type="button" data-copy="${url}">${t('Copier le lien')}</button>`;
  }
  document.addEventListener('click', async (e) => {
    const c = e.target.closest('[data-copy]');
    if (!c) return;
    try { await navigator.clipboard.writeText(c.dataset.copy); c.textContent = t('Lien copié'); }
    catch { prompt(t('Copiez ce lien :'), c.dataset.copy); }
  });

  dlg.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b || !current) return;
    const l = current;
    if (b.hasAttribute('data-close')) return close();
    if (b.dataset.pano) { close(); opts.onPano(l.plan, b.dataset.pano); return; }
    switch (b.dataset.act) {
      case 'pano': close(); opts.onPano(l.plan); break;
      case 'visite3d': close(); opts.onVisit3D(l.plan); break;
      case 'vue': opts.onFloorView?.(l); break;
      case 'plan': opts.onPlan(l); break;
      case 'fav': favs.toggle(l.id); render(l); break;
      case 'share': share(l, $('[data-share-pop]', dlg)); break;
      case 'demande': close(); opts.onRequest([l]); break;
      default:
    }
  });

  /* ---------- ma sélection ---------- */
  let shared = null; // lots d'un lien partagé
  const selUrl = () => `${location.origin}${location.pathname}${location.search}#selection-${[...(shared || favs.get())].join(',')}`;

  function renderSel() {
    const ids = [...(shared || favs.get())].filter((id) => byId.has(id));
    const L = ids.map((id) => byId.get(id));
    const thumb = (l) => (PHOTOS[l.plan] ? photoSrc(PHOTOS[l.plan][0][0]) : 'img/photo/jour.webp');
    const row = (label, f) => `<tr><th scope="row">${t(label)}</th>${L.map((l) => `<td>${f(l) ?? '—'}</td>`).join('')}</tr>`;
    sel.innerHTML = `
      <button class="icon-btn fiche-close" type="button" data-close aria-label="${t('Fermer')}">×</button>
      <div class="fiche-scroll">
        <header class="fiche-head sel-head">
          <h2 id="sel-title">${shared ? t('Sélection partagée') : t('Ma sélection')}</h2>
          <p class="fiche-ref">${L.length ? t('{n} logement(s)', { n: L.length }) : ''}</p>
        </header>
        ${L.length ? `<ul class="sel-list">${L.map((l) => `
          <li>
            <button class="sel-item" type="button" data-open="${l.id}">
              <img src="${thumb(l)}" alt="" loading="lazy" width="1800" height="1200">
              <span><b>${lotName(l)}</b><small>${lotWhere(l)}${l.surface ? `, ≈ ${l.surface} m²` : ''}</small>
              <small class="sel-st"><i style="background:${statuts[l.statut].css}"></i>${t(statuts[l.statut].label)}</small></span>
            </button>
            ${shared ? '' : `<button class="icon-btn" type="button" data-remove="${l.id}" aria-label="${t('Retirer {id} de ma sélection', { id: l.id })}">×</button>`}
          </li>`).join('')}</ul>` : `<p class="sel-empty">${t('Votre sélection est vide. Ouvrez la fiche d’un logement et touchez le cœur pour l’ajouter : vous pourrez ensuite comparer les logements et envoyer votre sélection.')}</p>`}
        ${L.length > 1 ? `<section class="fiche-sec"><h3>${t('Comparer')}</h3><div class="sel-table"><table class="compare">
          <thead><tr><th></th>${L.map((l) => `<th scope="col">${l.id}</th>`).join('')}</tr></thead><tbody>
          ${row('Type', (l) => (l.categorie === 'appartement' ? l.type : t('Commerce')))}
          ${row('Étage', (l) => t(l.etage))}
          ${row('Surface', (l) => (l.surface ? `≈ ${l.surface} m²` : t('Sur demande')))}
          ${row('Chambres', (l) => l.chambres)}
          ${row('Salles de bain', (l) => l.sdb)}
          ${row('Orientation', (l) => (ORIENT[l.plan] ? t(ORIENT[l.plan]) : null))}
          ${row('Statut', (l) => t(statuts[l.statut].label))}
          ${row('Prix', (l) => fmtPrice(l.prix))}
          </tbody></table></div></section>` : ''}
      </div>
      ${L.length ? `<footer class="fiche-foot">
        ${shared ? `<button class="btn btn-ghost" type="button" data-keep>${t('Enregistrer dans ma sélection')}</button>`
          : `<button class="icon-btn" type="button" data-sel-share aria-label="${t('Partager ma sélection')}" title="${t('Partager ma sélection')}">${shareIco}</button>`}
        <button class="btn btn-solid fiche-cta" type="button" data-sel-request>${L.length > 1 ? t('Demander ces logements') : t('Demander ce logement')}</button>
        <div class="share-pop" data-share-pop hidden></div>
      </footer>` : ''}`;
  }

  function openSel(ids = null, { push = true } = {}) {
    shared = ids;
    renderSel();
    if (dlg.open) dlg.close();
    if (!sel.open) sel.showModal();
    const h = ids ? `#selection-${ids.join(',')}` : '';
    if (h && location.hash !== h) { history.replaceState(null, '', h); pushed = false; }
    if (!h && push) { /* la sélection personnelle n'a pas d'adresse propre */ }
  }
  sel.addEventListener('close', () => { if (shared) { shared = null; clearHash(); } });
  sel.addEventListener('click', (e) => {
    if (e.target === sel) return sel.close();
    const b = e.target.closest('button');
    if (!b) return;
    if (b.hasAttribute('data-close')) return sel.close();
    if (b.dataset.open) { const s = shared; sel.close(); shared = null; open(b.dataset.open); if (s) pushed = false; return; }
    if (b.dataset.remove) { const f = favs.get(); f.delete(b.dataset.remove); favs.set(f); renderSel(); return; }
    if (b.hasAttribute('data-keep')) { const f = favs.get(); shared.forEach((id) => f.add(id)); favs.set(f); shared = null; history.replaceState(null, '', location.pathname + location.search); renderSel(); return; }
    if (b.hasAttribute('data-sel-share')) return share(null, $('[data-share-pop]', sel));
    if (b.hasAttribute('data-sel-request')) { const L = [...(shared || favs.get())].map((id) => byId.get(id)).filter(Boolean); sel.close(); opts.onRequest(L); }
  });

  /* ---------- bouton d'en-tête ---------- */
  const btn = opts.headerButton;
  const count = () => {
    const n = favs.get().size;
    const c = $('[data-sel-count]', btn);
    c.textContent = n; c.hidden = n === 0;
    btn.setAttribute('aria-label', n ? t('Ma sélection : {n} logement(s)', { n }) : t('Ma sélection'));
  };
  btn?.addEventListener('click', () => openSel());
  window.addEventListener('tdu-fav', count);
  window.addEventListener('storage', (e) => { if (e.key === KEY) count(); });
  if (btn) count();

  /* ---------- adresses directes ---------- */
  function route({ initial = false } = {}) {
    const h = decodeURIComponent(location.hash.slice(1));
    let m;
    if ((m = h.match(/^logement-(.+)$/)) && byId.has(m[1])) { if (current?.id !== m[1]) open(m[1], { push: false }); if (initial) pushed = false; return true; }
    if ((m = h.match(/^selection-(.+)$/))) { openSel(m[1].split(',').filter((id) => byId.has(id))); return true; }
    if (dlg.open) dlg.close();
    if (sel.open && shared) sel.close();
    return false;
  }
  window.addEventListener('popstate', () => { pushed = false; route(); });
  window.addEventListener('hashchange', () => route());

  return { open, close, openSel, route, isOpen: () => dlg.open || sel.open };
}
