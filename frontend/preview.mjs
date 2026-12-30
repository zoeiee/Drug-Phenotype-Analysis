import { chromium } from "playwright-core";
import fs from "node:fs";
const b = await chromium.launch({ channel: "chrome", headless: true });
const p = await b.newPage({ viewport: { width: 1450, height: 890 } });

for (const [i, list] of [
  [
    "desktop",
    [
      "compound",
      "landscape",
      "similarity",
      "concentration",
      "benchmarks",
      "methods",
    ],
  ],
  [
    "mobile",
    [
      "mobile",
      "mobile-1",
      "mobile-2",
      "mobile-3",
      "mobile-4",
      "mobile-5",
      "mobile-6",
    ],
  ],
]) {
  await p.setContent(
    '<body style="margin:0;display:flex;align-items:flex-start;background:#eee">' +
      list
        .map(
          (name) =>
            '<img src="data:image/png;base64,' +
            fs
              .readFileSync("../reports/screenshots/" + name + ".png")
              .toString("base64") +
            '" style="width:' +
            100 / list.length +
            '%">',
        )
        .join("") +
      "</body>",
  );
  await p.screenshot({ path: "../outputs/" + i + ".png", fullPage: true });
}
await b.close();
