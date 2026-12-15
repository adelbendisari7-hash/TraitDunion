// Contrôle des emplacements du logo Bendi Consult.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [, , url = 'http://localhost:5199/', out = 'shots-bendi'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
for (const [name, vp, mobile] of [['ordi', { width: 1440, height: 900 }, false], ['tel', { width: 390, height: 844 }, true]]) {
  const page = await browser.newPage({ viewport: vp, deviceScaleFactor: mobile ? 2 : 1, isMobile: mobile, hasTouch: mobile });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/${name}-accueil.png` });
  const el = async (sel, file, pad = 24) => {
    const h = await page.$(sel); if (!h) return console.log('absent', sel);
    await h.scrollIntoViewIfNeeded(); await page.waitForTimeout(500);
    const b = await h.boundingBox();
    await page.screenshot({ path: `${out}/${name}-${file}.png`, clip: { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad), width: Math.min(vp.width, b.width + 2 * pad), height: b.height + 2 * pad } });
  };
  await el('.credits', 'intervenants');
  await el('[data-pano-viewer]', 'pano', 0);
  await el('.plan-fig', 'plan');
  await el('.site-footer', 'pied', 0);
  if (mobile) {
    await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(300);
    await page.click('[data-nav-toggle]'); await page.waitForTimeout(400);
    await page.screenshot({ path: `${out}/${name}-menu.png` });
  }
  await page.close();
}
await browser.close();
console.log('ok');
