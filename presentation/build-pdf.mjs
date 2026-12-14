// Regenerates presentation/final_presentation.pdf from deck.html.
// Usage: node presentation/build-pdf.mjs
// Requires the Playwright browsers installed for the frontend package.
import { chromium } from "../frontend/node_modules/playwright/index.mjs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.goto("file://" + path.join(here, "deck.html").replace(/\\/g, "/"));
await page.addStyleTag({
  content: `
    @page { size: 1280px 720px; margin: 0; }
    html, body { background: #ffffff !important; }
    .slide { margin: 0 !important; box-shadow: none !important; }
  `,
});
await page.pdf({
  path: path.join(here, "final_presentation.pdf"),
  width: "1280px",
  height: "720px",
  printBackground: true,
  margin: { top: 0, right: 0, bottom: 0, left: 0 },
});
await browser.close();
console.log("written presentation/final_presentation.pdf");
