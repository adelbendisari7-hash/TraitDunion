// Calques texte (Archivo) des vidéos de visite : un PNG transparent par pièce + carton de fin.
// Usage : node tools/visite-video/overlays.mjs <plan.json> <dossier de sortie>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const [,, planFile, OUT] = process.argv;
const PLAN = JSON.parse(fs.readFileSync(planFile, 'utf8'));
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1')), '../..');
const font = (f) => `data:font/woff2;base64,${fs.readFileSync(path.join(ROOT, 'public/fonts', f)).toString('base64')}`;
const img = (f) => `data:image/webp;base64,${fs.readFileSync(path.join(ROOT, 'public/img/bendi', f)).toString('base64')}`;
const HEAD = `<meta charset="utf-8"><style>
@font-face{font-family:Archivo;font-weight:300 700;font-stretch:62% 125%;src:url(${font('Archivo-latin.woff2')}) format('woff2')}
@font-face{font-family:Archivo;font-weight:300 700;font-stretch:62% 125%;src:url(${font('Archivo-latin-ext.woff2')}) format('woff2');unicode-range:U+0100-02FF}
*{margin:0;box-sizing:border-box}html,body{width:1920px;height:1080px;background:transparent;font-family:Archivo,sans-serif}
.top{position:absolute;left:0;top:0;width:100%;height:220px;background:linear-gradient(rgba(20,22,25,.38),rgba(20,22,25,0))}
.bot{position:absolute;left:0;bottom:0;width:100%;height:330px;background:linear-gradient(rgba(20,22,25,0),rgba(20,22,25,.46))}
.kick{position:absolute;left:72px;top:58px;color:#d6c4a5;font-size:19px;letter-spacing:.16em;text-transform:uppercase;font-weight:600}
.apt{position:absolute;left:72px;top:88px;color:#fff;font-size:38px;font-weight:600;font-stretch:115%}
.room{position:absolute;left:72px;bottom:96px;color:#fff}
.room .n{font-size:22px;color:#d6c4a5;letter-spacing:.12em;font-variant-numeric:tabular-nums;font-weight:600}
.room h1{font-size:84px;line-height:1;font-weight:700;font-stretch:120%;margin-top:10px;text-shadow:0 2px 18px rgba(0,0,0,.25)}
.room p{font-size:28px;margin-top:12px;color:#f1f1ee}
.room i{display:block;width:84px;height:4px;background:#a97b4f;margin-top:22px}
.logo{position:absolute;right:62px;bottom:54px;height:62px;padding:9px 16px;background:rgba(251,250,247,.9);border-radius:4px}
</style>`;

const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
fs.mkdirSync(OUT, { recursive: true });
const shot = async (html, file, transparent = true) => {
  await page.setContent(`<!doctype html><html><head>${HEAD}</head><body>${html}</body></html>`, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(OUT, file), omitBackground: transparent });
};

const n = PLAN.rooms.length;
for (const [i, r] of PLAN.rooms.entries()) {
  await shot(`<div class="top"></div><div class="bot"></div>
<div class="kick">Résidence Trait d'Union · visite photoréaliste</div>
<div class="apt">${PLAN.titre}</div>
<div class="room"><div class="n">${String(i + 1).padStart(2, '0')} / ${String(n).padStart(2, '0')}</div><h1>${r.nom}</h1>${r.surface ? `<p>${r.surface} m²</p>` : ''}<i></i></div>
<img class="logo" src="${img('lockup-or.webp')}">`, `room-${i}.png`);
}
await shot(`<div style="position:absolute;inset:0;background:#f1f1ee;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#2c3035">
<img src="${img('lockup-or.webp')}" style="height:150px">
<div style="width:90px;height:4px;background:#a97b4f;margin:48px 0 30px"></div>
<div style="font-size:22px;letter-spacing:.18em;text-transform:uppercase;color:#a97b4f;font-weight:600">Résidence Trait d'Union</div>
</div>`, 'outro.png', false);
await browser.close();
console.log('calques :', n + 1);
