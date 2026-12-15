import { chromium } from 'playwright-core';
import fs from 'node:fs';
// usage : node tour.mjs <url render-tour.html> <sortie> <apt> '<[{"name":"coupe-jour",...options}]>' [rooms|norooms]
const [,, url, out, apt, cutsJson = '[{"name":"coupe"}]', mode = 'rooms'] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--use-angle=d3d11'] });
const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1.5 });
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('404')) logs.push('console: ' + m.text().slice(0, 200)); });
await page.goto(`${url}?apt=${apt}`, { waitUntil: 'load' });
await page.waitForSelector('body[data-ready="1"]', { timeout: 180000 });
const a = apt.toLowerCase();
const save = (name, dataUrl) => fs.writeFileSync(`${out}/${a}-${name}.png`, Buffer.from(dataUrl.split(',')[1], 'base64'));
let pins;
for (const c of JSON.parse(cutsJson)) {
  const r = await page.evaluate((o) => window.tour.cutaway(o), c);
  save(c.name, r.png); pins = r.pins;
}
const rooms = await page.evaluate(() => window.tour.rooms);
if (mode === 'rooms') for (const r of rooms) save(r.id, await page.evaluate((id) => window.tour.room(id), r.id));
fs.writeFileSync(`${out}/${a}.json`, JSON.stringify({ pins, rooms }, null, 1));
console.log(logs.join('\n') || 'no errors');
await browser.close();
