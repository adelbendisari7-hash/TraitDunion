// Course réelle du soleil à Oran (35,71° N ; 0,61° O ; UTC+1) et réglages de lumière associés.
import * as THREE from 'three';

const LAT = 35.711, LON = -0.611, UTC = 1;
const DAY_OF_YEAR = 135; // 15 mai : lumière de printemps, soleil haut sans être écrasant

/** Position du soleil pour une heure locale (décimale). Renvoie azimut (depuis le nord, sens horaire) et élévation, en degrés. */
export function sunPosition(hour, doy = DAY_OF_YEAR) {
  const rad = Math.PI / 180;
  const g = (2 * Math.PI / 365) * (doy - 1 + (hour - 12) / 24);
  const eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const solarMin = hour * 60 + eot + 4 * LON - 60 * UTC;
  const ha = (solarMin / 4 - 180) * rad;
  const phi = LAT * rad;
  const cosZ = Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(ha);
  const zen = Math.acos(THREE.MathUtils.clamp(cosZ, -1, 1));
  let az = Math.acos(THREE.MathUtils.clamp((Math.sin(phi) * Math.cos(zen) - Math.sin(decl)) / (Math.cos(phi) * Math.sin(zen)), -1, 1)) / rad;
  az = ha > 0 ? (az + 180) % 360 : (540 - az) % 360;
  return { azimuth: az, elevation: 90 - zen / rad };
}

/**
 * Direction du soleil dans le repère de la maquette.
 * Repère : x+ = sud (le long du boulevard), z+ = ouest (vers le boulevard), y+ = haut ;
 * `bearing` = orientation du boulevard (degrés depuis le nord, ici ≈ -8,6°).
 */
export function sunDirection(azimuthDeg, elevationDeg, bearing = -8.6) {
  const rad = Math.PI / 180;
  const el = elevationDeg * rad, az = azimuthDeg * rad;
  const e = Math.sin(az) * Math.cos(el), n = Math.cos(az) * Math.cos(el), up = Math.sin(el);
  const b = bearing * rad;
  const ux = Math.sin(b), uy = Math.cos(b);   // axe du boulevard (vers le nord)
  const nx = uy, ny = -ux;                     // normale vers l'est
  return new THREE.Vector3(-(e * ux + n * uy), up, -(e * nx + n * ny)).normalize();
}

export const smooth = (a, b, x) => { const t = THREE.MathUtils.clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export function formatHour(h) {
  const hh = Math.floor(h), mm = Math.round((h - hh) * 60);
  return `${hh} h ${String(mm === 60 ? 0 : mm).padStart(2, '0')}`;
}
