// Brochures PDF de chaque lot (A4, 3 ou 4 pages) depuis brochure.html.
// Usage : node tools/brochures.mjs [url-du-site-servi] [dossier-sortie] [--qr https://adresse-publique] [--lots 3-2,A7] [--lang ar]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args.splice(i, 2)[1] : null; };
const qr = opt('--qr'), only = opt('--lots'), lang = opt('--lang');
const [base = 'http://localhost:5199/', out = 'public/brochures'] = args;
const ids = only ? only.split(',') : ['A7', 'A6', ...[5, 4, 3, 2, 1].flatMap((n) => [`${n}-1`, `${n}-2`]), 'C1', 'C2', 'C3'];
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
const page = await browser.newPage();
for (const id of ids) {
  const u = new URL('brochure.html', base);
  u.searchParams.set('lot', id);
  if (qr) u.searchParams.set('url', qr);
  if (lang) u.searchParams.set('lang', lang);
  await page.goto(u.href, { waitUntil: 'networkidle' });
  await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
  const file = `${out}/trait-d-union-${id}${lang ? `-${lang}` : ''}.pdf`;
  await page.pdf({ path: file, format: 'A4', printBackground: true, preferCSSPageSize: true });
  console.log(file, Math.round(fs.statSync(file).size / 1024), 'Ko');
}
await browser.close();
