// Usage : node tools/export-bake.mjs <url de tools/export-bake.html> <dossier de sortie>
import { chromium } from 'playwright-core';
import { writeFileSync, mkdirSync } from 'node:fs';
const [,, url, out] = process.argv;
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11'] });
const page = await browser.newPage({ viewport: { width: 800, height: 500 } });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.goto(url);
await page.waitForFunction(() => window.__ready === true, null, { timeout: 180000 });
const o = await page.evaluate(() => window.__out);
writeFileSync(`${out}/shell.glb`, Buffer.from(o.shell, 'base64'));
writeFileSync(`${out}/occluders.glb`, Buffer.from(o.occ, 'base64'));
writeFileSync(`${out}/sun.json`, JSON.stringify({ dir: o.sun, intensity: o.sunI, lamps: o.lamps }));
console.log('ok', (o.shell.length * 0.75 / 1e6).toFixed(1), 'Mo coque,', (o.occ.length * 0.75 / 1e6).toFixed(1), 'Mo occultants', JSON.stringify(o.sun));
await browser.close();
