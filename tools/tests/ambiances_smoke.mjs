// Test : visite 360° du séjour, puis ambiances contemporaine et méditerranéenne (captures).
import { chromium } from 'playwright-core';
const out = process.argv[2] || '.';
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1100, height: 700 } });
page.setDefaultTimeout(120000);
page.on('pageerror', (e) => console.log('ERREUR', e.message));
const failed = [];
page.on('response', (r) => { if (r.status() >= 400) failed.push(r.url()); });
await page.goto('http://localhost:5199/', { waitUntil: 'networkidle' });
await page.evaluate(() => document.querySelector('[data-pano-viewer]').scrollIntoView());
await page.evaluate(() => document.querySelector('[data-pano-start]').click());
await page.waitForFunction(() => document.querySelector('[data-pano-viewer]').classList.contains('is-ready'));
await page.evaluate(() => document.querySelector('[data-pano-room="l1-repas"]').click());
for (const a of ['japandi', 'contemporain', 'mediterraneen']) {
  await page.evaluate((x) => document.querySelector(`[data-pano-amb="${x}"]`).click(), a);
  await page.waitForTimeout(6000);
  const el = await page.$('[data-pano-viewer]');
  await el.screenshot({ path: `${out}/amb-${a}.png` });
  console.log(a, 'note visible :', await page.evaluate(() => !document.querySelector('[data-amb-note]').hidden));
}
await page.evaluate(() => document.querySelector('[data-pano-room="l1-ch-1"]').click());
await page.waitForTimeout(2000);
console.log('chambre (sans variante) note visible :', await page.evaluate(() => !document.querySelector('[data-amb-note]').hidden));
console.log('fichiers introuvables :', failed.length ? failed : 'aucun');
await browser.close();
