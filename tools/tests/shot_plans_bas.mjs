// Contrôle : plans 2D du sous-sol, du RDC et de la mezzanine (section Plans), puis la mezzanine dans la maquette.
import { chromium } from 'playwright-core';
const [,, url = 'http://localhost:5199/residence.html', out = 'shots'] = process.argv;
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
p.on('pageerror', e => console.log('ERREUR', e.message));
await p.goto(url, { waitUntil: 'networkidle' });
for (const id of ['SS', 'RDC', 'MEZ']) {
  await p.evaluate((i) => document.querySelector(`#plans [data-plan="${i}"]`).click(), id);
  await p.waitForTimeout(800);
  await (await p.$('#panel-plan')).screenshot({ path: `${out}_plan_${id}.png` });
}
await p.evaluate(() => window.scrollTo(0, 0)); await p.waitForTimeout(500);
await p.evaluate(() => document.querySelector('[data-plaque-level="mez"]').click());
await p.waitForTimeout(20000);
await p.screenshot({ path: `${out}_maq_mez.png` });
await b.close();
