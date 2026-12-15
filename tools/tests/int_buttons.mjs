// Test : boutons de la maquette 3D à parcourir (logement, mode, visite guidée) réagissent.
import { chromium } from 'playwright-core';
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 800, height: 500 } });
page.setDefaultTimeout(180000);
const tap = (sel) => page.evaluate((s) => document.querySelector(s).click(), sel);
page.on('pageerror', (e) => console.log('ERREUR', e.message));
await page.goto('http://localhost:5199/', { waitUntil: 'networkidle' });
await page.click('[data-int-start]');
await page.waitForFunction(() => document.querySelector('[data-int-viewer]').classList.contains('is-ready'), null, { timeout: 120000 });
const st = () => page.evaluate(() => ({
  titre: document.querySelector('[data-visite-title]').textContent,
  apt: document.querySelector('[data-int-controls] [data-int-apt][aria-pressed="true"]')?.textContent,
  mode: document.querySelector('[data-int-controls] [data-int-mode][aria-pressed="true"]')?.textContent,
  tour: document.querySelector('[data-int-tour]').getAttribute('aria-pressed'),
}));
console.log('départ', await st());
await tap('[data-int-apt="L2"]'); await page.waitForTimeout(4000); console.log('F3', await st());
await tap('[data-int-mode="visite"]'); await page.waitForTimeout(1500); console.log('marcher', await st());
await page.evaluate(() => { window.__ev = []; const c = document.querySelector('[data-int-viewer]'); ['tour', 'roomchange'].forEach((n) => c.addEventListener(n, (e) => window.__ev.push(`${n}:${e.detail}@${Math.round(performance.now())}`))); });
await tap('[data-int-tour]'); await page.waitForTimeout(15000); console.log('visite guidée', await st(), await page.evaluate(() => window.__ev));
await browser.close();
