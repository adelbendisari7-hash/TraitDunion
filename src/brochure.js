// Brochure A4 d'un lot : brochure.html?lot=3-2 (imprimée en PDF par tools/brochures.mjs).
import QRCode from 'qrcode';
import { CONFIG } from './config.js';
import { LOTS, STATUTS, POINTS_FORTS } from './lots.js';
import { TYPOLOGIES } from './three/apartment-data.js';
import { planSVG } from './plans.js';
import { PHOTOS, lotName } from './fiche.js';
import { t, applyDocument, isAR, fmtNum } from './i18n.js';

applyDocument();
const params = new URLSearchParams(location.search);
const lot = LOTS.find((l) => l.id === params.get('lot')) || LOTS.find((l) => l.id === '3-1');
const url = params.get('url') || CONFIG.siteUrl || '';
const ty = TYPOLOGIES.find((x) => x.id === lot.plan);
const ORIENT = { L1: 'Traversant : rue à l’ouest, arrière à l’est', L2: 'Sur rue, à l’ouest (soleil l’après-midi)', F4: 'Rue à l’ouest et arrière à l’est, balcon' };
const PRESTATIONS = [
  'Chauffage central par radiateurs dans chaque pièce', 'Climatisation individuelle par split mural', 'Gaz de ville et eau chaude sanitaire',
  'Éclairage encastré par spots', 'Ascenseur desservant tous les niveaux', 'Parking en sous-sol, accès par rampe',
  'Colonne sèche et désenfumage', 'Terrasse en toiture',
];
const price = lot.prix ? `${fmtNum(lot.prix)} DA` : t('Prix sur demande');
const where = t('Lot {id}, {etage}', { id: lot.id, etage: t(lot.etage) });
const sup = (s) => s.replace(/(\d)(er|e)\b/g, '$1<sup>$2</sup>');
const bendi = (v = 'clair') => `<img class="b-bendi" src="img/bendi/lockup-${v}.webp" alt="Bendi Consult">`;
const foot = (n) => `<footer class="b-foot"><span>${t('Résidence Trait d’Union')}, ${sup(t(lot.etage))}, ${t('lot')} ${lot.id}</span><span>${t('Document non contractuel')}</span><span>${n}</span></footer>`;

async function qr() {
  if (!url) return '';
  const target = `${url.replace(/\/$/, '')}/#logement-${lot.id}`;
  const svg = await QRCode.toString(target, { type: 'svg', margin: 0, color: { dark: '#2c3035', light: '#0000' } });
  return `<figure class="b-qr">${svg}<figcaption>${t('Scannez pour visiter ce logement en 360° et en 3D')}</figcaption></figure>`;
}

async function render() {
  const photos = PHOTOS[lot.plan] || [];
  const facts = [
    ['Surface', lot.surface ? `≈ ${fmtNum(lot.surface)} m²` : t('Sur demande')],
    ['Étage', sup(t(lot.etage))],
    lot.pieces && ['Pièces', lot.pieces], lot.chambres && ['Chambres', lot.chambres], lot.sdb && ['Salles de bain', lot.sdb],
    ORIENT[lot.plan] && ['Orientation', t(ORIENT[lot.plan])],
  ].filter(Boolean);
  const total = photos.length ? 4 : 3;
  const ech = CONFIG.achat.echeancier;
  const shades = ['#2c3035', '#4a4f55', '#7d7566', '#b09d80', '#d6c4a5'];
  const vue = CONFIG.vuesEtages && /^e[1-7]$/.test(lot.level || '') ? `img/photos/vue_${lot.level}-rue.webp` : null;
  const pages = [];

  // 1. couverture
  pages.push(`<section class="page cover">
    <img class="cover-photo" src="img/photo/jour.webp" alt="">
    <div class="cover-band">
      <p class="cover-res">${t('Résidence Trait d’Union')}<br><span>${t('Haï Seddikia, Oran')}</span></p>
      <h1>${lotName(lot)}</h1>
      <p class="cover-where">${sup(where)}</p>
      <p class="cover-surface">${lot.surface ? `≈ ${fmtNum(lot.surface)}<small> m²</small>` : ''}</p>
      <div class="cover-meta"><span class="b-chip" style="--st:${STATUTS[lot.statut].css}">${t(STATUTS[lot.statut].label)}</span><span>${price}</span></div>
    </div>
    <footer class="cover-foot">${bendi('or')}<span>${t('Étude, maquette 3D et visites virtuelles : Bendi Consult, assistance, expertise et conseils stratégiques.')}</span></footer>
  </section>`);

  // 2. plan
  pages.push(`<section class="page">
    <header class="b-head"><p>${sup(where)}</p><h2>${t('Plan du logement')}</h2></header>
    <div class="b-plan">${planSVG(lot.plan)}</div>
    <div class="b-two">
      <dl class="b-facts">${facts.map(([k, v]) => `<div><dt>${t(k)}</dt><dd>${v}</dd></div>`).join('')}</dl>
      ${ty ? `<div><h3>${t('Pièces')}</h3><ul class="b-rooms">${ty.pieces.map((p) => `<li>${t(p)}</li>`).join('')}</ul></div>` : `<div><h3>${t('Commerces')}</h3><ul class="b-rooms"><li>${t('Deux vitrines sur rue')}</li><li>${t('Commerce arrière')}</li><li>${t('Mezzanine sur toute la profondeur')}</li></ul></div>`}
    </div>
    <p class="b-fine">${t('Surfaces relevées sur les plans de l’architecte, données à titre indicatif. Mobilier non fourni.')}</p>
    ${foot(2)}
  </section>`);

  // 3. photos
  if (photos.length) {
    const [first, ...rest] = photos;
    pages.push(`<section class="page">
      <header class="b-head"><p>${t('Proposition d’aménagement Japandi, calculée dans Blender')}</p><h2>${t('L’intérieur')}</h2></header>
      <figure class="b-ph b-ph-main"><img src="img/photos/${first[0]}.webp" alt=""><figcaption>${t(first[2])}</figcaption></figure>
      <div class="b-ph-grid">${rest.slice(0, vue ? 3 : 4).map(([f, , c]) => `<figure class="b-ph"><img src="img/photos/${f}.webp" alt=""><figcaption>${t(c)}</figcaption></figure>`).join('')}
      ${vue ? `<figure class="b-ph"><img src="${vue}" alt="" onerror="this.closest('figure').remove()"><figcaption>${sup(t('La vue depuis le {etage}, côté boulevard', { etage: t(lot.etage) }))}</figcaption></figure>` : ''}</div>
      ${foot(3)}
    </section>`);
  }

  // 4. résidence et achat
  pages.push(`<section class="page">
    <header class="b-head"><p>${t('Résidence Trait d’Union')}</p><h2>${t('La résidence et l’achat')}</h2></header>
    <div class="b-two">
      <div><h3>${t('Points forts')}</h3><ul class="b-list">${POINTS_FORTS.map((p) => `<li>${sup(t(p))}</li>`).join('')}</ul></div>
      <div><h3>${t('Prestations')}</h3><ul class="b-list">${PRESTATIONS.map((p) => `<li>${t(p)}</li>`).join('')}</ul></div>
    </div>
    <h3>${t('Échéancier de paiement de la vente sur plans')}</h3>
    <div class="b-ech-bar">${ech.map((e, i) => `<i style="flex:${e.part};background:${shades[i]}"><b>${e.part} %</b></i>`).join('')}</div>
    <ol class="b-ech">${ech.map((e) => `<li><b>${e.part} %</b><span>${t(e.etape)}</span></li>`).join('')}</ol>
    <p class="b-fine">${t('Pourcentages maximums fixés par la loi (décret exécutif n° 13-431) : chaque versement n’est appelé qu’une fois l’étape de chantier achevée.')}${CONFIG.achat.livraison ? ` ${t('Livraison prévue : {d}.', { d: t(CONFIG.achat.livraison) })}` : ''}</p>
    <div class="b-contact">
      <div>
        <h3>${t('Prendre rendez-vous')}</h3>
        <p>${CONFIG.telephone}<br>${CONFIG.email}<br>${t(CONFIG.horaires)}</p>
        <p class="b-addr">${t(CONFIG.adresse)}</p>
      </div>
      ${await qr()}
    </div>
    <footer class="b-sign">${bendi()}<span>${t('Visuels, rendus et aménagements intérieurs non contractuels.')}</span></footer>
    ${foot(total)}
  </section>`);

  document.querySelector('[data-brochure]').innerHTML = pages.join('');
  document.title = `${lot.id}, ${lotName(lot)}, ${t('Résidence Trait d’Union')}`;
  await Promise.all([...document.images].map((im) => (im.complete ? 0 : new Promise((r) => { im.onload = im.onerror = r; }))));
  await document.fonts.ready;
  document.body.dataset.ready = '1';
}
if (isAR) document.body.classList.add('ar');
render();
