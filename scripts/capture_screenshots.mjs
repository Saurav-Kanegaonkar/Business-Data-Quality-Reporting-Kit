import { chromium } from "playwright";
import fs from "node:fs/promises";
import { fileURLToPath } from "node:url";

const baseUrl = process.env.ARTIFACT_URL || "http://127.0.0.1:4173";
const outputDir = new URL("../docs/images/", import.meta.url);

await fs.mkdir(outputDir, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 980 }, deviceScaleFactor: 1 });

await page.goto(baseUrl, { waitUntil: "networkidle" });
await page.screenshot({ path: fileURLToPath(new URL("readiness.png", outputDir)), fullPage: false });

await page.locator("#validation").scrollIntoViewIfNeeded();
await page.locator("#validation").screenshot({ path: fileURLToPath(new URL("validation.png", outputDir)) });

await page.locator("#handoff").scrollIntoViewIfNeeded();
await page.locator("#handoff").screenshot({ path: fileURLToPath(new URL("handoff.png", outputDir)) });

await browser.close();
console.log("Captured portfolio artifact screenshots.");
