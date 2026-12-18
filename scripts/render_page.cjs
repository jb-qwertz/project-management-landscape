// Print the rendered HTML of a JavaScript-built page. Used by scripts/updates.py for sources with render: true.
// Usage: NODE_PATH=/opt/node-tools/node_modules node scripts/render_page.cjs <url>
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  const page = await browser.newPage({ userAgent: "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36" });
  await page.goto(process.argv[2], { waitUntil: "networkidle", timeout: 45000 });
  process.stdout.write(await page.content());
  await browser.close();
})().catch((e) => {
  console.error(e.message);
  process.exit(1);
});
