// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// Draws docs/images/terminal-quickstart.png from docs/images/terminal-quickstart.txt.
// The text file is a real terminal session: lines that start with "$ " are commands,
// "..." marks output that was cut, everything else is output as printed. To refresh it,
// run the commands in a clean Python container, paste the output into the text file,
// then run this script the same way as tests/portal/screenshots.js.
"use strict";

const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const IMAGES = path.join(__dirname, "..", "..", "docs", "images");
const lines = fs.readFileSync(path.join(IMAGES, "terminal-quickstart.txt"), "utf8").trimEnd().split("\n");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 980, height: 600 }, deviceScaleFactor: 1 });
  await page.setContent(`<!DOCTYPE html><meta charset="utf-8"><style>
    body { margin: 0; background: #ffffff; }
    .window { margin: 0; background: #1e2430; border-radius: 8px; overflow: hidden; }
    .bar { background: #2c3444; padding: 9px 14px; color: #aab4c6; font: 13px sans-serif; }
    pre { margin: 0; padding: 14px 18px 18px; color: #d8dee9; white-space: pre-wrap;
          overflow-wrap: anywhere; font: 14px/1.5 "DejaVu Sans Mono", "Liberation Mono", monospace; }
    .cmd { color: #ffffff; font-weight: bold; } .prompt { color: #7fd18b; } .cut { color: #7b879c; }
  </style><div class="window"><div class="bar">Terminal</div><pre id="out"></pre></div>`);
  await page.evaluate((rows) => {
    const out = document.getElementById("out");
    for (const row of rows) {
      const line = document.createElement("div");
      if (row.startsWith("$ ")) {
        const prompt = document.createElement("span");
        prompt.className = "prompt";
        prompt.textContent = "$ ";
        const command = document.createElement("span");
        command.className = "cmd";
        command.textContent = row.slice(2);
        line.append(prompt, command);
      } else {
        if (row === "...") line.className = "cut";
        line.textContent = row === "" ? "\u00a0" : row;
      }
      out.append(line);
    }
  }, lines);
  await page.locator(".window").screenshot({ path: path.join(IMAGES, "terminal-quickstart.png") });
  await browser.close();
  console.log("Wrote docs/images/terminal-quickstart.png");
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
