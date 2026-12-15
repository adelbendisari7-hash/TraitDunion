import { chromium } from 'playwright-core';
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
await page.goto('http://localhost:5199/?lang=ar', { waitUntil: 'networkidle' });
const r = await page.evaluate(() => {
  const out = [];
  for (const el of document.querySelectorAll('body *')) {
    const b = el.getBoundingClientRect();
    if (b.width > 0 && (b.left < -5 || b.right > innerWidth + 5)) out.push(`${el.tagName}.${[...el.classList].join('.')} L${Math.round(b.left)} R${Math.round(b.right)} W${Math.round(b.width)}`);
  }
  return { sw: document.documentElement.scrollWidth, sx: scrollX, out: out.slice(0, 25) };
});
console.log(JSON.stringify(r, null, 1));
await browser.close();
