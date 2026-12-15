// Plans 2D (SVG) et coupe des niveaux, générés depuis les mêmes données que la 3D.
import { PLANS, LEVELS, WIDTH } from './three/apartment-data.js';
import MODEL from './three/maquette-v2.json';

const FILL = {
  chambre: '#efe5d3', salon: '#e7d9bd', sejour: '#e7d9bd', cuisine: '#e4e6e1', sdb: '#dfe5e8', wc: '#dfe5e8',
  circ: '#f6f4f0', exterieur: '#e3e8da', commerce: '#ede5d4', tech: '#e6e4df',
};
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

export function planSVG(id) {
  if (V2[id]) return planV2SVG(id);
  const P = PLANS[id];
  const s = 42, m = 46;
  const W = WIDTH * s + m * 2, H = P.depth * s + m * 2 + 40;
  const X = (x) => (x + WIDTH / 2) * s + m;
  const Y = (z) => (z + P.depth) * s + m;
  const out = [];
  out.push(`<svg viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" role="img" aria-label="Plan ${esc(P.title)}" xmlns="http://www.w3.org/2000/svg">`);
  out.push(`<defs><pattern id="hatch-${id}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#d9d6cf"/><line x1="0" y1="0" x2="0" y2="8" stroke="#b9b4ab" stroke-width="2"/></pattern></defs>`);
  // pièces
  for (const r of P.rooms) {
    out.push(`<rect x="${X(r.x0)}" y="${Y(r.z0)}" width="${r.w * s}" height="${r.d * s}" fill="${FILL[r.type] || '#eee'}"/>`);
  }
  for (const c of P.core) out.push(`<rect x="${X(c.x0)}" y="${Y(c.z0)}" width="${(c.x1 - c.x0) * s}" height="${(c.z1 - c.z0) * s}" fill="url(#hatch-${id})"/>`);
  // murs
  for (const g of P.segments) {
    const t = (g.exterior ? 0.3 : 0.12) * s;
    const a0 = Math.min(g.from, g.to), a1 = Math.max(g.from, g.to);
    if (g.dir === 'x') out.push(`<rect x="${X(a0) - t / 2}" y="${Y(g.at) - t / 2}" width="${(a1 - a0) * s + t}" height="${t}" fill="#2a221d"/>`);
    else out.push(`<rect x="${X(g.at) - t / 2}" y="${Y(a0) - t / 2}" width="${t}" height="${(a1 - a0) * s + t}" fill="#2a221d"/>`);
  }
  // fenêtres
  for (const w of P.windows) {
    const t = (w.exterior ? 0.3 : 0.12) * s;
    const a0 = Math.min(w.from, w.to), a1 = Math.max(w.from, w.to);
    if (w.dir === 'x') {
      out.push(`<rect x="${X(a0)}" y="${Y(w.at) - t / 2}" width="${(a1 - a0) * s}" height="${t}" fill="#fbfaf7" stroke="#2a221d" stroke-width="1"/>`);
      out.push(`<line x1="${X(a0)}" x2="${X(a1)}" y1="${Y(w.at)}" y2="${Y(w.at)}" stroke="#2a221d" stroke-width="1"/>`);
    } else {
      out.push(`<rect x="${X(w.at) - t / 2}" y="${Y(a0)}" width="${t}" height="${(a1 - a0) * s}" fill="#fbfaf7" stroke="#2a221d" stroke-width="1"/>`);
    }
  }
  // garde-corps
  for (const r of P.railings) {
    const a0 = Math.min(r.from, r.to), a1 = Math.max(r.from, r.to);
    out.push(`<line x1="${X(a0)}" x2="${X(a1)}" y1="${Y(r.at) - 3}" y2="${Y(r.at) - 3}" stroke="#2a221d" stroke-width="1.5" stroke-dasharray="6 4"/>`);
  }
  // portes : battants
  for (const d of P.doors) {
    if (d.open) continue;
    const a0 = Math.min(d.from, d.to), a1 = Math.max(d.from, d.to);
    const r = (a1 - a0) * s;
    if (d.dir === 'x') {
      const hx = X(a0), hy = Y(d.at);
      out.push(`<path d="M${hx} ${hy} L${hx} ${hy - r} A${r} ${r} 0 0 1 ${hx + r} ${hy}" fill="none" stroke="#7a6d63" stroke-width="1"/>`);
    } else {
      const hx = X(d.at), hy = Y(a0);
      out.push(`<path d="M${hx} ${hy} L${hx + r} ${hy} A${r} ${r} 0 0 1 ${hx} ${hy + r}" fill="none" stroke="#7a6d63" stroke-width="1"/>`);
    }
    if (d.entry && id !== 'RDC') {
      const cx = d.dir === 'x' ? X((a0 + a1) / 2) : X(d.at) + 14, cy = d.dir === 'x' ? Y(d.at) + 16 : Y((a0 + a1) / 2);
      out.push(`<text x="${cx}" y="${cy}" font-family="Archivo, sans-serif" font-size="11" font-weight="600" fill="#5b3a2a" text-anchor="middle">Entrée</text>`);
    }
  }
  // libellés
  for (const r of P.rooms) {
    const small = r.w < 2.6 || r.d < 1.6;
    if (r.type === 'circ' && small) continue;
    const SHORT = { 'Salle de bain': 'SdB', 'Salle de bain parentale': 'SdB', 'Salle de bain 2': 'SdB 2', 'Locaux techniques': 'Locaux tech.' };
    const name = small && SHORT[r.name] ? SHORT[r.name] : r.name;
    const lines = name.length > 18 && name.includes(' et ') ? name.split(' et ').map((t, i) => (i ? 'et ' + t : t)) : [name];
    const fs = small ? 10.5 : 13;
    const cx = X(r.cx), cy = Y(r.cz) - ((lines.length - 1) * fs) / 2;
    lines.forEach((t, i) => out.push(`<text x="${cx}" y="${cy + i * (fs + 2)}" font-family="Archivo, sans-serif" font-size="${fs}" font-weight="500" fill="#231b16" text-anchor="middle" dominant-baseline="middle">${esc(t)}</text>`));
  }
  const cx = P.core.length ? P.core[P.core.length - 1] : null;
  if (cx) out.push(`<text x="${X((cx.x0 + cx.x1) / 2)}" y="${Y((cx.z0 + cx.z1) / 2)}" font-family="Archivo, sans-serif" font-size="10.5" fill="#5a514a" text-anchor="middle" dominant-baseline="middle">Palier, escalier</text>`);
  // rue + échelle
  const yr = Y(0) + 24;
  out.push(`<text x="${W / 2}" y="${yr}" font-family="Archivo, sans-serif" font-size="12" fill="#5a514a" text-anchor="middle">Boulevard Wahrani Boumediene</text>`);
  out.push(`<g transform="translate(${m} ${H - 14})"><rect width="${5 * s}" height="4" fill="#231b16"/><rect width="${2.5 * s}" height="4" fill="#9da3a8"/><text x="${5 * s + 8}" y="5" font-family="Archivo, sans-serif" font-size="11" fill="#5a514a">5 m</text></g>`);
  out.push('</svg>');
  return out.join('');
}

/* ------------------------------------------------------------------ */
/* Plans du programme 2026, tracés depuis les volumes de la maquette v2 */
/* ------------------------------------------------------------------ */
const V2 = {
  L1: { src: 'in', facade: 'a:3', zones: MODEL.zones, rooms: MODEL.rooms, hi: '1', y0: 0, y1: 13.84, title: 'Logement 1, F3 traversant, étages 1 à 5' },
  L2: { src: 'in', facade: 'a:3', zones: MODEL.zones, rooms: MODEL.rooms, hi: '2', y0: 0, y1: 13.84, title: 'Logement 2, F3 sur rue, étages 1 à 5' },
  F4: { src: 'in4', facade: 'a:6', zones: MODEL.f4zones, rooms: MODEL.f4rooms, hi: '1', y0: 0.1, y1: 13.65, title: 'F4, 6e et 7e étages' },
  // niveaux bas : plans du permis modificatif (étude, boîtes inss / inrdc / inmez), y + 1,30 depuis la file 5
  SS: { src: 'inss', low: true, wallH: 2.5, rooms: lowRooms('ss'), y0: 1.3, y1: 22.38, title: 'Sous-sol, parking (−3,06)' },
  RDC: { src: 'inrdc', low: true, wallH: 2.5, rooms: lowRooms('rdc'), y0: 1.3, y1: 22.38, title: 'Rez-de-chaussée, commerces et hall' },
  MEZ: { src: 'inmez', low: true, wallH: 2.2, rooms: lowRooms('mez'), y0: 1.3, y1: 22.38, title: 'Mezzanine, commerces (+3,60)' },
};
function lowRooms(k) { return (MODEL.lowrooms?.[k] || []).map(([n, sub, x, y]) => [n, sub, x, y + 1.3, 1]); }
const LOWFILL = { '#d8d2c6': '#efe7d6', '#d4cfc5': '#e6e4df', '#8d8f93': '#ecebe8', '#a7a49e': '#dcdad5', '#7fa3b5': '#dce8ee' };
const HI = { 1: '#e9dcc3', 2: '#e3d3b4', 3: '#e3e8da' };
function planV2SVG(id) {
  const P = V2[id];
  const s = 40, m = 46, D = P.y1;
  const W = WIDTH * s + m * 2, H = D * s + m * 2 + 40;
  const X = (x) => x * s + m;
  const Y = (y) => (D - y) * s + m; // rue en bas, comme les autres plans
  const r = ([x0, y0, x1, y1], attrs) => `<rect x="${X(x0).toFixed(1)}" y="${Y(y1).toFixed(1)}" width="${((x1 - x0) * s).toFixed(1)}" height="${((y1 - y0) * s).toFixed(1)}" ${attrs}/>`;
  const out = [`<svg viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" role="img" aria-label="Plan ${esc(P.title)}" xmlns="http://www.w3.org/2000/svg">`];
  // dalle et zones des logements
  out.push(r([0, P.y0, WIDTH, D], 'fill="#f6f4f0"'));
  // niveaux bas : sols (commerces, palier, parking, rampe, bâche)
  if (P.low) for (const b of MODEL.boxes) { if (b[0] !== P.src) continue; const f = LOWFILL[b[7].split('|')[0]]; if (f && b[6] - b[5] < 0.5) out.push(r(b.slice(1, 5), `fill="${f}"`)); }
  for (const [k, list] of Object.entries(P.zones || {})) {
    const fill = k === '0' ? '#e6e4df' : k === P.hi ? (HI[k] || '#e9dcc3') : k === '3' ? '#e3e8da' : '#efeeea';
    for (const z of list) out.push(r(z, `fill="${fill}"`));
  }
  const boxes = MODEL.boxes.filter((b) => b[0] === P.src || b[0] === P.src + '_meuble');
  // mobilier et appareils sanitaires
  for (const b of boxes) if (b[0].endsWith('_meuble')) out.push(r(b.slice(1, 5), 'fill="#fbfaf7" stroke="#b9b0a4" stroke-width="0.8"'));
  // niveaux bas : vitrages et lignes de places de parking
  if (P.low) for (const b of boxes) { const c = b[7].split('|')[0]; if (c === '#7f9bab') out.push(r(b.slice(1, 5), 'fill="#dfeaf0" stroke="#231b16" stroke-width="0.8"')); if (c === '#f2f0ea') out.push(r(b.slice(1, 5), 'fill="#ffffff" stroke="#9da3a8" stroke-width="0.6"')); }
  // marches d'escalier
  for (const b of boxes) if (b[0] === P.src && b[7].startsWith('#dcd9d2')) out.push(r(b.slice(1, 5), 'fill="#ece9e3" stroke="#a9a39a" stroke-width="0.6"'));
  // portes (vantaux)
  for (const b of boxes) if (b[0] === P.src && b[6] <= 2.15 && b[5] < 0.1 && /^#(c9a57a|6b4a32)/.test(b[7])) out.push(r(b.slice(1, 5), 'fill="#9a7b5c"'));
  // murs, poteaux, cloisons (pleine hauteur)
  for (const b of boxes) {
    if (b[0] !== P.src || b[5] > 0.1 || b[6] < (P.wallH || 2.5)) continue;
    const c = b[7].split('|')[0];
    const fill = c === '#55585d' ? '#231b16' : c === '#3f63b8' ? '#3a2e28' : c === '#c9b2ab' ? '#b79c94' : '#4a4039';
    out.push(r(b.slice(1, 5), `fill="${fill}"`));
  }
  // façades : murs et vitrages relevés sur la maquette (étage courant)
  const fac = MODEL.boxes.filter((b) => P.facade && b[0] === P.facade && b[5] < (P.src === 'in' ? 13.6 : 23.9) && b[6] > (P.src === 'in' ? 14.5 : 24.8));
  for (const b of fac) {
    const [, x0, y0, x1, y1] = b;
    const nearF = y1 <= P.y0 + 0.8, nearB = y0 >= D - 0.8;
    if (!nearF && !nearB) continue;
    const c = b[7].split('|')[0];
    if (c === '#7f9bab') out.push(r([x0, y0, x1, y1], 'fill="#dfeaf0" stroke="#231b16" stroke-width="0.8"'));
    else if (c !== '#b9d0da' && c !== '#23262A' && c !== '#1E1F21' && c !== '#d9d5cc' && (y1 - y0) < 0.6) out.push(r([x0, y0, x1, y1], 'fill="#231b16"'));
  }
  // libellés : nom et surface
  for (const [name, area, x, y, lg] of P.rooms) {
    if (!lg) continue;
    const dim = lg !== +P.hi && P.src === 'in';
    const col = dim ? '#8c847b' : '#231b16';
    out.push(`<text x="${X(x)}" y="${Y(y) - 5}" font-family="Archivo, sans-serif" font-size="12" font-weight="600" fill="${col}" text-anchor="middle">${esc(name)}</text>`);
    if (area) out.push(`<text x="${X(x)}" y="${Y(y) + 10}" font-family="Archivo, sans-serif" font-size="10.5" fill="${col}" text-anchor="middle">${esc(area)}${P.low ? '' : ' m²'}</text>`);
  }
  if (!P.low) out.push(`<text x="${X(12.4)}" y="${Y(8.5)}" font-family="Archivo, sans-serif" font-size="10.5" fill="#5a514a" text-anchor="middle">Palier, escalier</text>`);
  const yr = Y(P.y0) + 24;
  out.push(`<text x="${W / 2}" y="${yr}" font-family="Archivo, sans-serif" font-size="12" fill="#5a514a" text-anchor="middle">Boulevard Wahrani Boumediene</text>`);
  out.push(`<g transform="translate(${m} ${H - 14})"><rect width="${5 * s}" height="4" fill="#231b16"/><rect width="${2.5 * s}" height="4" fill="#9da3a8"/><text x="${5 * s + 8}" y="5" font-family="Archivo, sans-serif" font-size="11" fill="#5a514a">5 m</text></g>`);
  out.push('</svg>');
  return out.join('');
}

/** Coupe longitudinale stylisée : chaque niveau est cliquable. */
export function coupeSVG() {
  const s = 17, m = 74;
  const maxD = 22.4, top = 34.2;
  const W = maxD * s + m + 120, H = (top + 3.6) * s + 40;
  const Y = (alt) => (top - alt) * s + 20;
  const X = (z) => m + z * s; // z : profondeur depuis la rue
  const fill = { parking: '#8e959c', commerce: '#d6c4a5', L: '#ece8e1', F4: '#2c3035', roof: '#e3e1dc' };
  const ink = { F4: '#f4f2ee' };
  const kindLabel = { parking: 'Parking', commerce: 'Commerces', L: 'F3 + F3', F4: 'F4', roof: 'Terrasse' };
  const out = [`<svg viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Coupe des niveaux">`];
  // sol
  out.push(`<rect x="0" y="${Y(0)}" width="${W}" height="${3.6 * s}" fill="#e2ded6"/>`);
  out.push(`<line x1="0" x2="${W}" y1="${Y(0)}" y2="${Y(0)}" stroke="#231b16" stroke-width="1.5"/>`);
  out.push(`<text x="10" y="${Y(0) - 8}" font-family="Archivo, sans-serif" font-size="12" fill="#5a514a">Rue</text>`);
  for (const L of LEVELS) {
    const h = L.id === 'toit' ? 1.1 : L.h;
    const y = Y(L.y + h), hh = h * s;
    const label = L.kind === 'L' || L.kind === 'F4' ? `${L.label}, ${kindLabel[L.kind]}` : L.id === 'toit' ? 'Terrasse en toiture' : `${L.label}, ${kindLabel[L.kind].toLowerCase()}`;
    out.push(`<g class="lvl" tabindex="0" role="button" data-level="${L.id}" aria-label="Ouvrir ${esc(L.label)} dans la maquette">`);
    out.push(`<rect class="body" x="${X(0)}" y="${y}" width="${L.depth * s}" height="${hh - 1.5}" fill="${fill[L.kind]}" stroke="#231b16" stroke-width="1"/>`);
    if (L.kind === 'commerce' || L.kind === 'L' || L.kind === 'F4') {
      out.push(`<rect x="${X(0)}" y="${y}" width="5" height="${hh - 1.5}" fill="#a97b4f"/>`);
    }
    out.push(`<text x="${X(0) - 10}" y="${Y(L.y) - 4}" font-family="Archivo, sans-serif" font-size="11.5" fill="#5a514a" text-anchor="end" style="font-variant-numeric: tabular-nums">${L.alt}</text>`);
    if (L.id !== 'toit') out.push(`<text x="${X(0) + 14}" y="${y + hh / 2 + 1}" font-family="Archivo, sans-serif" font-size="${L.h < 3 ? 11 : 12.5}" font-weight="500" fill="${ink[L.kind] || '#25282c'}" dominant-baseline="middle">${esc(label)}</text>`);
    out.push('</g>');
  }
  // émergence + terrasses arrière
  out.push(`<rect x="${X(6.86)}" y="${Y(33.6)}" width="${5.28 * s}" height="${2.8 * s}" fill="#f4f2ec" stroke="#231b16" stroke-width="1"/>`);
  out.push(`<text x="${X(14.2)}" y="${Y(31.3)}" font-family="Archivo, sans-serif" font-size="12" font-weight="500" fill="#231b16">Terrasse en toiture</text>`);
  out.push(`<text x="${X(15.4)}" y="${Y(23.58) - 9}" font-family="Archivo, sans-serif" font-size="10.5" fill="#5a514a" text-anchor="middle">Terrasse +23,58</text>`);
  out.push(`<text x="${X(19.8)}" y="${Y(3.6) - 9}" font-family="Archivo, sans-serif" font-size="10.5" fill="#5a514a" text-anchor="middle">Cour +3,60</text>`);
  out.push('</svg>');
  return out.join('');
}
