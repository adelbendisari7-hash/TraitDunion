// Mode présentation (rendez-vous avec le promoteur ou un client) : parcours guidé du site en étapes,
// piloté au clavier (flèches, espace, Échap) ou par les boutons. Ouverture : ?presentation ou lien du pied de page.
// Mode hors ligne : enregistre tout le site dans le navigateur (service worker) pour présenter sans connexion.
import { t } from './i18n.js';

const $ = (s, r = document) => r.querySelector(s);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export function mountPresentation(ctx) {
  const ALL = [
    { titre: 'La résidence', texte: 'La façade retenue, calculée dans Blender dans le quartier réel : de jour, au coucher du soleil, puis de nuit.',
      run: async (s) => { await ctx.home(); for (const m of ['jour', 'soir', 'nuit']) { if (s.stopped) return; ctx.moment(m); await wait(3200); } } },
    { titre: 'La plaque d’immeuble', texte: 'Chaque étage, ses logements et leur disponibilité. Un clic ouvre l’étage dans la maquette 3D.',
      run: async () => { await ctx.home(); ctx.moment('jour'); ctx.highlightPlaque(true); } },
    { titre: 'La maquette 3D', texte: 'L’immeuble dans son quartier, à l’heure et à la météo de son choix. Les logements disponibles apparaissent en couleur.',
      run: async () => { ctx.highlightPlaque(false); await ctx.explore(true); } },
    { titre: 'Un logement en un geste', texte: 'Un clic sur un logement ouvre sa fiche : surface, plan, statut et prix.',
      run: async () => { await ctx.explore(true); await ctx.selectLot('3-1'); } },
    { titre: 'La fiche complète', texte: 'Photos, plan, pièces et orientation. La fiche se partage par un lien direct, sur WhatsApp, et s’ajoute à « Ma sélection » pour comparer.',
      run: async () => { await ctx.explore(false); ctx.fiche.open('3-1', { push: false, modal: false }); } },
    { titre: 'La visite à 360°', texte: 'Chaque pièce photographiée à 360°. On se déplace d’une pièce à l’autre avec les flèches.',
      run: async () => { ctx.fiche.close(); await ctx.go('#visite'); await ctx.pano('L1', 'l1-sejour'); } },
    { titre: 'Trois ambiances', texte: 'Japandi, contemporain ou méditerranéen : le même séjour, trois propositions d’aménagement.',
      run: async (s) => { await ctx.go('#visite'); await ctx.pano('L1', 'l1-sejour'); for (const a of ['contemporain', 'mediterraneen', 'japandi']) { await wait(3500); if (s.stopped) return; ctx.ambiance(a); } } },
    { titre: 'La vue depuis chaque étage', texte: 'Devant la façade, côté boulevard, à hauteur d’yeux, du 1er au 7e étage.',
      run: async () => { await ctx.go('#vue-etage'); await ctx.vue('e5', 'rue'); } },
    { titre: 'Marcher dans le logement', texte: 'La maquette meublée se parcourt à pied, pièce par pièce, et dans tout l’immeuble par l’escalier.',
      run: async () => { await ctx.go('[data-visite-title]'); await ctx.walk(); } },
    { titre: 'Les plans', texte: 'Plans cotés de chaque type de logement, avec la liste des logements correspondants et leur fiche.',
      run: async () => { ctx.stopWalk(); await ctx.go('#plans'); } },
    { titre: 'Acheter sur plans', texte: 'L’échéancier légal de la vente sur plans, l’avancement du chantier et les prestations.',
      run: async () => { await ctx.go('#achat'); } },
    { titre: 'Étude et présentation : Bendi Consult', texte: 'Programme, maquette 3D, visites virtuelles, brochures et panneau de chantier. Assistance, expertise et conseils stratégiques.',
      run: async () => { await ctx.go('#bendi'); } },
  ];
  const STEPS = ALL.filter((s) => ctx.vuesEtages || s.titre !== 'La vue depuis chaque étage');

  const ui = document.createElement('div');
  ui.className = 'presenter'; ui.hidden = true; ui.setAttribute('role', 'region'); ui.setAttribute('aria-label', t('Mode présentation'));
  ui.innerHTML = `
    <div class="pr-progress" aria-hidden="true"><i></i></div>
    <div class="pr-body">
      <p class="pr-count"></p>
      <h2 class="pr-title"></h2>
      <p class="pr-text"></p>
    </div>
    <div class="pr-nav">
      <button type="button" class="pr-btn" data-pr="prev" aria-label="${t('Précédent')}">‹</button>
      <button type="button" class="pr-btn pr-next" data-pr="next" aria-label="${t('Suivant')}">›</button>
      <button type="button" class="pr-quit" data-pr="quit">${t('Quitter la présentation')}</button>
    </div>`;
  document.body.append(ui);
  let i = -1, state = null;

  async function show(n) {
    if (n < 0 || n >= STEPS.length) return;
    if (state) state.stopped = true;
    state = { stopped: false };
    i = n;
    const st = STEPS[i];
    $('.pr-count', ui).textContent = `${i + 1} / ${STEPS.length}`;
    $('.pr-title', ui).textContent = t(st.titre);
    $('.pr-text', ui).textContent = t(st.texte);
    $('.pr-progress i', ui).style.width = `${((i + 1) / STEPS.length) * 100}%`;
    $('[data-pr="prev"]', ui).disabled = i === 0;
    $('[data-pr="next"]', ui).disabled = i === STEPS.length - 1;
    try { await st.run(state); } catch (e) { console.warn('présentation', e); }
  }
  function start() {
    ui.hidden = false;
    document.body.classList.add('is-presenting');
    document.documentElement.requestFullscreen?.().catch(() => {});
    show(0);
  }
  function stop() {
    if (state) state.stopped = true;
    ui.hidden = true;
    document.body.classList.remove('is-presenting');
    ctx.highlightPlaque(false); ctx.stopWalk();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  }
  ui.addEventListener('click', (e) => {
    const b = e.target.closest('[data-pr]');
    if (!b) return;
    if (b.dataset.pr === 'next') show(i + 1);
    else if (b.dataset.pr === 'prev') show(i - 1);
    else stop();
  });
  document.addEventListener('keydown', (e) => {
    if (ui.hidden || e.target.closest('input, textarea, select')) return;
    const rtl = document.dir === 'rtl';
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { e.preventDefault(); show(i + (rtl && e.key === 'ArrowRight' ? -1 : 1)); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); show(i + (rtl && e.key === 'ArrowLeft' ? 1 : -1)); }
    else if (e.key === 'Escape' && !document.querySelector('dialog[open]')) stop();
  }, true);
  document.addEventListener('click', (e) => { if (e.target.closest('[data-presentation]')) { e.preventDefault(); start(); } });
  if (new URLSearchParams(location.search).has('presentation')) setTimeout(start, 600);

  /* ---------- mode hors ligne ---------- */
  const offBtn = $('[data-offline]'), offOut = $('[data-offline-status]');
  const swOk = 'serviceWorker' in navigator && window.isSecureContext && import.meta.env.PROD;
  if (swOk) {
    navigator.serviceWorker.register('sw.js').catch(() => {});
    navigator.serviceWorker.addEventListener('message', (e) => {
      const d = e.data || {};
      if (d.type === 'progression') offOut.textContent = t('Enregistrement : {p} %', { p: Math.round((d.done / d.total) * 100) });
      if (d.type === 'termine') {
        offOut.textContent = d.failed ? t('Enregistré, sauf {n} fichier(s) : relancez avec une connexion.', { n: d.failed }) : t('Site disponible hors ligne');
        try { localStorage.setItem('tdu-hors-ligne', new Date().toISOString()); } catch {}
        offBtn.disabled = false;
      }
    });
    try { if (localStorage.getItem('tdu-hors-ligne')) offOut.textContent = t('Site disponible hors ligne'); } catch {}
  }
  offBtn?.addEventListener('click', async () => {
    if (!swOk) { offOut.textContent = t('Disponible une fois le site ouvert depuis son adresse sécurisée (https) ou depuis cet ordinateur (localhost).'); return; }
    offBtn.disabled = true;
    offOut.textContent = t('Enregistrement : {p} %', { p: 0 });
    const reg = await navigator.serviceWorker.ready;
    reg.active.postMessage('tout-telecharger');
  });
  return { start, stop };
}
