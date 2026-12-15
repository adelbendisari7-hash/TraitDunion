// Vérifie les parties interactives : visite 360°, plaque d'immeuble -> maquette 3D, marche dans le logement.
// Usage : node tools/shots-interactif.mjs <url> <dossier>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errs = [];
page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.type() + ': ' + m.text()); });
await page.goto(url, { waitUntil: 'networkidle' });
// 1. visite 360°
await page.locator('#visite').scrollIntoViewIfNeeded();
await page.click('[data-pano-start]');
await page.waitForTimeout(9000);
await page.locator('[data-pano-viewer]').screenshot({ path: `${out}/pano-1.png` });
// glisser pour tourner
const box = await page.locator('[data-pano-viewer]').boundingBox();
await page.mouse.move(box.x + box.width * .6, box.y + box.height / 2); await page.mouse.down();
await page.mouse.move(box.x + box.width * .3, box.y + box.height / 2, { steps: 8 }); await page.mouse.up();
await page.waitForTimeout(800);
await page.locator('[data-pano-viewer]').screenshot({ path: `${out}/pano-2.png` });
// changer de pièce par un bouton
await page.click('[data-pano-room="l1-cuisine"]');
await page.waitForTimeout(5000);
await page.locator('[data-pano-viewer]').screenshot({ path: `${out}/pano-cuisine.png` });
// 2. marche dans le logement (mobilier Blender)
await page.locator('[data-int-viewer]').scrollIntoViewIfNeeded();
await page.click('[data-int-start]');
await page.waitForTimeout(25000);
const shotEl = async (sel, file) => { const b = await page.locator(sel).boundingBox(); await page.screenshot({ path: file, clip: b, timeout: 180000 }); };
await shotEl('[data-int-viewer]', `${out}/marche-ensemble.png`);
await page.click('[data-int-mode="visite"]', { timeout: 120000 });
await page.waitForTimeout(4000);
await shotEl('[data-int-viewer]', `${out}/marche-oeil.png`);
// 3. plaque d'immeuble -> maquette 3D (étage 3)
await page.evaluate(() => window.scrollTo(0, 0));
await page.waitForTimeout(500);
await page.click('[data-plaque-level="e3"]', { timeout: 120000 });
await page.waitForTimeout(25000);
await page.screenshot({ path: `${out}/maquette-e3.png`, timeout: 180000 });
fs.writeFileSync(`${out}/erreurs.txt`, errs.join('\n'));
await browser.close();
console.log('ok', errs.length, 'messages');
