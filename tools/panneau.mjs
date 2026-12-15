// Panneau de chantier 300 × 200 cm (PDF vectoriel à l'échelle 1/10, à agrandir 10 × chez l'imprimeur).
// Usage : node tools/panneau.mjs [url-du-site-servi] [sortie.pdf] [--qr https://adresse-publique]
import { chromium } from 'playwright-core';
const args = process.argv.slice(2);
const i = args.indexOf('--qr'); const qr = i >= 0 ? args.splice(i, 2)[1] : null;
const [base = 'http://localhost:5199/', out = 'public/brochures/panneau-chantier.pdf'] = args;
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
const page = await browser.newPage({ viewport: { width: 1134, height: 756 } });
const u = new URL('panneau.html', base); if (qr) u.searchParams.set('url', qr);
await page.goto(u.href, { waitUntil: 'networkidle' });
await page.waitForSelector('body[data-ready="1"]');
await page.pdf({ path: out, width: '300mm', height: '200mm', printBackground: true, preferCSSPageSize: true });
await page.screenshot({ path: out.replace(/\.pdf$/, '.png') });
console.log(out);
await browser.close();
