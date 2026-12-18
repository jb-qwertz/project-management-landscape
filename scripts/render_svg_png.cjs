// Render an SVG file to a PNG with headless Chromium (adapted from the monitoring-landscaping repo).
// Usage: node scripts/render_svg_png.cjs <in.svg> <out.png> [scale, default 3]
const fs = require("fs");
const { chromium } = require("playwright");

(async () => {
  const [src, out, scale] = process.argv.slice(2);
  const svg = fs.readFileSync(src, "utf8");
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  const page = await browser.newPage({ deviceScaleFactor: Number(scale || 3) });
  await page.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await page.locator("svg").first().screenshot({ path: out });
  await browser.close();
  console.log(`Wrote ${out}`);
})().catch((e) => {
  console.error(e.message);
  process.exit(1);
});
