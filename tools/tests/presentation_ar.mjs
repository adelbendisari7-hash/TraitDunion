// Mode présentation en arabe : titres des étapes traduits, navigation au clavier.
import { chromium } from 'playwright-core';
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
page.on('pageerror', (e) => console.log('ERREUR', e.message));
await page.goto('http://localhost:5199/?lang=ar&presentation', { waitUntil: 'networkidle' });
await page.waitForSelector('.presenter:not([hidden])');
for (let i = 0; i < 4; i++) {
  await page.waitForTimeout(1200);
  console.log(await page.textContent('.pr-count'), await page.textContent('.pr-title'));
  await page.keyboard.press('ArrowLeft'); // en arabe, la flèche gauche avance
}
await page.screenshot({ path: process.argv[2] || 'pres-ar.png' });
await browser.close();
