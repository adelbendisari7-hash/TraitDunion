// Marche à l'intérieur de la résidence : grille de circulation par niveau (10 cm), sol suivi
// (marches comprises), collisions avec murs, façades et meubles, trajets calculés (A*)
// d'une pièce à l'autre et d'un étage à l'autre par l'escalier.
// Repère : plan (px de 0 à 14,80 depuis le mitoyen gauche, py vers l'arrière depuis la rue) ;
// monde : x = px − 7,40, z = −py, y = altitude.

const C = 0.1;                 // pas de la grille (m)
const PX0 = -3, PY0 = -3.6;    // origine de la grille, en plan (inclut le trottoir)
const NX = 210, NY = 264;
const NN = NX * NY;
const STEP = 0.42;             // marche franchissable (m)
const RADIUS = 2;              // rayon du marcheur, en cases (20 cm)

export const toPlan = (x, z) => [x + 7.4, -z];
const cellOf = (px, py) => {
  const i = Math.floor((px - PX0) / C), j = Math.floor((py - PY0) / C);
  return i < 0 || j < 0 || i >= NX || j >= NY ? -1 : j * NX + i;
};

/**
 * Monde de marche : `storeys` = [{ id, label, Y, areas: [[px0,py0,px1,py1]], obstacles: [...],
 * cage: [px0,py0,px1,py1] | null, steps: [{ r: [...], top }] }]. Les hauteurs de marches sont relatives au niveau.
 */
export class WalkWorld {
  constructor(storeys) {
    this.storeys = storeys;
    this.hm = storeys.map((s) => this.buildGrid(s));
  }

  buildGrid(s) {
    const h = new Float32Array(NN).fill(NaN);
    const fill = ([x0, y0, x1, y1], v) => {
      const i0 = Math.max(0, Math.floor((x0 - PX0) / C)), i1 = Math.min(NX, Math.ceil((x1 - PX0) / C));
      const j0 = Math.max(0, Math.floor((y0 - PY0) / C)), j1 = Math.min(NY, Math.ceil((y1 - PY0) / C));
      for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) h[j * NX + i] = v;
    };
    // zones de circulation, puis obstacles (cases dont le centre est couvert)
    for (const a of s.areas) fill(a, 0);
    const block = ([x0, y0, x1, y1]) => {
      const i0 = Math.max(0, Math.round((x0 - PX0) / C - 0.5)), i1 = Math.min(NX, Math.round((x1 - PX0) / C + 0.5));
      const j0 = Math.max(0, Math.round((y0 - PY0) / C - 0.5)), j1 = Math.min(NY, Math.round((y1 - PY0) / C + 0.5));
      for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) {
        const cx = PX0 + (i + 0.5) * C, cy = PY0 + (j + 0.5) * C;
        if (cx >= x0 - 0.02 && cx <= x1 + 0.02 && cy >= y0 - 0.02 && cy <= y1 + 0.02) h[j * NX + i] = NaN;
      }
    };
    s.obstacles.forEach(block);
    // épaississement des obstacles du rayon du marcheur
    const free = new Uint8Array(NN);
    for (let k = 0; k < NN; k++) free[k] = Number.isNaN(h[k]) ? 0 : 1;
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      const k = j * NX + i;
      if (!free[k]) continue;
      let near = false;
      for (let dj = -RADIUS; dj <= RADIUS && !near; dj++) for (let di = -RADIUS; di <= RADIUS; di++) {
        if (di * di + dj * dj > RADIUS * RADIUS + 1) continue;
        const a = i + di, b = j + dj;
        if (a < 0 || b < 0 || a >= NX || b >= NY || !free[b * NX + a]) { near = true; break; }
      }
      if (near) h[k] = NaN;
    }
    // cage d'escalier : vide, sauf les marches et le palier intermédiaire
    if (s.cage) {
      fill(s.cage, NaN);
      for (const st of s.steps || []) {
        const [x0, y0, x1, y1] = st.r;
        fill([x0, y0 + 0.12, x1, y1 - 0.12], st.top);
      }
    }
    return h;
  }

  /** Sols possibles en (px, py) à partir de l'altitude e : le plus proche, à une marche près. */
  surface(px, py, e) {
    const k = cellOf(px, py);
    if (k < 0) return null;
    let best = null;
    for (let s = 0; s < this.storeys.length; s++) {
      const v = this.hm[s][k];
      if (Number.isNaN(v)) continue;
      const y = this.storeys[s].Y + v;
      const d = Math.abs(y - e);
      if (d <= STEP && (!best || d < best.d)) best = { y, s, d };
    }
    return best;
  }

  /** Niveau dont le sol est le plus proche sous l'altitude e (pour les étiquettes). */
  storeyAt(e) {
    let s = 0;
    this.storeys.forEach((st, i) => { if (st.Y <= e + 0.6) s = i; });
    return s;
  }

  /** Case marchable la plus proche (rayon 1,5 m) d'un point, au même niveau. */
  nearest(px, py, e) {
    const s0 = this.surface(px, py, e);
    if (s0) return [px, py, s0.y];
    for (let r = 0.1; r <= 1.5; r += 0.1) {
      let best = null;
      for (let a = 0; a < 24; a++) {
        const x = px + Math.cos((a / 24) * 2 * Math.PI) * r, y = py + Math.sin((a / 24) * 2 * Math.PI) * r;
        const s = this.surface(x, y, e);
        if (s && (!best || s.d < best[3])) best = [x, y, s.y, s.d];
      }
      if (best) return best.slice(0, 3);
    }
    return null;
  }

  /** Trajet (A*) entre deux points [px, py, e] ; renvoie une liste de points [px, py, y] lissée. */
  path(a, b) {
    const S = this.storeys.length;
    a = this.nearest(...a); b = this.nearest(...b);
    if (!a || !b) return null;
    const sa = this.surface(a[0], a[1], a[2]), sb = this.surface(b[0], b[1], b[2]);
    if (!sa || !sb) return null;
    const start = sa.s * NN + cellOf(a[0], a[1]), goal = sb.s * NN + cellOf(b[0], b[1]);
    const g = new Float64Array(S * NN).fill(Infinity), from = new Int32Array(S * NN).fill(-1), closed = new Uint8Array(S * NN);
    const heap = new MinHeap();
    const gi = goal % NN, gx = gi % NX, gy = (gi / NX) | 0, gY = sb.y;
    const hcost = (n) => { const k = n % NN; const s = (n / NN) | 0; return Math.hypot((k % NX) - gx, ((k / NX) | 0) - gy) + Math.abs(this.storeys[s].Y + this.hm[s][k] - gY) * 10; };
    g[start] = 0; heap.push(start, hcost(start));
    const D = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.414], [1, -1, 1.414], [-1, 1, 1.414], [-1, -1, 1.414]];
    let found = false, it = 0, best = start, bestH = Infinity;
    while (heap.size && it++ < 3000000) {
      const n = heap.pop();
      if (n === goal) { found = true; break; }
      if (closed[n]) continue;
      closed[n] = 1;
      if (((n / NN) | 0) === sb.s) { const kk = n % NN, hd = Math.hypot((kk % NX) - gx, ((kk / NX) | 0) - gy); if (hd < bestH) { bestH = hd; best = n; } }
      const s = (n / NN) | 0, k = n % NN, i = k % NX, j = (k / NX) | 0;
      const y = this.storeys[s].Y + this.hm[s][k];
      for (const [di, dj, w] of D) {
        const a2 = i + di, b2 = j + dj;
        if (a2 < 0 || b2 < 0 || a2 >= NX || b2 >= NY) continue;
        const k2 = b2 * NX + a2;
        if (di && dj) { // pas de coin coupé
          if (Number.isNaN(this.hm[s][j * NX + a2]) && Number.isNaN(this.hm[s][b2 * NX + i])) continue;
        }
        for (let s2 = 0; s2 < S; s2++) {
          const v = this.hm[s2][k2];
          if (Number.isNaN(v)) continue;
          const y2 = this.storeys[s2].Y + v;
          if (Math.abs(y2 - y) > STEP) continue;
          const n2 = s2 * NN + k2, c = g[n] + w + Math.abs(y2 - y) * 2;
          if (c < g[n2]) { g[n2] = c; from[n2] = n; heap.push(n2, c + hcost(n2)); }
        }
      }
    }
    this.lastIt = it; this.lastFound = found;
    // but isolé (derrière un meuble) : on s'arrête au point accessible le plus proche, à 2,5 m au plus
    let end = goal;
    if (!found) { if (bestH > 25) return null; end = best; }
    const pts = [];
    for (let n = end; n >= 0; n = from[n]) {
      const s = (n / NN) | 0, k = n % NN;
      pts.push([PX0 + ((k % NX) + 0.5) * C, PY0 + (((k / NX) | 0) + 0.5) * C, this.storeys[s].Y + this.hm[s][k]]);
      if (n === start) break;
    }
    pts.reverse();
    if (found) pts.push([b[0], b[1], sb.y]);
    return this.smooth(pts);
  }

  /** Lissage : on saute les points intermédiaires quand le segment reste marchable à plat. */
  smooth(pts) {
    const out = [pts[0]];
    let i = 0;
    while (i < pts.length - 1) {
      let j = Math.min(pts.length - 1, i + 40);
      while (j > i + 1 && !this.clear(pts[i], pts[j])) j--;
      out.push(pts[j]);
      i = j;
    }
    return out;
  }

  clear(a, b) {
    const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05);
    let e = a[2];
    for (let t = 1; t <= n; t++) {
      const s = this.surface(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, e);
      if (!s || Math.abs(s.y - e) > 0.3) return false;
      e = s.y;
    }
    return Math.abs(e - b[2]) < 0.05;
  }
}

class MinHeap {
  constructor() { this.n = []; this.p = []; }
  get size() { return this.n.length; }
  push(v, p) {
    const n = this.n, q = this.p;
    let i = n.length; n.push(v); q.push(p);
    while (i > 0) { const u = (i - 1) >> 1; if (q[u] <= p) break; n[i] = n[u]; q[i] = q[u]; i = u; }
    n[i] = v; q[i] = p;
  }
  pop() {
    const n = this.n, q = this.p, top = n[0], lv = n.pop(), lp = q.pop();
    if (n.length) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n.length) break;
        if (c + 1 < n.length && q[c + 1] < q[c]) c++;
        if (q[c] >= lp) break;
        n[i] = n[c]; q[i] = q[c]; i = c;
      }
      n[i] = lv; q[i] = lp;
    }
    return top;
  }
}

/** Manette virtuelle (écrans tactiles) : renvoie un vecteur [-1, 1]². */
export class Joystick {
  constructor(container) {
    this.el = document.createElement('div');
    this.el.className = 'walk-joy';
    this.el.setAttribute('aria-hidden', 'true');
    this.knob = document.createElement('i');
    this.el.append(this.knob);
    container.append(this.el);
    this.v = [0, 0];
    let id = null, cx = 0, cy = 0;
    const R = 46;
    const set = (x, y) => {
      const d = Math.hypot(x, y), k = d > R ? R / d : 1;
      this.v = [(x * k) / R, (y * k) / R];
      this.knob.style.transform = `translate(${x * k}px, ${y * k}px)`;
    };
    this.el.addEventListener('pointerdown', (e) => {
      e.stopPropagation(); e.preventDefault();
      id = e.pointerId; this.el.setPointerCapture(id);
      const r = this.el.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2;
      set(e.clientX - cx, e.clientY - cy);
      this.onStart?.();
    });
    this.el.addEventListener('pointermove', (e) => { if (e.pointerId === id) set(e.clientX - cx, e.clientY - cy); });
    const end = (e) => { if (e.pointerId !== id) return; id = null; set(0, 0); };
    this.el.addEventListener('pointerup', end);
    this.el.addEventListener('pointercancel', end);
  }
}
