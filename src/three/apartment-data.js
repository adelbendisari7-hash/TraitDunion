// Données des niveaux et des appartements, relevées sur les plans de l'architecte
// (PDF 01, 02, 13, 14 et DWG « les surfaces »). Les pièces sont saisies en
// coordonnées plan (pixels du PDF) puis converties en mètres.
//
// Repère monde : x de -7,40 à +7,40 (façade de 14,80 m), façade sur rue en z = 0,
// le bâtiment s'étend vers z négatif. y = altitude (± 0,00 = rez-de-chaussée).

export const WIDTH = 14.8;

/** Niveaux (coupe A-A du permis, programme 2026). depth = profondeur construite depuis la façade sur rue.
 *  kind 'L' : 2 F3 par niveau (plan du BET, profondeur 13,84 m) ;
 *  kind 'F4' : F4 d'origine du permis (6e et 7e). */
export const LEVELS = [
  { id: 'ss', label: 'Sous-sol', alt: '−3,06', y: -3.06, h: 3.06, depth: 22.28, kind: 'parking' },
  { id: 'rdc', label: 'Rez-de-chaussée', alt: '±0,00', y: 0, h: 3.6, depth: 22.38, kind: 'commerce' },
  { id: 'mez', label: 'Mezzanine', alt: '+3,60', y: 3.6, h: 2.52, depth: 18.9, kind: 'commerce' },
  { id: 'e1', label: '1er étage', alt: '+6,12', y: 6.12, h: 3.6, depth: 13.84, kind: 'L' },
  { id: 'e2', label: '2e étage', alt: '+9,72', y: 9.72, h: 3.6, depth: 13.84, kind: 'L' },
  { id: 'e3', label: '3e étage', alt: '+13,32', y: 13.32, h: 3.42, depth: 13.84, kind: 'L' },
  { id: 'e4', label: '4e étage', alt: '+16,74', y: 16.74, h: 3.42, depth: 13.84, kind: 'L' },
  { id: 'e5', label: '5e étage', alt: '+20,16', y: 20.16, h: 3.42, depth: 13.84, kind: 'L' },
  { id: 'e6', label: '6e étage', alt: '+23,58', y: 23.58, h: 3.42, depth: 13.65, kind: 'F4' },
  { id: 'e7', label: '7e étage', alt: '+27,00', y: 27.0, h: 3.8, depth: 13.65, kind: 'F4' },
  { id: 'toit', label: 'Terrasse en toiture', alt: '+30,80', y: 30.8, h: 3.1, depth: 13.65, kind: 'roof' },
];

/* ------------------------------------------------------------------ */
/* Plans d'appartements (coordonnées PDF)                              */
/* ------------------------------------------------------------------ */

// F6 – 3e et 4e étages (PDF 01). Surface totale des pièces : 157,33 m² (DWG).
const F6_SRC = {
  id: 'F6',
  title: 'F6, 3e et 4e étages',
  frame: { x0: 80, x1: 610, yBack: 455, yFront: 1130, depth: 16.8 },
  rooms: [
    { id: 'ch1', name: 'Chambre 1', type: 'chambre', r: [80, 455, 250, 635] },
    { id: 'ch2', name: 'Chambre 2', type: 'chambre', r: [250, 455, 415, 635] },
    { id: 'chp', name: 'Chambre parentale et dressing', type: 'chambre', r: [415, 455, 610, 645] },
    { id: 'sdb1', name: 'Salle de bain', type: 'sdb', r: [80, 635, 160, 745] },
    { id: 'wc', name: 'WC', type: 'wc', r: [160, 635, 250, 705] },
    { id: 'deg', name: 'Dégagement', type: 'circ', r: [160, 705, 250, 745] },
    { id: 'cui', name: 'Cuisine', type: 'cuisine', r: [80, 745, 250, 890] },
    { id: 'sej', name: 'Séjour', type: 'sejour', r: [250, 635, 415, 890] },
    { id: 'cor', name: 'Couloir', type: 'circ', r: [415, 645, 535, 700] },
    { id: 'sdb2', name: 'Salle de bain parentale', type: 'sdb', r: [535, 645, 610, 745] },
    { id: 'hall', name: 'Hall', type: 'circ', r: [250, 890, 420, 945] },
    { id: 'ch3', name: 'Chambre 3', type: 'chambre', r: [250, 945, 420, 1130] },
    { id: 'sal', name: 'Salon', type: 'salon', r: [420, 890, 610, 1130] },
    { id: 'ter', name: 'Terrasse couverte', type: 'exterieur', r: [80, 890, 250, 1130] },
  ],
  core: [[415, 700, 535, 745], [415, 745, 610, 890]],
  doors: [
    { a: 'h', at: 635, from: 195, to: 230 },
    { a: 'h', at: 635, from: 330, to: 365 },
    { a: 'h', at: 645, from: 440, to: 475 },
    { a: 'v', at: 535, from: 655, to: 690 },
    { a: 'v', at: 415, from: 645, to: 700, open: true },
    { a: 'v', at: 160, from: 710, to: 740 },
    { a: 'h', at: 705, from: 185, to: 220 },
    { a: 'v', at: 250, from: 705, to: 745, open: true },
    { a: 'v', at: 250, from: 770, to: 810 },
    { a: 'h', at: 890, from: 265, to: 405, open: true },
    { a: 'h', at: 945, from: 370, to: 405 },
    { a: 'v', at: 420, from: 895, to: 940, open: true },
    { a: 'v', at: 250, from: 900, to: 940, glass: true },
    { a: 'v', at: 415, from: 840, to: 880, entry: true },
  ],
  windows: [
    { a: 'h', at: 455, from: 125, to: 205 },
    { a: 'h', at: 455, from: 295, to: 370 },
    { a: 'h', at: 455, from: 480, to: 560 },
    { a: 'h', at: 1130, from: 278, to: 366 },
    { a: 'h', at: 1130, from: 474, to: 561 },
    { a: 'h', at: 890, from: 110, to: 220 },
  ],
  open: [{ a: 'h', at: 1130, from: 80, to: 250 }], // façade de la terrasse : garde-corps vitré
  railings: [{ a: 'h', at: 1130, from: 80, to: 250 }],
};

// F4 – 5e, 6e (et 7e) étages (PDF 02). Surface totale des pièces : 124,24 m² (DWG).
const F4_SRC = {
  id: 'F4',
  title: 'F4, 5e à 7e étages',
  frame: { x0: 80, x1: 610, yBack: 645, yFront: 1100, depth: 12.5 },
  rooms: [
    { id: 'ch1', name: 'Chambre 1', type: 'chambre', r: [80, 645, 250, 830] },
    { id: 'ch2', name: 'Chambre 2', type: 'chambre', r: [250, 645, 415, 830] },
    { id: 'sdb2', name: 'Salle de bain 2', type: 'sdb', r: [415, 645, 610, 700] },
    { id: 'wc', name: 'WC', type: 'wc', r: [80, 830, 200, 868] },
    { id: 'sdb', name: 'Salle de bain', type: 'sdb', r: [80, 868, 200, 935] },
    { id: 'hall', name: 'Hall', type: 'circ', r: [200, 830, 415, 885] },
    { id: 'deg', name: 'Dégagement', type: 'circ', r: [200, 885, 250, 935] },
    { id: 'ent', name: 'Entrée', type: 'circ', r: [415, 860, 485, 885] },
    { id: 'cui', name: 'Cuisine', type: 'cuisine', r: [80, 935, 250, 1075] },
    { id: 'ch3', name: 'Chambre 3', type: 'chambre', r: [250, 885, 415, 1100] },
    { id: 'sal', name: 'Salon', type: 'salon', r: [415, 885, 610, 1100] },
    { id: 'bal', name: 'Balcon', type: 'exterieur', r: [80, 1075, 250, 1100] },
  ],
  core: [[415, 700, 610, 745], [415, 745, 610, 860], [485, 860, 610, 885]],
  doors: [
    { a: 'h', at: 830, from: 190, to: 225 },
    { a: 'h', at: 830, from: 330, to: 365 },
    { a: 'v', at: 415, from: 655, to: 690 },
    { a: 'v', at: 200, from: 835, to: 862 },
    { a: 'v', at: 200, from: 890, to: 925 },
    { a: 'h', at: 935, from: 205, to: 245 },
    { a: 'h', at: 885, from: 260, to: 295 },
    { a: 'v', at: 415, from: 860, to: 885, open: true },
    { a: 'h', at: 885, from: 420, to: 485, open: true },
    { a: 'h', at: 860, from: 425, to: 475, entry: true },
  ],
  windows: [
    { a: 'h', at: 645, from: 125, to: 205 },
    { a: 'h', at: 645, from: 295, to: 370 },
    { a: 'h', at: 645, from: 535, to: 580, sill: 1.4 },
    { a: 'h', at: 1100, from: 278, to: 366 },
    { a: 'h', at: 1100, from: 474, to: 561 },
    { a: 'h', at: 1075, from: 110, to: 220, sill: 0 },
  ],
  open: [{ a: 'h', at: 1100, from: 80, to: 250 }],
  railings: [{ a: 'h', at: 1100, from: 80, to: 250 }],
};

// Rez-de-chaussée (PDF 13), cadre 185→730 px = 14,80 m ; 270→1065 px = 21,08 m.
const RDC_SRC = {
  id: 'RDC',
  title: 'Rez-de-chaussée',
  frame: { x0: 185, x1: 730, yBack: 270, yFront: 1065, depth: 21.08 },
  rooms: [
    { id: 'c3', name: 'Commerce arrière', type: 'commerce', r: [185, 360, 530, 650] },
    { id: 'c1', name: 'Commerce 1', type: 'commerce', r: [185, 650, 357, 1065] },
    { id: 'c2', name: 'Commerce 2', type: 'commerce', r: [357, 650, 530, 1065] },
    { id: 'gaine', name: 'Locaux techniques', type: 'tech', r: [185, 270, 530, 360] },
    { id: 'cour', name: 'Réserve', type: 'tech', r: [530, 270, 730, 500] },
    { id: 'hallr', name: "Hall d'entrée", type: 'circ', r: [530, 850, 600, 1065] },
    { id: 'rampe', name: 'Rampe parking', type: 'tech', r: [600, 850, 730, 1065] },
  ],
  core: [[530, 500, 730, 850]],
  doors: [
    { a: 'h', at: 1065, from: 224, to: 315, entry: true },
    { a: 'h', at: 1065, from: 400, to: 495, entry: true },
    { a: 'h', at: 1065, from: 535, to: 585, entry: true },
    { a: 'h', at: 1065, from: 610, to: 715, entry: true },
    { a: 'h', at: 650, from: 230, to: 300, open: true },
    { a: 'h', at: 850, from: 540, to: 590, open: true },
  ],
  windows: [],
  open: [],
  railings: [],
};

/* ------------------------------------------------------------------ */
/* Conversion plan → mètres et génération des murs                     */
/* ------------------------------------------------------------------ */
function converter(frame) {
  const sx = WIDTH / (frame.x1 - frame.x0);
  const sz = frame.depth / (frame.yFront - frame.yBack);
  return {
    x: (px) => (px - frame.x0) * sx - WIDTH / 2,
    z: (py) => -(frame.yFront - py) * sz,
    sx, sz,
  };
}

function unionIntervals(list) {
  const s = list.filter((i) => i[1] - i[0] > 1e-6).sort((a, b) => a[0] - b[0]);
  const out = [];
  for (const i of s) {
    const last = out[out.length - 1];
    if (last && i[0] <= last[1] + 1e-6) last[1] = Math.max(last[1], i[1]);
    else out.push([...i]);
  }
  return out;
}

function subtract(intervals, cuts) {
  let res = intervals.map((i) => [...i]);
  for (const [c0, c1] of cuts) {
    const next = [];
    for (const [a, b] of res) {
      if (c1 <= a || c0 >= b) { next.push([a, b]); continue; }
      if (c0 > a) next.push([a, c0]);
      if (c1 < b) next.push([c1, b]);
    }
    res = next;
  }
  return res.filter((i) => i[1] - i[0] > 1e-4);
}

/**
 * Construit la géométrie d'un plan : pièces en mètres, segments de murs
 * (avec ouvertures), fenêtres, portes et garde-corps.
 */
function buildLayout(src) {
  const c = converter(src.frame);
  const { x0, x1, yBack, yFront } = src.frame;
  const rect = ([a, b, cc, d]) => ({ x0: c.x(a), z0: c.z(b), x1: c.x(cc), z1: c.z(d) });
  const rooms = src.rooms.map((r) => {
    const m = rect(r.r);
    return { ...r, ...m, cx: (m.x0 + m.x1) / 2, cz: (m.z0 + m.z1) / 2, w: m.x1 - m.x0, d: m.z1 - m.z0 };
  });
  const core = src.core.map(rect);

  // Lignes de murs en coordonnées plan
  const H = new Map(); const V = new Map();
  const push = (map, k, i) => { if (!map.has(k)) map.set(k, []); map.get(k).push(i); };
  for (const [a, b, cc, d] of [...src.rooms.map((r) => r.r), ...src.core]) {
    push(H, b, [a, cc]); push(H, d, [a, cc]); push(V, a, [b, d]); push(V, cc, [b, d]);
  }
  const cutsFor = (axis, at) => [
    ...src.doors.filter((o) => o.a === axis && o.at === at).map((o) => [o.from, o.to]),
    ...src.open.filter((o) => o.a === axis && o.at === at).map((o) => [o.from, o.to]),
  ];
  const segments = [];
  const isExtH = (y) => y === yBack || y === yFront;
  const isExtV = (x) => x === x0 || x === x1;
  for (const [y, list] of H) {
    for (const [a, b] of subtract(unionIntervals(list), cutsFor('h', y))) {
      segments.push({ dir: 'x', at: c.z(y), from: c.x(a), to: c.x(b), exterior: isExtH(y) });
    }
  }
  for (const [x, list] of V) {
    for (const [a, b] of subtract(unionIntervals(list), cutsFor('v', x))) {
      segments.push({ dir: 'z', at: c.x(x), from: c.z(a), to: c.z(b), exterior: isExtV(x) });
    }
  }

  const conv = (o) => (o.a === 'h'
    ? { ...o, dir: 'x', at: c.z(o.at), from: c.x(o.from), to: c.x(o.to) }
    : { ...o, dir: 'z', at: c.x(o.at), from: c.z(o.from), to: c.z(o.to) });

  return {
    id: src.id,
    title: src.title,
    depth: src.frame.depth,
    rooms, core, segments,
    doors: src.doors.map(conv),
    windows: src.windows.map((w) => ({ sill: 0.95, top: 2.35, ...conv(w), exterior: w.a === 'h' ? isExtH(w.at) : isExtV(w.at) })),
    railings: src.railings.map(conv),
    src,
  };
}

export const PLANS = {
  F6: buildLayout(F6_SRC),
  F4: buildLayout(F4_SRC),
  RDC: buildLayout(RDC_SRC),
};

/** Fiches typologies du programme 2026 (surfaces = somme des pièces, étude etude-v2). */
export const TYPOLOGIES = [
  {
    id: 'L1', name: 'F3 traversant', floors: '1er au 5e étage', count: 5, surface: '102 m²',
    pieces: ['Séjour sur l’arrière (20 m²)', 'Coin repas', 'Cuisine (11 m²)', 'Chambre 1 sur rue (18 m²)', 'Chambre 2 sur l’arrière (16 m²)', 'Salle de bain (7 m²)', 'WC', 'Rangement (5 m²)'],
  },
  {
    id: 'L2', name: 'F3 sur rue', floors: '1er au 5e étage', count: 5, surface: '64 m²',
    pieces: ['Séjour (21 m²)', 'Cuisine ouverte', '2 chambres', 'Salle de bain', 'WC', 'Entrée'],
  },
  {
    id: 'F4', name: 'F4', floors: '6e et 7e étages', count: 2, surface: '146 m²',
    pieces: ['Salon (30 m²)', 'Hall', '3 chambres (19 à 23 m²)', 'Cuisine (18 m²)', 'Suite parentale avec dressing et salle de bain', 'Salle de bain', 'WC', 'Balcon (5 m²)'],
  },
];
