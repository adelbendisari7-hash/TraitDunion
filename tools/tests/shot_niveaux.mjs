// Contrôle : la plaque d'immeuble ouvre la maquette sur le RDC puis sur le sous-sol.
import { chromium } from 'playwright-core';
const [,, url = 'http://localhost:5199/residence.html', out = 'shots'] = process.argv;
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on('pageerror', e => console.log('ERREUR', e.message));
await p.goto(url, { waitUntil: 'networkidle' });
for (const lv of ['rdc', 'ss']) {
  await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(800);
  await p.evaluate((l) => document.querySelector(`[data-plaque-level="${l}"]`).click(), lv);
  await p.waitForTimeout(20000);
  await p.screenshot({ path: `${out}_${lv}.png`, timeout: 180000 });
}
await b.close();
