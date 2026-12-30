import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import fs from "node:fs";
const root = "../reports/screenshots/";
fs.mkdirSync(root, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 990 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400 && !r.url().endsWith("favicon.ico"))
      errors.push(r.url());
  });
  page.setDefaultTimeout(7000);
  const wait = async () => {
    await page.waitForLoadState("networkidle");
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(350);
  };
  await page.goto("http://127.0.0.1:8021");
  const shot = async (name) => {
    await wait();
    await page.screenshot({ path: root + name + ".png", fullPage: true });
    const width = await page.evaluate(
      () => document.body.scrollWidth - window.innerWidth,
    );
    assert(width <= 1, "overflow " + name + " " + width);
    console.log(
      name,
      await page.locator("h1").innerText(),
      await page.locator("canvas").count(),
    );
  };
  const go = async (i) => {
    await page.locator("nav button").nth(i).click();
    await wait();
  };
  const change = async (s, value) => {
    await page.getByLabel(s, { exact: true }).selectOption({ label: value });
    await wait();
  };
  await page.waitForSelector(".gallery canvas");
  await shot("overview");
  await go(1);
  await shot("compound");
  await page.getByLabel("Zoom in").click();
  assert(
    (await page.locator("canvas").first().getAttribute("style")).includes(
      "scale(1.5)",
    ),
  );
  await page.locator(".tools button").first().click();
  await page.getByLabel("Reset view").click();
  await page.locator(".presets button").nth(1).click();
  assert.equal(await page.locator(".tools .muted").count(), 2);
  await page.locator(".presets button").first().click();
  const geometry = await page.locator("canvas").first().boundingBox();
  assert(Math.abs(geometry.width / geometry.height - 1.25) < 0.01);
  await change("Compound", "vincristine");
  await page
    .locator('select[aria-label="Plate / well"]')
    .selectOption({ index: 1 });
  await wait();
  await go(2);
  await shot("landscape");
  await change("Projection", "UMAP");
  await page.locator(".plot circle").nth(6).click({ force: true });
  await change("Mechanism", "DMSO");
  await page
    .locator(".filters select")
    .nth(3)
    .selectOption({ label: "vincristine" });
  await shot("no-results");
  await page
    .locator(".context select")
    .first()
    .selectOption({ label: "taxol" });
  await go(3);
  await shot("similarity");
  await change("Metric", "Correlation");
  await page.getByText("Exclude week", { exact: true }).click();
  await wait();
  await page.locator("tbody tr").nth(2).click();
  await wait();
  assert.equal(await page.locator(".double canvas").count(), 2);
  await go(4);
  await shot("concentration");
  await page.locator(".strip button").last().click();
  await wait();
  await go(5);
  await shot("benchmarks");
  await change("Protocol", "Exclude compound & week");
  await change("Method", "Logistic");
  await go(6);
  await shot("methods");
  await go(0);
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile");
  for (let i = 1; i < 7; i++) {
    await page.locator(".context button").first().click();
    await go(i);
    await shot("mobile-" + i);
  }
  await page.route("**/api/overview", (route) => route.abort());
  await page.reload();
  await page.waitForSelector(".empty");
  assert.match(await page.locator(".empty").innerText(), /unavailable/);
  await page.screenshot({ path: root + "offline.png" });
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
