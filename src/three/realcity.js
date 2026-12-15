// Ville réelle d'Oran en 3D (Google Photorealistic 3D Tiles), recentrée sur la parcelle.
// Activée seulement si une clé est fournie dans config.js ; sinon le quartier reste en maquette.
import * as THREE from 'three';
import { TilesRenderer } from '3d-tiles-renderer';
import {
  GoogleCloudAuthPlugin, GLTFExtensionsPlugin, TileCompressionPlugin, ReorientationPlugin, TileFlatteningPlugin,
} from '3d-tiles-renderer/plugins';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

export class RealCity {
  constructor({ apiKey, lat, lon, cap, decalage = { x: 0, y: 0, z: 0 } }) {
    this.opts = { apiKey, lat, lon, cap, decalage };
    this.root = new THREE.Group();
    this.root.name = 'ville-reelle';
    this.materials = new Set();
    this.brightness = 1;
    this.ready = false;
    this.calibrated = false;
  }

  /** Charge les tuiles ; résout `true` dès que la première géométrie arrive, `false` en cas d'échec. */
  start(viewer) {
    const { apiKey, lat, lon, cap, decalage } = this.opts;
    this.viewer = viewer;
    const tiles = (this.tiles = new TilesRenderer());
    tiles.registerPlugin(new GoogleCloudAuthPlugin({ apiToken: apiKey, autoRefreshToken: true }));
    const draco = new DRACOLoader().setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
    tiles.registerPlugin(new GLTFExtensionsPlugin({ dracoLoader: draco }));
    tiles.registerPlugin(new TileCompressionPlugin());
    tiles.registerPlugin(new ReorientationPlugin({ lat: lat * THREE.MathUtils.DEG2RAD, lon: lon * THREE.MathUtils.DEG2RAD, height: 0, recenter: true }));
    this.flatten = new TileFlatteningPlugin();
    tiles.registerPlugin(this.flatten);
    tiles.errorTarget = 6;
    tiles.setCamera(viewer.camera);
    tiles.setResolutionFromRenderer(viewer.camera, viewer.renderer);

    this.pivot = new THREE.Group();
    this.pivot.rotation.y = THREE.MathUtils.degToRad(cap);
    this.pivot.add(tiles.group);
    this.root.add(this.pivot);
    this.root.position.set(decalage.x, decalage.y, decalage.z);

    return new Promise((resolve) => {
      const fail = (why) => { if (!this.ready) { console.warn('Ville 3D Google indisponible :', why); this.dispose(); resolve(false); } };
      const timer = setTimeout(() => fail('délai dépassé'), 20000);
      tiles.addEventListener('load-error', (e) => {
        const url = String(e?.url || '');
        if (!this.ready && (url.includes('root') || url.includes('tiles.googleapis') || !this.anyModel)) fail(e?.error?.message || 'erreur de chargement');
      });
      tiles.addEventListener('load-model', ({ scene }) => {
        this.anyModel = true;
        scene.traverse((o) => {
          if (o.isMesh && o.material) {
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            mats.forEach((m) => { this.materials.add(m); m.color?.setScalar(this.brightness); });
            o.receiveShadow = false;
            o.castShadow = false;
          }
        });
        if (!this.calibrated) this.calibrate();
        if (!this.ready) { this.ready = true; clearTimeout(timer); resolve(true); }
      });
      tiles.addEventListener('dispose-model', ({ scene }) => {
        scene.traverse((o) => { if (o.isMesh) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => this.materials.delete(m)); });
      });
    });
  }

  /** Pose le sol réel à y = 0 (rayon vertical sur le boulevard), puis efface le bâtiment existant sur la parcelle. */
  calibrate() {
    this.root.updateMatrixWorld(true);
    const ray = new THREE.Raycaster(new THREE.Vector3(0, 800, 12), new THREE.Vector3(0, -1, 0));
    const hit = ray.intersectObject(this.tiles.group, true)[0];
    if (!hit) return;
    this.pivot.position.y -= hit.point.y - this.root.position.y;
    this.calibrated = true;
    this.root.updateMatrixWorld(true);
    // emprise de la résidence (légèrement élargie) : les tuiles y sont aplaties au niveau du sol
    const down = new THREE.Vector3(0, -1, 0).transformDirection(this.tiles.group.matrixWorld.clone().invert());
    if (!this.shape) {
      this.shape = new THREE.Mesh(new THREE.PlaneGeometry(16.6, 23.5).rotateX(-Math.PI / 2).translate(0, 0.05, -10.6));
      this.shape.updateMatrixWorld(true);
      this.flatten.addShape(this.shape, down, { threshold: Infinity });
      setTimeout(() => { this.calibrated = false; }, 4000); // second recalage, tuiles plus détaillées
    } else {
      this.flatten.updateShape(this.shape);
    }
  }

  /** Assombrit la photogrammétrie (éclairage de jour figé) quand le soleil se couche. */
  setBrightness(b) {
    this.brightness = b;
    for (const m of this.materials) m.color?.setScalar(b);
  }

  update() {
    if (!this.tiles) return;
    this.viewer.camera.updateMatrixWorld();
    this.tiles.update();
  }

  resize() { this.tiles?.setResolutionFromRenderer(this.viewer.camera, this.viewer.renderer); }

  attributions() {
    const out = [];
    try { this.tiles?.getAttributions(out); } catch { /* indisponible */ }
    return out.filter((a) => a.type === 'string').map((a) => a.value).join(' ; ');
  }

  dispose() {
    this.tiles?.dispose();
    this.root.removeFromParent();
    this.tiles = null;
  }
}
