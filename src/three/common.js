// Socle 3D partagé : moteur de rendu, post-traitement, environnements HDRI,
// matériaux PBR et utilitaires de géométrie (UV en mètres, fusion par matériau).
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  EffectComposer, RenderPass, EffectPass, SMAAEffect, BloomEffect,
  ToneMappingEffect, ToneMappingMode, VignetteEffect, HueSaturationEffect, BrightnessContrastEffect,
} from 'postprocessing';
import { N8AOPostPass } from 'n8ao';

const BASE = import.meta.env.BASE_URL + 'assets/';

/* ------------------------------------------------------------------ */
/* Moteur de rendu + composition                                       */
/* ------------------------------------------------------------------ */
export function createRenderer(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: false, stencil: false, depth: true,
    powerPreference: 'high-performance', preserveDrawingBuffer: false,
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping; // géré par le post-traitement
  return renderer;
}

export function createComposer(renderer, scene, camera, { aoRadius = 2.5, aoIntensity = 2.2 } = {}) {
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType });
  composer.addPass(new RenderPass(scene, camera));

  const size = renderer.getSize(new THREE.Vector2());
  const ao = new N8AOPostPass(scene, camera, size.x, size.y);
  ao.configuration.aoRadius = aoRadius;
  ao.configuration.distanceFalloff = 1.0;
  ao.configuration.intensity = aoIntensity;
  ao.configuration.halfRes = true;
  ao.configuration.depthAwareUpsampling = true;
  ao.setQualityMode('Medium');
  composer.addPass(ao);

  const bloom = new BloomEffect({ intensity: 0.0, luminanceThreshold: 1.1, luminanceSmoothing: 0.25, mipmapBlur: true, radius: 0.7 });
  const tone = new ToneMappingEffect({ mode: ToneMappingMode.AGX });
  const vignette = new VignetteEffect({ offset: 0.3, darkness: 0.4 });
  const grade = new HueSaturationEffect({ saturation: 0.1 });
  const contrast = new BrightnessContrastEffect({ contrast: 0.12 });
  const smaa = new SMAAEffect();
  composer.addPass(new EffectPass(camera, bloom, tone, grade, contrast, vignette));
  composer.addPass(new EffectPass(camera, smaa));
  return { composer, ao, bloom, tone };
}

/* ------------------------------------------------------------------ */
/* Environnements HDRI                                                 */
/* ------------------------------------------------------------------ */
const hdrCache = new Map();
export function loadHDR(name) {
  if (!hdrCache.has(name)) {
    hdrCache.set(name, new HDRLoader().loadAsync(`${BASE}hdri/${name}.hdr`).then((t) => {
      t.mapping = THREE.EquirectangularReflectionMapping;
      return t;
    }));
  }
  return hdrCache.get(name);
}

/* ------------------------------------------------------------------ */
/* Textures & matériaux PBR                                            */
/* ------------------------------------------------------------------ */
const texLoader = new THREE.TextureLoader();
const imgCache = new Map();
let maxAniso = 8;
export function setAnisotropy(renderer) { maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()); }

function tex(name, kind, tile, srgb) {
  const key = `${name}/${kind}`;
  if (!imgCache.has(key)) imgCache.set(key, texLoader.load(`${BASE}textures/${name}/${kind}.jpg`));
  const base = imgCache.get(key);
  const t = base.clone();
  t.source = base.source; // partage de l'image
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(1 / tile, 1 / tile);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = maxAniso;
  t.needsUpdate = true;
  return t;
}

/**
 * Matériau PBR texturé. `tile` = taille en mètres d'une répétition de texture.
 * `maps` : sous-ensemble de ['diff','nor','rough'] à utiliser.
 */
export function pbr(name, { tile = 2, color = 0xffffff, maps = ['diff', 'nor', 'rough'], normalScale = 1, roughness = 1, metalness = 0, envMapIntensity = 1, physical = false, ...rest } = {}) {
  const Mat = physical ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial;
  const m = new Mat({ color, roughness, metalness, envMapIntensity, ...rest });
  if (maps.includes('diff')) m.map = tex(name, 'diff', tile, true);
  if (maps.includes('nor')) { m.normalMap = tex(name, 'nor', tile, false); m.normalScale.set(normalScale, normalScale); }
  if (maps.includes('rough')) m.roughnessMap = tex(name, 'rough', tile, false);
  return m;
}

/* ------------------------------------------------------------------ */
/* Géométrie : boîtes avec UV en mètres                                */
/* ------------------------------------------------------------------ */
/** Boîte centrée en (x,y,z) avec UV projetées en coordonnées mètres (continuité des textures). */
export function boxGeo(w, h, d, x = 0, y = 0, z = 0) {
  const g = new THREE.BoxGeometry(w, h, d);
  g.translate(x, y, z);
  worldUV(g);
  return g;
}

export function worldUV(g) {
  const p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const nx = Math.abs(n.getX(i)), ny = Math.abs(n.getY(i));
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    if (nx > 0.5) uv.setXY(i, z * Math.sign(n.getX(i)), y);
    else if (ny > 0.5) uv.setXY(i, x, z);
    else uv.setXY(i, x * Math.sign(n.getZ(i) || 1), y);
  }
  uv.needsUpdate = true;
  return g;
}

/** Ajoute une boîte (min/max) à un groupe. */
export function addBox(group, mat, x0, y0, z0, x1, y1, z1, { cast = true, receive = true } = {}) {
  const w = Math.abs(x1 - x0), h = Math.abs(y1 - y0), d = Math.abs(z1 - z0);
  if (w < 1e-4 || h < 1e-4 || d < 1e-4) return null;
  const m = new THREE.Mesh(boxGeo(w, h, d, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat);
  m.castShadow = cast; m.receiveShadow = receive;
  group.add(m);
  return m;
}

/**
 * Fusionne les maillages statiques d'un groupe par matériau (réduit les appels de dessin).
 * Les objets marqués userData.keep sont conservés tels quels.
 */
export function mergeByMaterial(group) {
  group.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(group.matrixWorld).invert();
  const buckets = new Map();
  const toRemove = [];
  const visit = (node, fn) => {
    for (const c of [...node.children]) {
      if (c.userData.keep) continue;
      fn(c);
      visit(c, fn);
    }
  };
  visit(group, (o) => {
    if (!o.isMesh || o.isInstancedMesh) return;
    if (Array.isArray(o.material)) return;
    const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone();
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    if (!g.attributes.uv) return;
    g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
    const key = o.material.uuid + (o.castShadow ? 'c' : '') + (o.receiveShadow ? 'r' : '');
    if (!buckets.has(key)) buckets.set(key, { mat: o.material, cast: o.castShadow, receive: o.receiveShadow, geos: [] });
    buckets.get(key).geos.push(g);
    toRemove.push(o);
  });
  toRemove.forEach((o) => o.parent.remove(o));
  for (const { mat, cast, receive, geos } of buckets.values()) {
    const merged = mergeGeometries(geos, false);
    if (!merged) continue;
    const m = new THREE.Mesh(merged, mat);
    m.castShadow = cast; m.receiveShadow = receive;
    group.add(m);
  }
  return group;
}

/* ------------------------------------------------------------------ */
/* Modèles glTF (Poly Haven, CC0)                                      */
/* ------------------------------------------------------------------ */
const gltfLoader = new GLTFLoader();
const modelCache = new Map();
export function loadModel(id) {
  if (!modelCache.has(id)) {
    modelCache.set(id, gltfLoader.loadAsync(`${BASE}models/${id}/${id}.gltf`).then((g) => {
      g.scene.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      // recentrage : centre en x/z, base à y = 0
      const box = new THREE.Box3().setFromObject(g.scene);
      const c = box.getCenter(new THREE.Vector3());
      const wrap = new THREE.Group();
      g.scene.position.set(-c.x, -box.min.y, -c.z);
      wrap.add(g.scene);
      wrap.userData.height = box.max.y - box.min.y;
      return wrap;
    }));
  }
  return modelCache.get(id);
}

/** Place une copie de modèle : position, rotation Y (degrés), échelle facultative. */
export async function placeModel(parent, id, x, y, z, rotDeg = 0, scale = 1, { anchor = 'bottom' } = {}) {
  const src = await loadModel(id);
  const o = src.clone(true);
  const h = src.userData.height * scale;
  o.position.set(x, anchor === 'top' ? y - h : anchor === 'center' ? y - h / 2 : y, z);
  o.rotation.y = THREE.MathUtils.degToRad(rotDeg);
  o.scale.setScalar(scale);
  o.userData.keep = true;
  parent.add(o);
  return o;
}

/* ------------------------------------------------------------------ */
/* Texte sur canevas (enseignes)                                       */
/* ------------------------------------------------------------------ */
export function textTexture(text, { w = 1024, h = 128, font = '600 84px Archivo, Arial, sans-serif', color = '#e9d9b8', bg = null } = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  if (bg) { ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h); }
  ctx.fillStyle = color; ctx.font = font; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.letterSpacing = '6px';
  ctx.fillText(text, w / 2, h / 2 + 4);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/* ------------------------------------------------------------------ */
/* Animation simple                                                     */
/* ------------------------------------------------------------------ */
export const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export function tween(duration, onUpdate, onDone) {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const start = performance.now();
  const d = reduce ? 1 : duration;
  return new Promise((resolve) => {
    function step(now) {
      const t = Math.min(1, (now - start) / d);
      onUpdate(ease(t));
      if (t < 1) requestAnimationFrame(step); else { onDone?.(); resolve(); }
    }
    requestAnimationFrame(step);
  });
}

/** Rend uniquement quand l'élément est visible à l'écran. */
export function whenVisible(el, cb) {
  const io = new IntersectionObserver((entries) => entries.forEach((e) => cb(e.isIntersecting)), { threshold: 0.01 });
  io.observe(el);
  return io;
}
