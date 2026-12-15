// Capture de chaque section à hauteur d'écran (ordinateur et téléphone).
// Usage : node tools/shots-sections.mjs <url> <dossier>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, deviceScaleFactor: 1, isMobile: mobile, hasTouch: mobile });
  await page.goto(url, { waitUntil: 'networkidle' });
  for (const id of ['projet', 'visite', 'plans', 'achat', 'chantier', 'prestations', 'galerie', 'quartier', 'contact']) {
    await page.evaluate((i) => document.getElementById(i)?.scrollIntoView({ block: 'start' }), id);
    await page.waitForTimeout(900);
    await page.screenshot({ path: `${out}/${name}-${id}.png` });
  }
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${out}/${name}-fin.png` });
  await page.close();
}
await browser.close();
console.log('ok');
