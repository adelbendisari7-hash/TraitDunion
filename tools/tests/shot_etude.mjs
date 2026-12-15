import { chromium } from 'playwright-core';
const [,, url, out] = process.argv;
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 1500, height: 950 } });
p.on('pageerror', e => console.log('ERREUR', e.message));
p.on('console', m => { if (m.type() === 'error') console.log('console', m.text()); });
await p.goto(url, { waitUntil: 'networkidle' });
await p.waitForTimeout(2500);
for (const k of (process.argv[4] || 'rdc,ss,c').split(',')) {
  await p.click(`[data-plan="${k}"]`); await p.waitForTimeout(2500);
  await (await p.$('#view')).screenshot({ path: `${out}_${k}.png` });
}
await b.close();
