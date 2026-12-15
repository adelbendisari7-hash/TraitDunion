// Accueil : rendus Blender de la façade A (jour, coucher de soleil, nuit) avec étages cliquables.
// Les contours (photo-lots.json) sont projetés par la caméra de rendu elle-même
// (blend/hero_render.py) : ils tombent exactement sur la façade, en pixels de l'image 2720 × 1536.
import LOTS_PX from './photo-lots.json';

const W = 2720, H = 1536;
const poly = (pts) => pts.map(([x, y]) => `${x},${y}`).join(' ');

/** Contours des lots visibles sur la photo : logements des étages 1 à 7 (face sur rue), commerces. */
export const PHOTO_LOTS = Object.fromEntries(Object.entries(LOTS_PX).map(([id, pts]) => [id, poly(pts)]));

export const PHOTOS = {
  jour: 'img/photo/jour.webp',
  soir: 'img/photo/soir.webp',
  nuit: 'img/photo/nuit.webp',
};

/**
 * Monte la scène photo dans `stage`. `lots` = données des lots, `statuts` = couleurs,
 * `onSelect(id)` est appelé au clic sur un niveau.
 */
export function mountPhotoHero(stage, { lots, statuts, onSelect, onHover }) {
  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('preserveAspectRatio', 'xMidYMid slice');
  svg.setAttribute('class', 'photo-svg');
  svg.setAttribute('role', 'group');
  svg.setAttribute('aria-label', 'Photo de la résidence : choisissez un étage');

  const images = {};
  for (const [k, href] of Object.entries(PHOTOS)) {
    const img = document.createElementNS(svgNS, 'image');
    img.setAttribute('href', href);
    img.setAttribute('width', W);
    img.setAttribute('height', H);
    img.setAttribute('preserveAspectRatio', 'xMidYMid slice');
    img.setAttribute('class', `photo-layer${k === 'jour' ? ' is-on' : ''}`);
    img.setAttribute('aria-hidden', 'true');
    svg.append(img);
    images[k] = img;
  }

  const byId = new Map(lots.map((l) => [l.id, l]));
  const tip = document.createElement('div');
  tip.className = 'photo-tip';
  tip.hidden = true;
  stage.append(svg, tip);

  for (const [id, points] of Object.entries(PHOTO_LOTS)) {
    const l = byId.get(id);
    if (!l) continue;
    const p = document.createElementNS(svgNS, 'polygon');
    p.setAttribute('points', points);
    p.setAttribute('class', 'photo-floor');
    p.dataset.lot = id;
    p.setAttribute('tabindex', '0');
    p.setAttribute('role', 'button');
    const title = l.categorie === 'appartement' ? `Appartement ${l.type}` : l.nom;
    p.setAttribute('aria-label', `${l.id}, ${title}, ${l.etage}, ${statuts[l.statut].label}`);
    p.style.setProperty('--st', statuts[l.statut].css);
    const show = (ev) => {
      tip.hidden = false;
      tip.innerHTML = `<b>${l.id}</b> ${title}<small>${l.etage}${l.surface ? `, ≈ ${l.surface} m²` : ''}, ${statuts[l.statut].label.toLowerCase()}</small>`;
      const r = stage.getBoundingClientRect();
      const box = p.getBoundingClientRect();
      const x = ev?.clientX ?? box.right;
      const y = ev?.clientY ?? box.top + box.height / 2;
      tip.style.transform = `translate(${Math.round(x - r.left + 18)}px, ${Math.round(y - r.top - 18)}px)`;
    };
    p.addEventListener('pointerenter', (ev) => { show(ev); onHover?.(id); });
    p.addEventListener('pointermove', show);
    p.addEventListener('focus', () => show());
    p.addEventListener('pointerleave', () => { tip.hidden = true; });
    p.addEventListener('blur', () => { tip.hidden = true; });
    p.addEventListener('click', () => onSelect(id));
    p.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect(id); } });
    svg.append(p);
  }

  return {
    setMoment(k) {
      for (const [name, img] of Object.entries(images)) img.classList.toggle('is-on', name === k);
    },
    setVisible(on) { stage.classList.toggle('is-hidden', !on); },
  };
}
