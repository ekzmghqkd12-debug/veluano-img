// HTML을 PNG로 찍는다 (Playwright + 설치된 Chromium).
// node render.cjs page  <html> <out.png> <폭>          → 페이지 전체 한 장
// node render.cjs cards <html> <out_prefix> <선택자>   → 요소마다 한 장 (out_prefix_1.png ...)
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');

(async () => {
const [mode, html, out, arg] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: mode === 'page' ? Number(arg || 860) : 1080, height: 1000 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(html).href, { waitUntil: 'load' });
await page.evaluate(() => document.fonts.ready);
if (mode === 'page') {
  await page.screenshot({ path: out, fullPage: true });
  console.log(out);
} else {
  const els = await page.$$(arg || '.card');
  for (let i = 0; i < els.length; i++) {
    const f = `${out}_${i + 1}.png`;
    await els[i].screenshot({ path: f });
    console.log(f);
  }
}
await browser.close();
})();
