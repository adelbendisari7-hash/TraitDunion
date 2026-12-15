// Captures du film au défilement à plusieurs positions. Usage : node tools/shots-film.mjs <url> <dossier>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/film.html', out = 'shots-film'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, deviceScaleFactor: 1, isMobile: mobile, hasTouch: mobile });
  const errs = [];
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  for (const u of [0, 1.5, 2.8, 3.6, 4.8, 6.2, 8.4, 9.6]) {
    await page.evaluate((u) => window.scrollTo(0, u * innerHeight), u);
    await page.waitForTimeout(1600);
    await page.screenshot({ path: `${out}/${name}-${String(u).replace('.', '_')}.png` });
  }
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/${name}-fin.png` });
  fs.writeFileSync(`${out}/${name}-erreurs.txt`, errs.join('\n'));
  await page.close();
}
await browser.close();
console.log('ok');
