// Visite photoréaliste à 360° : panoramas équirectangulaires calculés dans Blender (Cycles), un par
// pièce, reliés par des flèches au sol. Glisser pour tourner, molette ou pincement pour zoomer.
// Données : public/img/360/pano.json  { logements: { L1: { titre, pieces: [{ id, nom, img, pos: [x, z], liens: [id…] }] } } }
import * as THREE from 'three';

const BASE = import.meta.env.BASE_URL + 'img/360/';

export class PanoViewer {
  constructor(container, { onRoom } = {}) {
    this.container = container;
    this.onRoom = onRoom;
    this.yaw = 0; this.pitch = 0; this.fov = 72;
    this.cache = new Map();
  }

  async init(data, apt, start) {
    this.data = data;
    const c = this.container;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'viewer-canvas pano-canvas';
    c.prepend(this.canvas);
    const r = (this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true }));
    r.setPixelRatio(Math.min(2, devicePixelRatio));
    r.outputColorSpace = THREE.SRGBColorSpace;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(this.fov, 1, 0.1, 100);
    const geo = new THREE.SphereGeometry(50, 96, 64); geo.scale(-1, 1, 1);
    this.matA = new THREE.MeshBasicMaterial({ transparent: true, opacity: 1, depthWrite: false });
    this.matB = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false });
    this.sphA = new THREE.Mesh(geo, this.matA); this.sphB = new THREE.Mesh(geo, this.matB);
    this.sphB.renderOrder = 1;
    this.scene.add(this.sphA, this.sphB);
    this.hot = new THREE.Group(); this.scene.add(this.hot);
    this.bind();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(c); this.resize();
    await this.show(apt, start, { instant: true });
    this.loop();
  }

  texture(file) {
    if (this.cache.has(file)) return this.cache.get(file);
    const p = new Promise((res, rej) => new THREE.TextureLoader().load(BASE + file, (t) => {
      t.colorSpace = THREE.SRGBColorSpace; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false;
      t.anisotropy = this.renderer.capabilities.getMaxAnisotropy(); res(t);
    }, undefined, rej));
    this.cache.set(file, p);
    return p;
  }

  async show(apt, id, { instant = false, keepView = false } = {}) {
    const A = this.data.logements[apt];
    const room = A.pieces.find((p) => p.id === id) || A.pieces[0];
    this.apt = apt; this.room = room;
    // aperçu léger puis image nette
    const low = await this.texture(room.img.replace('.webp', '-s.webp')).catch(() => null);
    const swap = (tex) => {
      if (instant || !this.matA.map) { this.matA.map = tex; this.matA.needsUpdate = true; return; }
      this.matB.map = tex; this.matB.needsUpdate = true; this.matB.opacity = 0;
      this.fade = { t: 0 };
    };
    if (low) swap(low);
    this.texture(room.img).then((hi) => {
      if (this.room !== room) return;
      if (this.fade) { this.pendingHi = hi; return; }
      this.matA.map = hi; this.matA.needsUpdate = true;
    });
    if (room.regard != null && !keepView) {
      // regard = position u (0..1) dans l'image ; lacet tel que la caméra regarde cette direction
      const phi = room.regard * 2 * Math.PI;
      this.yaw = Math.atan2(-Math.cos(phi), -Math.sin(phi)); this.pitch = -0.08;
    }
    this.placeHotspots(A, room);
    this.onRoom?.(room);
    // préchargement des pièces voisines
    room.liens.forEach((l) => { const n = A.pieces.find((p) => p.id === (l.to ?? l)); if (n) this.texture(n.img.replace('.webp', '-s.webp')).catch(() => {}); });
  }

  /** Flèches (cercle et chevron) posées dans l'image à l'endroit exact calculé dans Blender (u, v),
   * avec le nom de la pièce. Toujours tournées vers le visiteur. */
  placeHotspots(A, room) {
    this.hot.clear();
    for (const l of room.liens) {
      const v = Math.min(0.47, Math.max(0.40, l.v));          // au-dessus du sol, juste sous l'horizon
      const phi = l.u * 2 * Math.PI, theta = (1 - v) * Math.PI;
      const dir = new THREE.Vector3(Math.cos(phi) * Math.sin(theta), Math.cos(theta), Math.sin(phi) * Math.sin(theta));
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.badge(l.nom), depthTest: false, transparent: true }));
      sp.position.copy(dir.multiplyScalar(8));
      sp.scale.set(3.0, 1.5, 1);
      sp.renderOrder = 3;
      sp.userData = { to: l.to };
      this.hot.add(sp);
    }
  }

  /** Pastille : cercle blanc avec chevron, nom de la pièce dessous. */
  badge(text) {
    this.badges ??= new Map();
    if (this.badges.has(text)) return this.badges.get(text);
    const c = document.createElement('canvas'); c.width = 512; c.height = 256;
    const g = c.getContext('2d');
    g.fillStyle = 'rgba(20,18,16,0.35)'; g.beginPath(); g.arc(256, 86, 62, 0, 2 * Math.PI); g.fill();
    g.strokeStyle = '#fff'; g.lineWidth = 9; g.beginPath(); g.arc(256, 86, 56, 0, 2 * Math.PI); g.stroke();
    g.lineWidth = 11; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(226, 102); g.lineTo(256, 68); g.lineTo(286, 102); g.stroke();
    g.font = '600 40px Archivo, Arial, sans-serif'; g.textAlign = 'center';
    const w = g.measureText(text).width + 40;
    g.fillStyle = 'rgba(248,247,244,0.94)'; g.fillRect(256 - w / 2, 170, w, 58);
    g.fillStyle = '#231b16'; g.fillText(text, 256, 212);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    this.badges.set(text, t);
    return t;
  }

  bind() {
    const el = this.canvas; let drag = null; const pts = new Map(); let pinch = null;
    el.addEventListener('pointerdown', (e) => { pts.set(e.pointerId, e); el.setPointerCapture(e.pointerId); drag = { x: e.clientX, y: e.clientY, yaw: this.yaw, pitch: this.pitch, moved: 0 }; });
    el.addEventListener('pointermove', (e) => {
      pts.set(e.pointerId, e);
      if (pts.size === 2) {
        const [a, b] = [...pts.values()]; const d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
        if (!pinch) pinch = { d, fov: this.fov }; else this.setFov(pinch.fov * pinch.d / d);
        return;
      }
      if (!drag) return;
      const k = this.fov / el.clientHeight * Math.PI / 180;
      drag.moved += Math.abs(e.movementX) + Math.abs(e.movementY);
      this.yaw = drag.yaw + (e.clientX - drag.x) * k;
      this.pitch = THREE.MathUtils.clamp(drag.pitch + (e.clientY - drag.y) * k, -1.3, 1.3);
    });
    const end = (e) => {
      pts.delete(e.pointerId); if (pts.size < 2) pinch = null;
      if (drag && drag.moved < 6 && e.type === 'pointerup') this.click(e);
      drag = null;
    };
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
    el.addEventListener('wheel', (e) => { e.preventDefault(); this.setFov(this.fov + Math.sign(e.deltaY) * 4); }, { passive: false });
  }

  setFov(f) { this.fov = THREE.MathUtils.clamp(f, 35, 90); this.camera.fov = this.fov; this.camera.updateProjectionMatrix(); }

  click(e) {
    const r = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, this.camera);
    ray.camera = this.camera;
    const hit = ray.intersectObjects(this.hot.children, false)[0];
    if (hit) this.go(hit.object.userData.to);
  }

  go(id) { return this.show(this.apt, id); }

  resize() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }

  loop() {
    if (this.disposed) return;
    if (this.fade) {
      this.fade.t = Math.min(1, this.fade.t + 0.045);
      this.matB.opacity = this.fade.t;
      if (this.fade.t >= 1) {
        this.matA.map = this.pendingHi || this.matB.map; this.matA.needsUpdate = true; this.pendingHi = null;
        this.matB.opacity = 0; this.fade = null;
      }
    }
    const e = new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ');
    this.camera.quaternion.setFromEuler(e);
    this.renderer.render(this.scene, this.camera);
    requestAnimationFrame(() => this.loop());
  }

  dispose() { this.disposed = true; this.ro?.disconnect(); this.renderer?.dispose(); this.canvas?.remove(); }
}
