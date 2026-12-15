// Détails de réalisme générés par programme (quelques Ko au lieu de modèles de dizaines de Mo) :
// arbres d'alignement, voitures garées, climatiseurs, descentes d'eau, paraboles, potelets.
import * as THREE from 'three';
import { addBox, mergeByMaterial } from './common.js';

function rand(seed) {
  let a = seed;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/* ------------------------------------------------------------------ */
/* Matériaux de détail                                                 */
/* ------------------------------------------------------------------ */
let leafTex = null;
function leafTexture() {
  if (leafTex) return leafTex;
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const ctx = c.getContext('2d');
  const r = rand(3);
  for (let i = 0; i < 70; i++) {
    const x = 20 + r() * 216, y = 20 + r() * 216, s = 9 + r() * 14, a = r() * Math.PI;
    const g = 70 + r() * 60;
    ctx.fillStyle = `rgb(${Math.round(g * 0.45)}, ${Math.round(g)}, ${Math.round(g * 0.38)})`;
    ctx.beginPath();
    ctx.ellipse(x, y, s, s * 0.5, a, 0, Math.PI * 2);
    ctx.fill();
  }
  leafTex = new THREE.CanvasTexture(c);
  leafTex.colorSpace = THREE.SRGBColorSpace;
  return leafTex;
}

export function detailMaterials() {
  return {
    bark: new THREE.MeshStandardMaterial({ color: 0x5d4c3e, roughness: 1 }),
    leaves: new THREE.MeshStandardMaterial({ map: leafTexture(), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.85 }),
    grate: new THREE.MeshStandardMaterial({ color: 0x2c2b29, metalness: 0.6, roughness: 0.6 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x141414, roughness: 0.9 }),
    rim: new THREE.MeshStandardMaterial({ color: 0xb9bcbf, metalness: 1, roughness: 0.3 }),
    carGlass: new THREE.MeshStandardMaterial({ color: 0x151a1e, metalness: 0.3, roughness: 0.05, envMapIntensity: 1.6 }),
    taillight: new THREE.MeshStandardMaterial({ color: 0x7a0d0d, emissive: 0x400000, roughness: 0.3 }),
    headlight: new THREE.MeshStandardMaterial({ color: 0xe8edf0, metalness: 0.6, roughness: 0.1 }),
    paints: [0xeeeeec, 0xb7babd, 0x2d3236, 0x8b1c1c, 0x2f4a6b, 0xd8d3c6].map((c) => new THREE.MeshPhysicalMaterial({ color: c, metalness: 0.5, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.08 })),
    ac: new THREE.MeshStandardMaterial({ color: 0xe6e6e2, roughness: 0.55 }),
    acGrille: new THREE.MeshStandardMaterial({ color: 0x3a3c3e, metalness: 0.5, roughness: 0.5 }),
    pvc: new THREE.MeshStandardMaterial({ color: 0xb7b9b8, roughness: 0.5 }),
    dish: new THREE.MeshStandardMaterial({ color: 0xf0f0ee, roughness: 0.45, side: THREE.DoubleSide }),
    bollard: new THREE.MeshStandardMaterial({ color: 0x2b2d2f, metalness: 0.6, roughness: 0.45 }),
    massTree: new THREE.MeshStandardMaterial({ color: 0xe8e6e1, roughness: 0.9 }),
  };
}

/* ------------------------------------------------------------------ */
/* Arbre d'alignement (type ficus, très présent à Oran)                */
/* ------------------------------------------------------------------ */
export function tree(D, seed, { h = 3.2, crown = 2.4 } = {}) {
  const r = rand(seed);
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.19, h, 9), D.bark);
  trunk.position.y = h / 2;
  trunk.castShadow = true;
  g.add(trunk);
  const cards = [];
  const plane = new THREE.PlaneGeometry(0.62, 0.62);
  const clusters = 16;
  for (let c = 0; c < clusters; c++) {
    const u = r() * Math.PI * 2, v = Math.acos(2 * r() - 1);
    const cx = Math.sin(v) * Math.cos(u) * crown * 0.62;
    const cy = h + crown * 0.55 + Math.cos(v) * crown * 0.42;
    const cz = Math.sin(v) * Math.sin(u) * crown * 0.62;
    for (let k = 0; k < 26; k++) {
      const p = plane.clone();
      p.rotateX(r() * Math.PI); p.rotateY(r() * Math.PI); p.rotateZ(r() * Math.PI);
      p.translate(cx + (r() - 0.5) * 1.0, cy + (r() - 0.5) * 0.8, cz + (r() - 0.5) * 1.0);
      cards.push(p);
    }
  }
  // branches principales
  for (let b = 0; b < 4; b++) {
    const br = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.08, 1.4, 6), D.bark);
    br.position.set(0, h + 0.4, 0);
    br.rotation.set((r() - 0.5) * 1.4, r() * Math.PI, (r() - 0.5) * 1.4);
    br.translateY(0.6);
    br.castShadow = true;
    g.add(br);
  }
  const geo = mergeGeometriesSafe(cards);
  const crownMesh = new THREE.Mesh(geo, D.leaves);
  crownMesh.castShadow = true;
  crownMesh.receiveShadow = true;
  g.add(crownMesh);
  return g;
}

function mergeGeometriesSafe(list) {
  // fusion simple de géométries non indexées (position, normal, uv)
  const parts = list.map((gg) => (gg.index ? gg.toNonIndexed() : gg));
  const total = parts.reduce((n, gg) => n + gg.attributes.position.count, 0);
  const out = new THREE.BufferGeometry();
  for (const name of ['position', 'normal', 'uv']) {
    const size = parts[0].attributes[name].itemSize;
    const arr = new Float32Array(total * size);
    let o = 0;
    for (const gg of parts) { arr.set(gg.attributes[name].array, o); o += gg.attributes[name].array.length; }
    out.setAttribute(name, new THREE.BufferAttribute(arr, size));
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* Voiture garée (berline, silhouette extrudée et arrondie)             */
/* ------------------------------------------------------------------ */
export function car(D, paint) {
  const g = new THREE.Group();
  const W = 1.74;
  const body = new THREE.Shape();
  body.moveTo(0.05, 0.32);
  body.lineTo(0.02, 0.62);
  body.quadraticCurveTo(0.05, 0.92, 0.35, 0.96);
  body.lineTo(1.05, 1.0);
  body.lineTo(3.2, 1.0);
  body.quadraticCurveTo(4.05, 0.93, 4.3, 0.78);
  body.quadraticCurveTo(4.42, 0.6, 4.38, 0.36);
  body.lineTo(3.95, 0.32);
  body.absarc(3.55, 0.33, 0.39, 0, Math.PI, false);
  body.lineTo(1.25, 0.32);
  body.absarc(0.85, 0.33, 0.39, 0, Math.PI, false);
  body.lineTo(0.05, 0.32);
  const bodyGeo = new THREE.ExtrudeGeometry(body, { depth: W - 0.16, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.07, bevelSegments: 4, curveSegments: 10 });
  bodyGeo.translate(-2.2, 0, -(W - 0.16) / 2);
  const bm = new THREE.Mesh(bodyGeo, paint);
  bm.castShadow = bm.receiveShadow = true;
  g.add(bm);
  const cabin = new THREE.Shape();
  cabin.moveTo(1.1, 0.98);
  cabin.lineTo(1.42, 1.38);
  cabin.quadraticCurveTo(2.0, 1.46, 2.75, 1.42);
  cabin.lineTo(3.25, 0.98);
  cabin.lineTo(1.1, 0.98);
  const cabGeo = new THREE.ExtrudeGeometry(cabin, { depth: W - 0.42, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.05, bevelSegments: 3 });
  cabGeo.translate(-2.2, 0, -(W - 0.42) / 2);
  const cm = new THREE.Mesh(cabGeo, D.carGlass);
  cm.castShadow = true;
  g.add(cm);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.04, W - 0.4), paint);
  roof.position.set(2.05 - 2.2, 1.47, 0);
  g.add(roof);
  for (const x of [0.85, 3.55]) for (const s of [-1, 1]) {
    const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.33, 0.22, 22), D.rubber);
    wheel.rotation.x = Math.PI / 2;
    wheel.position.set(x - 2.2, 0.33, s * (W / 2 - 0.08));
    wheel.castShadow = true;
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.23, 16), D.rim);
    rim.rotation.x = Math.PI / 2;
    rim.position.copy(wheel.position);
    g.add(wheel, rim);
  }
  for (const s of [-1, 1]) {
    const tl = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.12, 0.32), D.taillight);
    tl.position.set(-2.2 + 0.0, 0.8, s * 0.6);
    const hl = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.12, 0.34), D.headlight);
    hl.position.set(-2.2 + 4.4, 0.66, s * 0.58);
    g.add(tl, hl);
  }
  return g;
}

/* ------------------------------------------------------------------ */
/* Équipements de façade                                               */
/* ------------------------------------------------------------------ */
/** Unité extérieure de climatisation sur équerres. facing : +1 vers z+, -1 vers z-. */
export function acUnit(D, facing = 1) {
  const g = new THREE.Group();
  addBox(g, D.ac, -0.4, 0, -0.14, 0.4, 0.55, 0.14);
  addBox(g, D.acGrille, -0.34, 0.06, 0.14, 0.1, 0.5, 0.155, { cast: false });
  addBox(g, D.acGrille, 0.16, 0.08, 0.14, 0.34, 0.47, 0.15, { cast: false });
  for (const x of [-0.3, 0.3]) addBox(g, D.grate, x - 0.02, -0.06, -0.3, x + 0.02, -0.02, 0.18);
  mergeByMaterial(g);
  g.rotation.y = facing > 0 ? 0 : Math.PI;
  g.userData.keep = true;
  return g;
}

export function downpipe(D, x, z, y0, y1) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, y1 - y0, 10), D.pvc);
  m.position.set(x, (y0 + y1) / 2, z);
  m.castShadow = true;
  m.userData.keep = true;
  return m;
}

export function dish(D) {
  const g = new THREE.Group();
  const pts = [];
  for (let i = 0; i <= 10; i++) { const r = (i / 10) * 0.42; pts.push(new THREE.Vector2(r, r * r * 0.9)); }
  const bowl = new THREE.Mesh(new THREE.LatheGeometry(pts, 24), D.dish);
  bowl.rotation.x = -Math.PI / 2 + 0.7;
  bowl.position.set(0, 1.0, 0);
  bowl.castShadow = true;
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.0, 8), D.bollard);
  pole.position.y = 0.5;
  const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.5, 6), D.bollard);
  arm.position.set(0, 1.1, 0.25);
  arm.rotation.x = 1.1;
  g.add(bowl, pole, arm);
  g.userData.keep = true;
  return g;
}

/* ------------------------------------------------------------------ */
/* Habillage de la rue                                                  */
/* ------------------------------------------------------------------ */
/** Arbre stylisé de maquette : tronc fin et houppier en volumes doux, blanc mat. */
export function massTree(D, seed, { h = 3.2, crown = 2.3 } = {}) {
  const r = rand(seed);
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.1, h + 0.6, 10), D.massTree);
  trunk.position.y = (h + 0.6) / 2;
  trunk.castShadow = true;
  g.add(trunk);
  for (let k = 0; k < 3; k++) {
    const s = crown * (0.62 + r() * 0.25);
    const sp = new THREE.Mesh(new THREE.IcosahedronGeometry(s, 3), D.massTree);
    sp.position.set((r() - 0.5) * crown * 0.7, h + crown * 0.55 + (r() - 0.3) * crown * 0.5, (r() - 0.5) * crown * 0.7);
    sp.scale.y = 0.85;
    sp.castShadow = true;
    sp.receiveShadow = true;
    g.add(sp);
  }
  return g;
}

export function streetLife(D) {
  const g = new THREE.Group();
  g.userData.keep = true;
  const r = rand(17);
  for (const [x, z] of [[-27, 2.6], [-19, 2.6], [17, 2.6], [26, 2.6], [35, 2.6], [-36, 2.6], [-46, 23.2], [-30, 23.2], [-14, 23.2], [14, 23.2], [30, 23.2], [46, 23.2]]) {
    const t = massTree(D, 100 + Math.round(x * 3 + z), { h: 2.9 + r() * 0.7, crown: 1.9 + r() * 0.5 });
    t.position.set(x, 0, z);
    g.add(t);
  }
  return g;
}
