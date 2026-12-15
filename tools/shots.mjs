// Captures d'écran du site (Chrome du poste, profil séparé) : accueil + page entière, ordinateur et téléphone.
// Usage : node tools/shots.mjs <url> <dossier>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, deviceScaleFactor: mobile ? 2 : 1, isMobile: mobile, hasTouch: mobile });
  const errs = [];
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${out}/${name}-accueil.png` });
  await page.screenshot({ path: `${out}/${name}-page.png`, fullPage: true });
  fs.writeFileSync(`${out}/${name}-erreurs.txt`, errs.join('\n'));
  await page.close();
}
await browser.close();
console.log('ok');
