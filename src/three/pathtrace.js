// Mode « rendu photoréaliste » : lancer de rayons progressif (WebGPU) sur la scène courante.
// Chargé à la demande ; si WebGPU n'est pas disponible, l'appelant reçoit une erreur explicite.
import * as THREE from 'three';
import { WebGPURenderer } from 'three/webgpu';
import { WebGPUPathTracer, OIDNDenoiser } from 'three-gpu-pathtracer/webgpu';
import { initUNetFromURL } from 'oidn-webgpu';

const WEIGHTS = import.meta.env.BASE_URL + 'assets/oidn/rt_hdr_alb_nrm_small.tza';
// éclaircissement global du rendu photoréaliste (1 = exposition physique d'origine)
const LUMIERE = 1.2;

export class PhotoMode {
  constructor(container, scene, camera, { exposure = () => 1 } = {}) {
    this.container = container;
    this.scene = scene;
    this.camera = camera;
    this.exposure = () => exposure() * LUMIERE;
    this.active = false;
  }

  static supported() { return typeof navigator !== 'undefined' && !!navigator.gpu; }

  async toggle() {
    if (this.active) { this.stop(); return false; }
    await this.start();
    return true;
  }

  async start() {
    if (!PhotoMode.supported()) throw new Error('webgpu-unavailable');
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) throw new Error('webgpu-unavailable');

    this.canvas = document.createElement('canvas');
    this.canvas.className = 'photo-canvas';
    this.container.append(this.canvas);
    this.status = document.createElement('div');
    this.status.className = 'photo-status';
    this.status.setAttribute('role', 'status');
    this.status.textContent = 'Préparation du rendu…';
    this.container.append(this.status);

    const r = (this.renderer = new WebGPURenderer({ canvas: this.canvas, antialias: false, trackTimestamp: true }));
    await r.init();
    r.setPixelRatio(Math.min(window.devicePixelRatio, 1.25));
    // Neutral : couleurs fidèles et contrastées (AgX délavait l'image)
    r.toneMapping = THREE.NeutralToneMapping;
    r.toneMappingExposure = this.exposure();
    r.outputColorSpace = THREE.SRGBColorSpace;
    this.resize(this.container.clientWidth, this.container.clientHeight);

    const pt = (this.pt = new WebGPUPathTracer(r));
    pt.maxBounces = 6;
    pt.maxSamples = 128;
    try { pt.setDenoiser(new OIDNDenoiser({ initUNetFromURL, auxWeightsUrl: WEIGHTS })); } catch (e) { console.warn('débruitage indisponible', e); }
    pt.filterGlossyFactor = 0.4;
    pt.renderDelay = 60;
    pt.fadeDuration = 400;
    await pt.setScene(this.scene, this.camera);

    this.active = true;
    this.container.classList.add('is-photo');
    const loop = () => {
      if (!this.active) return;
      this.pt.renderSample();
      this.raf = requestAnimationFrame(loop);
    };
    loop();
    this.poll = setInterval(async () => {
      if (!this.active) return;
      try {
        const s = await this.pt.getSampleCountsAsync();
        const pct = Math.min(100, Math.round((s.avg / pt.maxSamples) * 100));
        this.status.textContent = this.pt.complete ? 'Rendu terminé' : pct >= 100 ? 'Finalisation de l’image…' : `Rendu en cours : ${pct} %`;
      } catch { /* mesure indisponible */ }
    }, 600);
  }

  cameraMoved() {
    if (this.active) this.pt.updateCamera();
  }

  async sceneChanged() {
    if (!this.active) return;
    this.renderer.toneMappingExposure = this.exposure();
    await this.pt.setScene(this.scene, this.camera);
  }

  resize(w, h) {
    if (this.renderer && w && h) this.renderer.setSize(w, h, false);
  }

  stop() {
    this.active = false;
    cancelAnimationFrame(this.raf);
    clearInterval(this.poll);
    this.pt?.dispose();
    this.renderer?.dispose();
    this.canvas?.remove();
    this.status?.remove();
    this.pt = this.renderer = null;
    this.container.classList.remove('is-photo');
  }
}
