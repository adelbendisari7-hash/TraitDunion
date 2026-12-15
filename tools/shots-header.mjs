// En-tête sur téléphone, en français et en arabe.
import { chromium } from 'playwright-core';
const [, , out = '.'] = process.argv;
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
for (const [lang, w] of [['fr', 390], ['ar', 390], ['fr', 360], ['ar', 360]]) {
  const page = await browser.newPage({ viewport: { width: w, height: 120 }, isMobile: true, deviceScaleFactor: 2 });
  await page.goto(`http://localhost:5199/?lang=${lang}`, { waitUntil: 'networkidle' });
  await page.screenshot({ path: `${out}/entete-${lang}-${w}.png`, clip: { x: 0, y: 0, width: w, height: 64 } });
  await page.close();
}
await browser.close();
