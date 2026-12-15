// Captures : fiche logement (lien direct), « Ma sélection » avec comparaison, ordinateur et téléphone.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots-fiche'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, isMobile: mobile, hasTouch: mobile });
  page.on('pageerror', (e) => console.log('ERREUR', e.message));
  await page.goto(url + '#logement-3-1', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/${name}-fiche.png` });
  await page.evaluate(() => document.querySelector('.fiche-scroll').scrollTo(0, 700));
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${out}/${name}-fiche-bas.png` });
  await page.click('.fiche [data-act="fav"]');
  await page.waitForTimeout(300);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);
  await page.evaluate(() => { location.hash = 'logement-4-2'; });
  await page.waitForTimeout(800);
  await page.click('.fiche [data-act="fav"]');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  await page.click('[data-sel-open]');
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${out}/${name}-selection.png` });
  console.log(name, 'hash après fermeture :', JSON.stringify(await page.evaluate(() => location.hash)));
  await page.close();
}
await browser.close();
