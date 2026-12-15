// Test : mode présentation (12 étapes, captures) puis mode hors ligne (enregistrement, rechargement sans réseau).
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots-pres'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errs = [];
page.on('pageerror', (e) => errs.push(e.message));
await page.goto(url + '?presentation', { waitUntil: 'networkidle' });
await page.waitForSelector('.presenter:not([hidden])');
for (let i = 1; i <= 12; i++) {
  await page.waitForTimeout(i === 3 || i === 9 ? 6000 : 2500);
  await page.screenshot({ path: `${out}/etape-${String(i).padStart(2, '0')}.png` });
  console.log(i, await page.textContent('.pr-title'));
  if (i < 12) await page.keyboard.press('ArrowRight');
}
await page.keyboard.press('Escape');
// hors ligne
await page.evaluate(() => navigator.serviceWorker.ready);
await page.click('[data-offline]');
await page.waitForFunction(() => /hors ligne|sauf/.test(document.querySelector('[data-offline-status]').textContent), null, { timeout: 300000 });
console.log('hors ligne :', await page.textContent('[data-offline-status]'));
await ctx.setOffline(true);
await page.reload({ waitUntil: 'load' });
await page.waitForTimeout(1500);
await page.click('[data-pano-start]');
await page.waitForTimeout(4000);
await page.screenshot({ path: `${out}/hors-ligne-360.png` });
console.log('rechargé sans réseau :', await page.title(), '| erreurs :', errs.length ? errs.slice(0, 5) : 'aucune');
await browser.close();
