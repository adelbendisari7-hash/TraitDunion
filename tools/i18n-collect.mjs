// Parcourt le site en arabe (onglets, fiches, plans, 360°) et liste les textes encore sans traduction.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'tools/i18n-manquants.json'] = process.argv;
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
page.on('pageerror', (e) => console.log('ERREUR', e.message));
await page.goto(url + '?lang=ar', { waitUntil: 'networkidle' });
const act = async (fn) => { try { await fn(); await page.waitForTimeout(500); } catch (e) { console.log('étape ignorée :', e.message.split('\n')[0]); } };
for (const id of ['L1', 'L2', 'F4', 'RDC']) await act(() => page.click(`[data-plan="${id}"]`));
for (const id of ['A7', '3-1', '3-2', 'C1']) {
  await act(() => page.evaluate((i) => { location.hash = `logement-${i}`; }, id));
  await act(() => page.keyboard.press('Escape'));
}
await act(() => page.evaluate(() => { localStorage.setItem('tdu-favoris', JSON.stringify(['3-1', '3-2'])); window.dispatchEvent(new CustomEvent('tdu-fav')); }));
await act(() => page.click('[data-sel-open]'));
await act(() => page.keyboard.press('Escape'));
await act(() => page.click('[data-pano-start]'));
await page.waitForTimeout(2500);
for (const apt of ['L2', 'F4']) await act(() => page.click(`[data-pano-apt="${apt}"]`));
await act(() => page.click('[data-vue-start]'));
await act(() => page.click('[data-explore]'));
await page.waitForTimeout(4000);
for (const tab of ['lots', 'comparer', 'quartier', 'atouts']) await act(() => page.click(`[data-tab="${tab}"]`));
const miss = await page.evaluate(() => window.__i18nMissing());
fs.writeFileSync(out, JSON.stringify(miss, null, 1));
console.log(miss.length, 'textes sans traduction');
await browser.close();
