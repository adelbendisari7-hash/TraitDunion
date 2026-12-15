// Contrôle : visite 360° du F3 traversant (pièce de départ, puis cuisine) et fiche du lot 3-1.
import { chromium } from 'playwright-core';
const [,, url = 'http://localhost:5199/residence.html', out = 'shots'] = process.argv;
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on('pageerror', e => console.log('ERREUR', e.message));
p.on('requestfailed', r => console.log('ÉCHEC', r.url()));
await p.goto(url, { waitUntil: 'networkidle' });
await p.evaluate(() => document.querySelector('[data-pano-start]').click());
await p.waitForTimeout(6000);
const shot = async (f) => { const el = await p.$('[data-pano-viewer]'); await el.screenshot({ path: f }); };
await shot(`${out}_pano1.png`);
const names = await p.evaluate(() => [...document.querySelectorAll('[data-pano-rooms] button')].map(x => x.textContent.trim()));
console.log('pièces :', names.join(' | '));
await p.evaluate(() => { location.hash = 'logement-3-1'; });
await p.waitForTimeout(3000);
await p.screenshot({ path: `${out}_fiche.png` });
await b.close();
