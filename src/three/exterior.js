// Visionneuse extérieure / configurateur : maquette interactive, lots colorés par statut,
// heure de la journée (course réelle du soleil à Oran), météo, quartier réel, vue éclatée.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createRenderer, createComposer, loadHDR, setAnisotropy, tween, whenVisible } from './common.js';
import { createMaterials, buildContext, addStreetFurniture, buildQuartier, streetLabels } from './building.js';
import { buildBuilding, ROOMS_V2, ZONES_V2, MODEL_LOW } from './building-v2.js';
import { LEVELS, PLANS } from './apartment-data.js';
import { sunPosition, sunDirection, smooth } from './sun.js';
import { LOTS, STATUTS } from '../lots.js';
import { CONFIG } from '../config.js';

const BASE = import.meta.env.BASE_URL;
const BEARING = -8.6; // orientation du boulevard Wahrani Boumediene (degrés depuis le nord)

const SKY = {
  day: { hdr: 'day', bg: 1.0, env: 0.5, exposure: 0.9, ptEnv: 1.0, ptExp: 0.8, fog: 0xc9d6e2 },
  dusk: { hdr: 'dusk', bg: 1.0, env: 0.3, exposure: 1.0, ptEnv: 0.9, ptExp: 1.1, fog: 0xd7a98b },
  night: { hdr: 'night', bg: 0.22, env: 0.09, exposure: 1.05, ptEnv: 0.35, ptExp: 1.6, fog: 0x101826 },
  overcast: { hdr: 'overcast', bg: 0.95, env: 0.8, exposure: 0.95, ptEnv: 1.0, ptExp: 0.9, fog: 0xbcc1c6 },
};

const VIEWS = {
  hero: { pos: [-44, 24, 68], target: [0, 13, -6] },
  lots: { pos: [-50, 24, 62], target: [0, 14.5, -7] },
  quartier: { pos: [-150, 125, 170], target: [0, 0, -10] },
  facade: { pos: [3, 6, 70], target: [0, 16, -4] },
  back: { pos: [34, 38, -62], target: [0, 15, -13] },
};

export class ExteriorViewer {
  constructor(container, { onProgress, labelsEl } = {}) {
    this.container = container;
    this.labelsEl = labelsEl;
    this.onProgress = onProgress;
    this.focused = null;
    this.running = false;
    this.visible = true;
    this.photo = null;
    this.hour = 16.5;
    this.weather = 'clair';
    this.labelSets = new Map();
    this.lotsOn = false;
    this.showAll = false; // disponibilité affichée sur tous les lots, ou seulement au survol
    this.hovered = null;
    this.selected = null;
    this.onLotClick = null;
    this.onFrame = null;
  }

  async init() {
    const c = this.container;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'viewer-canvas';
    c.prepend(this.canvas);
    const renderer = (this.renderer = createRenderer(this.canvas));
    setAnisotropy(renderer);

    const scene = (this.scene = new THREE.Scene());
    scene.fog = new THREE.Fog(0xc9d6e2, 220, 900);
    const camera = (this.camera = new THREE.PerspectiveCamera(38, 1, 0.3, 3000));
    camera.position.set(...VIEWS.hero.pos);

    const controls = (this.controls = new OrbitControls(camera, this.canvas));
    controls.target.set(...VIEWS.hero.target);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.minDistance = 22;
    controls.maxDistance = 420;
    controls.maxPolarAngle = THREE.MathUtils.degToRad(72); // jamais sous les toits des voisins
    controls.minPolarAngle = THREE.MathUtils.degToRad(18);
    controls.enableZoom = false;
    this.sway = true;
    this.swayT = 0;
    controls.addEventListener('start', () => { this.sway = false; });
    controls.addEventListener('change', () => this.photo?.cameraMoved());

    this.hemi = new THREE.HemisphereLight(0xdfe7f2, 0xcdb894, 0.55);
    scene.add(this.hemi);
    const sun = (this.sun = new THREE.DirectionalLight(0xffffff, 3));
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 4096);
    Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 45, bottom: -35, near: 1, far: 260 });
    sun.shadow.bias = -0.0003;
    sun.shadow.normalBias = 0.035;
    sun.shadow.radius = 2.5;
    sun.target.position.set(0, 10, -8);
    scene.add(sun, sun.target);

    THREE.DefaultLoadingManager.onProgress = (_u, loaded, total) => this.onProgress?.(loaded / total);
    const M = (this.M = createMaterials());
    const { root, levels, lights } = buildBuilding(M);
    this.levels = levels;
    scene.add(root);
    this.context = buildContext(M);
    scene.add(this.context);
    await addStreetFurniture(this.context, M).catch((e) => console.warn(e));
    this.loadQuartier().catch((e) => console.warn('quartier', e));

    this.buildNightLights(lights);
    this.buildLots();

    const { composer, bloom, ao } = createComposer(renderer, scene, camera, { aoRadius: 2.2, aoIntensity: 3.2 });
    this.composer = composer;
    this.bloom = bloom;
    this.ao = ao;

    await this.applyLighting({ final: true });

    this.bindPointer();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(c);
    this.resize();
    whenVisible(c, (v) => { this.visible = v; if (v) this.start(); });
    this.start();
    if (CONFIG.ville3d?.cleGoogle) this.loadRealCity();
  }

  /* ------------------------------------------------------------ */
  /* Quartier réel (OpenStreetMap) et ville Google en option       */
  /* ------------------------------------------------------------ */
  async loadQuartier() {
    const res = await fetch(BASE + 'assets/context/quartier.json');
    if (!res.ok) return;
    const data = await res.json();
    this.quartier = data;
    this.context.add(buildQuartier(this.M, data));
    this.streets = streetLabels(data);
  }

  async loadRealCity() {
    const { RealCity } = await import('./realcity.js');
    const v = CONFIG.ville3d;
    const city = new RealCity({ apiKey: v.cleGoogle, lat: v.lat, lon: v.lon, cap: v.cap, decalage: v.decalage });
    this.scene.add(city.root);
    const ok = await city.start(this);
    if (!ok) return;
    this.city = city;
    this.context.visible = false;
    this.applyLighting({ final: true });
    this.container.dispatchEvent(new CustomEvent('city', { detail: { attributions: city.attributions() } }));
    if (new URLSearchParams(location.search).has('calage')) this.enableCalibration();
  }

  /** Outil de recalage de la ville Google (?calage) : flèches, Q/D rotation, R/F hauteur. */
  enableCalibration() {
    const box = document.createElement('pre');
    box.className = 'viewer-message';
    box.style.textAlign = 'left';
    this.container.append(box);
    const r = this.city.root, p = this.city.pivot;
    const show = () => { box.textContent = `Recalage : flèches = déplacer, Q/D = tourner, R/F = monter/descendre\ncap: ${THREE.MathUtils.radToDeg(p.rotation.y).toFixed(2)}, decalage: { x: ${r.position.x.toFixed(2)}, y: ${r.position.y.toFixed(2)}, z: ${r.position.z.toFixed(2)} }`; };
    window.addEventListener('keydown', (e) => {
      const s = e.shiftKey ? 2.5 : 0.5;
      const k = e.key.toLowerCase();
      if (k === 'arrowleft') r.position.x -= s; else if (k === 'arrowright') r.position.x += s;
      else if (k === 'arrowup') r.position.z -= s; else if (k === 'arrowdown') r.position.z += s;
      else if (k === 'q') p.rotation.y += THREE.MathUtils.degToRad(e.shiftKey ? 2 : 0.25);
      else if (k === 'd') p.rotation.y -= THREE.MathUtils.degToRad(e.shiftKey ? 2 : 0.25);
      else if (k === 'r') r.position.y += s; else if (k === 'f') r.position.y -= s;
      else return;
      e.preventDefault();
      show();
    });
    show();
  }

  /* ------------------------------------------------------------ */
  /* Lumière : heure, soleil réel, météo                           */
  /* ------------------------------------------------------------ */
  buildNightLights(anchors) {
    this.nightLights = [];
    const add = (light, base) => { light.userData.base = base; this.scene.add(light); this.nightLights.push(light); };
    for (const a of anchors) {
      if (a.type === 'loggia') {
        const l = new THREE.PointLight(0xffd29c, 0, 7, 2);
        l.position.copy(a.pos);
        add(l, 9);
      } else if (a.type === 'sign') {
        const l = new THREE.SpotLight(0xffe0b0, 0, 14, 0.9, 0.9, 1.6);
        l.position.copy(a.pos);
        l.target.position.set(a.pos.x, 0, 0);
        this.scene.add(l.target);
        add(l, 70);
      } else if (a.type === 'entry') {
        const l = new THREE.PointLight(0xffd7a8, 0, 6, 2);
        l.position.copy(a.pos);
        add(l, 6);
      }
    }
    for (const x of [-5.2, -0.3, 4.9]) {
      const s = new THREE.SpotLight(0xffd59e, 0, 45, 0.3, 0.7, 1.2);
      s.position.set(x, 0.12, 0.9);
      s.target.position.set(x, 24, -0.1);
      this.scene.add(s.target);
      add(s, 900);
    }
  }

  setTime(hour, { final = true } = {}) {
    this.hour = hour;
    return this.applyLighting({ final });
  }

  setWeather(w) {
    this.weather = w;
    this.setRain(w === 'pluie');
    const wet = w === 'pluie';
    for (const m of [this.M.asphalt, this.M.sidewalk, this.M.road, this.M.deck]) {
      if (!m) continue;
      m.userData.dryRough ??= m.roughness;
      m.roughness = wet ? 0.18 : m.userData.dryRough;
      m.envMapIntensity = wet ? 1.8 : 1;
    }
    return this.applyLighting({ final: true });
  }

  async applyLighting({ final = true } = {}) {
    const { azimuth, elevation: el } = sunPosition(this.hour);
    const cloudy = this.weather !== 'clair';
    const name = cloudy ? (el > 2 ? 'overcast' : el > -6 ? 'dusk' : 'night') : (el > 9 ? 'day' : el > -5 ? 'dusk' : 'night');
    const S = SKY[name];
    this.ambiance = name;
    const s = this.scene;
    if (name !== this.skyName) {
      this.skyName = name;
      const hdr = await loadHDR(S.hdr);
      if (this.skyName === name) { s.background = hdr; s.environment = hdr; }
    }
    const night = 1 - smooth(-7, 2, el);
    const sunUp = smooth(-1, 12, el);
    s.backgroundIntensity = S.bg * (cloudy && name === 'dusk' ? 0.7 : 1);
    s.environmentIntensity = S.env;
    s.fog.color.setHex(S.fog);
    s.fog.near = this.weather === 'pluie' ? 40 : cloudy ? 90 : 220;
    s.fog.far = this.weather === 'pluie' ? 320 : cloudy ? 560 : 900;
    this.renderer.toneMappingExposure = S.exposure;
    this.bloom.intensity = 0.15 + 0.85 * night;

    // soleil (ou lune la nuit)
    const target = this.sun.target.position;
    if (el > -1) {
      const dir = sunDirection(azimuth, Math.max(el, 1.5), BEARING);
      this.sun.position.copy(target).addScaledVector(dir, 110);
      const warm = new THREE.Color(0xff8a40), white = new THREE.Color(0xffeed4);
      this.sun.color.copy(warm).lerp(white, smooth(2, 30, el));
      this.sun.intensity = 5.6 * sunUp * (cloudy ? 0.1 : 1);
    } else {
      this.sun.position.copy(target).add(new THREE.Vector3(-30, 60, 25));
      this.sun.color.setHex(0x9fb6ff);
      this.sun.intensity = 0.12 * night;
    }
    this.hemi.intensity = 0.55 * (1 - night * 0.85) * (cloudy ? 1.5 : 1);

    // éclairages artificiels selon la nuit
    const n = night, M = this.M;
    this.nightFactor = n;
    M.interiorLit.emissiveIntensity = 2.4 * n;
    M.shopLit.emissiveIntensity = 1.8 * n;
    M.downlight.emissiveIntensity = 0.4 + 7 * n;
    M.sign.emissiveIntensity = 1.6 * n;
    M.neighbourWinLit.emissiveIntensity = 1.3 * n;
    M.roomSideLit.emissiveIntensity = 0.7 * n;
    M.roomCeilLit.emissiveIntensity = 1.1 * n;
    M.curtainLit.emissiveIntensity = 1.4 * n;
    for (const l of this.nightLights) l.intensity = l.userData.base * n;
    this.city?.setBrightness((0.2 + 0.8 * (1 - night)) * (cloudy ? 0.85 : 1));
    this.renderer.shadowMap.needsUpdate = true;
    if (final) {
      if (this.photo?.active) this.applyPT(true);
      this.photo?.sceneChanged();
    }
    return { elevation: el, azimuth, sky: name };
  }

  setRain(on) {
    if (on && !this.rain) {
      const N = 6000;
      const pos = new Float32Array(N * 6);
      const r = () => Math.random();
      for (let i = 0; i < N; i++) {
        const x = (r() - 0.5) * 140, y = r() * 60, z = (r() - 0.5) * 140;
        pos.set([x, y, z, x + 0.05, y - 0.7, z + 0.02], i * 6);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      this.rain = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xc3ccd6, transparent: true, opacity: 0.42, depthWrite: false }));
      this.rain.frustumCulled = false;
      this.scene.add(this.rain);
    }
    if (this.rain) this.rain.visible = on;
  }

  updateRain() {
    if (!this.rain?.visible) return;
    const a = this.rain.geometry.attributes.position;
    const t = this.controls.target;
    this.rain.position.set(t.x, 0, t.z);
    for (let i = 0; i < a.count; i += 2) {
      let y = a.getY(i) - 0.55;
      if (y < 0) y += 60;
      a.setY(i, y);
      a.setY(i + 1, y - 0.7);
    }
    a.needsUpdate = true;
  }

  /** Lancer de rayons : ciel réel, sans lumière d'appoint, sans la ville Google (trop lourde). */
  applyPT(on) {
    const S = SKY[this.ambiance];
    this.hemi.visible = !on;
    if (this.rain) this.rain.visible = !on && this.weather === 'pluie';
    if (this.city) { this.city.root.visible = !on; this.context.visible = on; }
    if (on) { this.scene.environmentIntensity = S.ptEnv; this.ptExposure = S.ptExp; }
    else { this.ptExposure = null; this.scene.environmentIntensity = S.env; }
  }

  /* ------------------------------------------------------------ */
  /* Lots (volumes colorés par statut)                             */
  /* ------------------------------------------------------------ */
  buildLots() {
    this.lotObjs = new Map();
    for (const lot of LOTS) {
      const L = LEVELS.find((l) => l.id === lot.level);
      let x0, x1, z0, z1, boxes = null;
      if (lot.zone) {
        // logement : union des zones du plan (étages 1 à 5 : logement 1 ou 2 ; 6e-7e : F4)
        boxes = ZONES_V2[L.kind === 'F4' ? 'F4' : 'L'][lot.zone];
        x0 = Math.min(...boxes.map((b) => b.x0)); x1 = Math.max(...boxes.map((b) => b.x1));
        z0 = Math.min(...boxes.map((b) => b.z0)); z1 = Math.max(...boxes.map((b) => b.z1));
      } else if (lot.room) {
        const r = PLANS.RDC.rooms.find((x) => x.id === lot.room);
        x0 = r.x0 + 0.06; x1 = r.x1 - 0.06; z0 = r.z0 + 0.06; z1 = r.z1 > -0.2 ? 0.08 : r.z1 - 0.06;
      } else {
        x0 = -7.5; x1 = 7.5; z0 = -L.depth - 0.06; z1 = 0.08;
      }
      const y0 = L.y + 0.05, y1 = L.y + L.h - 0.32;
      const st = STATUTS[lot.statut] || STATUTS.disponible;
      const mat = new THREE.MeshStandardMaterial({ color: st.color, emissive: st.color, emissiveIntensity: 0.45, transparent: true, opacity: 0.55, roughness: 0.18, metalness: 0.1, depthWrite: false });
      const mk = (a0, a1, c0, c1) => new THREE.BoxGeometry(a1 - a0, y1 - y0, c1 - c0).translate((a0 + a1) / 2, (y0 + y1) / 2, (c0 + c1) / 2);
      const geo = boxes ? mergeGeometries(boxes.map((b) => mk(b.x0 + 0.04, b.x1 - 0.04, b.z0 + 0.04, b.z1 - 0.04))) : mk(x0, x1, z0, z1);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.userData.lot = lot.id;
      mesh.renderOrder = 5;
      const edgeMat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 });
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo), edgeMat);
      edges.renderOrder = 6;
      const grp = new THREE.Group();
      grp.add(mesh, edges);
      grp.visible = false;
      grp.userData.keep = true;
      this.levels[lot.level].add(grp);
      this.lotObjs.set(lot.id, { lot, grp, mesh, mat, edgeMat, anchor: new THREE.Vector3((x0 + x1) / 2, (y0 + y1) / 2, z1 + 0.2), right: new THREE.Vector3(7.8, (y0 + y1) / 2, 0.2) });
    }
  }

  /** Volumes visibles seulement hors vue intérieure d'un étage. */
  applyLotVisibility() {
    const show = this.lotsOn && !this.focused;
    for (const o of this.lotObjs.values()) o.grp.visible = show;
    for (const it of this.labelSets.get('lots') || []) it.el.classList.toggle('is-off', !show || !it.obj.labelOn);
  }

  setLotsVisible(on) {
    this.lotsOn = on;
    this.applyLotVisibility();
    if (!on) { this.hover(null); this.select(null); }
    this.setLabels('lots', on ? [...this.lotObjs.values()].map((o) => ({
      text: o.lot.id, sub: o.lot.type, cls: 'lot-label', action: () => this.onLotClick?.(o.lot.id), obj: o, maxDist: 115,
    })) : []);
    this.refreshLotLook();
  }

  setLotStatus(id, statut) {
    const o = this.lotObjs.get(id);
    if (!o) return;
    const st = STATUTS[statut] || STATUTS.disponible;
    o.mat.color.setHex(st.color);
    o.mat.emissive.setHex(st.color);
  }

  hover(id) {
    if (this.hovered === id) return;
    this.hovered = id;
    this.refreshLotLook();
    this.canvas.style.cursor = id ? 'pointer' : '';
  }

  select(id) {
    this.selected = id;
    this.refreshLotLook();
  }

  setShowAll(on) {
    this.showAll = on;
    this.refreshLotLook();
  }

  refreshLotLook() {
    for (const [id, o] of this.lotObjs) {
      const sel = id === this.selected, hov = id === this.hovered;
      const base = this.showAll ? (this.selected ? 0.25 : 0.5) : 0;
      o.mat.opacity = sel ? 0.62 : hov ? 0.5 : base;
      o.mat.emissiveIntensity = sel ? 0.9 : hov ? 0.7 : 0.45;
      o.edgeMat.opacity = sel || hov ? 0.9 : this.showAll ? 0.6 : 0;
      o.labelOn = this.showAll || sel || hov;
    }
    for (const it of this.labelSets.get('lots') || []) it.el.classList.toggle('is-off', !it.obj.labelOn || !!this.focused);
  }

  pickLot(clientX, clientY) {
    if (!this.lotsOn) return null;
    const r = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, this.camera);
    const meshes = [...this.lotObjs.values()].map((o) => o.mesh);
    return ray.intersectObjects(meshes, false)[0]?.object.userData.lot ?? null;
  }

  bindPointer() {
    let down = null;
    this.canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; });
    this.canvas.addEventListener('pointermove', (e) => { if (!down && this.lotsOn && e.pointerType === 'mouse') this.hover(this.pickLot(e.clientX, e.clientY)); });
    this.canvas.addEventListener('pointerup', (e) => {
      if (!down) return;
      const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
      down = null;
      if (moved > 6 || !this.lotsOn) return;
      this.onLotClick?.(this.pickLot(e.clientX, e.clientY));
    });
  }

  flyToLot(id) {
    const o = this.lotObjs.get(id);
    if (!o) return;
    const L = LEVELS.find((l) => l.id === o.lot.level);
    const y = L.y + L.h / 2;
    this.sway = false;
    return this.flyTo(new THREE.Vector3(-46, y + 7, 52), new THREE.Vector3(6, y, -6));
  }

  /** Position écran d'un lot (pour placer sa fiche). */
  projectLot(id) {
    const o = this.lotObjs.get(id);
    if (!o) return null;
    const w = this.container.clientWidth, h = this.container.clientHeight;
    const scr = (v) => { const p = v.clone(); p.y += o.grp.parent.position.y; p.project(this.camera); return { x: ((p.x + 1) / 2) * w, y: ((1 - p.y) / 2) * h, z: p.z }; };
    const a = scr(o.anchor), r = scr(o.right);
    return { x: a.x, y: a.y, right: Math.max(a.x, r.x), visible: a.z < 1 };
  }

  /* ------------------------------------------------------------ */
  /* Quartier : repères et rues                                    */
  /* ------------------------------------------------------------ */
  showQuartier(on) {
    if (!on) { this.setLabels('pois', []); return; }
    const items = [{ text: 'Résidence Trait d’Union', sub: '5 appartements, commerces', cls: 'pin-label is-main', pos: new THREE.Vector3(0, 36, -6) }];
    for (const p of (this.quartier?.pois || []).slice(0, 8)) {
      items.push({ text: p.n, sub: `à ${Math.max(10, Math.round(p.d / 10) * 10)} m`, cls: 'pin-label', pos: new THREE.Vector3(p.x, 10, p.z) });
    }
    for (const s of this.streets || []) items.push({ text: s.n, cls: 'street-label', pos: new THREE.Vector3(s.x, 1.5, s.z) });
    this.setLabels('pois', items);
    this.sway = false;
    return this.setView('quartier');
  }

  /* ------------------------------------------------------------ */
  /* Étiquettes HTML suivant la 3D                                 */
  /* ------------------------------------------------------------ */
  setLabels(name, items) {
    for (const it of this.labelSets.get(name) || []) it.el.remove();
    const out = [];
    for (const it of items) {
      const el = document.createElement(it.action ? 'button' : 'span');
      if (it.action) { el.type = 'button'; el.addEventListener('click', it.action); }
      el.className = `room-label ${it.cls || ''}`;
      el.innerHTML = `<b>${it.text}</b>${it.sub ? `<small>${it.sub}</small>` : ''}`;
      this.labelsEl?.append(el);
      out.push({ el, pos: it.pos, obj: it.obj, maxDist: it.maxDist });
    }
    this.labelSets.set(name, out);
  }

  updateLabels() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    const v = new THREE.Vector3();
    const camDist = this.camera.position.distanceTo(this.controls.target);
    for (const set of this.labelSets.values()) {
      for (const { el, pos, obj, maxDist } of set) {
        if (maxDist && camDist > maxDist) { el.style.opacity = 0; el.style.pointerEvents = 'none'; continue; }
        el.style.pointerEvents = '';
        if (obj) { v.copy(obj.anchor); v.y += obj.grp.parent.position.y; } else v.copy(pos);
        v.project(this.camera);
        el.style.transform = `translate(-50%, -50%) translate(${((v.x + 1) / 2) * w}px, ${((1 - v.y) / 2) * h}px)`;
        el.style.opacity = v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1 ? 0 : 1;
      }
    }
  }

  /* ------------------------------------------------------------ */
  /* Caméra, vue éclatée                                           */
  /* ------------------------------------------------------------ */
  setView(name) {
    const v = VIEWS[name];
    if (!v) return;
    this.sway = false;
    return this.flyTo(new THREE.Vector3(...v.pos), new THREE.Vector3(...v.target));
  }

  flyTo(pos, target, duration = 1400) {
    const c = this.camera, ctl = this.controls;
    const k = Math.min(2, Math.max(1, 1.25 / Math.max(c.aspect, 0.3))); // recul sur écran vertical
    if (k > 1) pos = pos.clone().sub(target).multiplyScalar(k).add(target);
    const p0 = c.position.clone(), t0 = ctl.target.clone();
    return tween(duration, (t) => {
      c.position.lerpVectors(p0, pos, t);
      ctl.target.lerpVectors(t0, target, t);
      ctl.update();
    }, () => this.photo?.cameraMoved());
  }

  setExplore(on) {
    this.controls.enableZoom = on;
    this.sway = false;
  }

  async focusLevel(id) {
    const idx = LEVELS.findIndex((l) => l.id === id);
    this.focused = idx >= 0 ? id : null;
    const lift = id === 'rdc' || id === 'ss' || id === 'mez' ? 48 : 16; // niveaux bas : étages soulevés au-dessus de la caméra plongeante
    const targets = {};
    LEVELS.forEach((L, i) => { targets[L.id] = idx >= 0 && i > idx ? lift : 0; });
    const starts = Object.fromEntries(LEVELS.map((L) => [L.id, this.levels[L.id].position.y]));
    for (const L of LEVELS) {
      const g = this.levels[L.id];
      const sel = L.id === this.focused;
      if (g.userData.inside) g.userData.inside.visible = sel;
      if (g.userData.plates) g.userData.plates.visible = !sel;
    }
    this.roomLabels(idx >= 0 ? LEVELS[idx] : null);
    this.applyLotVisibility();
    // sous-sol : le sol du quartier le recouvre, on le masque le temps de la visite du niveau
    const under = this.focused === 'ss';
    if (under && !this.underHidden) { this.underHidden = [this.context, this.city?.root].filter(Boolean).map((o) => [o, o.visible]); this.underHidden.forEach(([o]) => { o.visible = false; }); }
    else if (!under && this.underHidden) { this.underHidden.forEach(([o, v]) => { o.visible = v; }); this.underHidden = null; }
    const anim = tween(1100, (t) => {
      for (const L of LEVELS) this.levels[L.id].position.y = starts[L.id] + (targets[L.id] - starts[L.id]) * t;
      this.renderer.shadowMap.needsUpdate = true;
    }, () => { this.renderer.shadowMap.needsUpdate = true; this.photo?.sceneChanged(); });
    if (idx >= 0) {
      const L = LEVELS[idx];
      const y = L.y + 1;
      const cz = -L.depth / 2;
      this.sway = false;
      // niveaux bas : vue plongeante, sinon l'immeuble voisin de gauche (16,60 m) masque le plan
      const low = L.id === 'rdc' || L.id === 'ss' || L.id === 'mez';
      const from = low ? new THREE.Vector3(-3, y + 30, cz + 15) : new THREE.Vector3(-19, y + 24, cz + 22);
      await Promise.all([anim, this.flyTo(from, new THREE.Vector3(0, y, cz))]);
    } else {
      await anim;
    }
  }

  roomLabels(level) {
    const v2 = level && (level.kind === 'L' ? ROOMS_V2.L : level.kind === 'F4' ? ROOMS_V2.F4 : null);
    if (v2) {
      this.setLabels('rooms', v2.filter((r) => r.lg).map((r) => ({ text: r.name, pos: new THREE.Vector3(r.cx, level.y + 0.4, r.cz) })));
      return;
    }
    // sous-sol et RDC : pièces du permis (étude, décalage de la file 5 : y + 1,30)
    const low = level && MODEL_LOW[level.id];
    if (low) {
      this.setLabels('rooms', low.map(([name, , x, y]) => ({ text: name, pos: new THREE.Vector3(x - 7.4, level.y + 0.8, -(y + 1.3)) })));
      return;
    }
    const plan = level && level.id === 'rdc' ? PLANS.RDC : null;
    if (!plan) { this.setLabels('rooms', []); return; }
    this.setLabels('rooms', plan.rooms.filter((r) => r.type !== 'circ' && r.type !== 'tech')
      .map((r) => ({ text: r.name, pos: new THREE.Vector3(r.cx, level.y + 0.4, r.cz) })));
  }

  applySway() {
    this.swayT += 1 / 60;
    const c = this.controls;
    if (!this.swayBase) {
      const off = this.camera.position.clone().sub(c.target);
      this.swayBase = { r: off.length(), theta: Math.atan2(off.x, off.z), y: off.y };
    }
    const b = this.swayBase;
    const th = b.theta + Math.sin(this.swayT * 0.16) * 0.32;
    const rh = Math.sqrt(b.r * b.r - b.y * b.y);
    this.camera.position.set(c.target.x + Math.sin(th) * rh, c.target.y + b.y, c.target.z + Math.cos(th) * rh);
  }

  setShift(target, duration = 900) {
    const from = this.shift || 0;
    return tween(duration, (t) => { this.shift = from + (target - from) * t; this.applyShift(); });
  }

  applyShift() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    if (!w || !h) return;
    if (Math.abs(this.shift || 0) > 1e-4) this.camera.setViewOffset(w, h, -w * this.shift, 0, w, h);
    else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
    this.photo?.cameraMoved();
  }

  resize() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    this.applyShift();
    this.city?.resize();
    this.photo?.resize(w, h);
  }

  start() {
    if (this.running) return;
    this.running = true;
    const loop = () => {
      if (!this.visible || !this.running || this.paused) { this.running = false; return; }
      if (this.sway && !this.photo?.active) this.applySway();
      this.controls.update();
      this.updateRain();
      this.city?.update();
      if (!this.photo?.active) this.composer.render();
      this.updateLabels();
      this.onFrame?.();
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }

  async togglePhoto() {
    const { PhotoMode } = await import('./pathtrace.js');
    if (!this.photo) this.photo = new PhotoMode(this.container, this.scene, this.camera, { exposure: () => this.ptExposure ?? this.renderer.toneMappingExposure });
    const on = !this.photo.active;
    const lotsWere = this.lotsOn;
    if (on && lotsWere) for (const o of this.lotObjs.values()) o.grp.visible = false;
    this.applyPT(on);
    try {
      const r = await this.photo.toggle();
      if (!r) { this.applyPT(false); if (lotsWere) for (const o of this.lotObjs.values()) o.grp.visible = true; }
      return r;
    } catch (e) { this.applyPT(false); if (lotsWere) for (const o of this.lotObjs.values()) o.grp.visible = true; throw e; }
  }
}
