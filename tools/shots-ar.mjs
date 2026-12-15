// Captures de contrôle de la version arabe (ordinateur et téléphone) et de la fiche logement.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/?lang=ar', out = 'shots-ar'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, deviceScaleFactor: 1, isMobile: mobile, hasTouch: mobile });
  page.on('pageerror', (e) => console.log('ERREUR', name, e.message));
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/${name}-accueil.png` });
  for (const id of ['projet', 'visite', 'plans', 'achat', 'contact']) {
    await page.evaluate((i) => document.getElementById(i)?.scrollIntoView({ block: 'start' }), id);
    await page.waitForTimeout(700);
    await page.screenshot({ path: `${out}/${name}-${id}.png` });
  }
  await page.evaluate(() => { location.hash = 'logement-3-2'; });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/${name}-fiche.png` });
  await page.close();
}
await browser.close();
console.log('ok');
