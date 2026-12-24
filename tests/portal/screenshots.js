// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// Takes the portal screenshots used in the documentation (docs/images/portal-*.png).
// Every application shown is made up. Run from the repository root, inside the
// Playwright container image, after `aisvs-portal build`:
//   npm install --no-save --ignore-scripts playwright@1.66.1
//   node tests/portal/screenshots.js
"use strict";

const { chromium } = require("playwright");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.join(__dirname, "..", "..");
const PORTAL = path.join(ROOT, "portal", "aisvs-portal-v1.01.html");
const EXAMPLE = path.join(ROOT, "examples", "customer-support-assistant", "aisvs-assessment.yml");
const OUT = process.env.SCREENSHOT_OUT || path.join(ROOT, "docs", "images");
const WORK = fs.mkdtempSync(path.join(os.tmpdir(), "aisvs-shots-"));

const assessment = (file, name, owner, level, review, results) => {
  const lines = Object.entries(results).map(([id, r]) =>
    `  ${id}: {status: ${r[0]}${r[1] ? `, evidence: "${r[1]}"` : ""}${r[2] ? `, ticket: "${r[2]}"` : ""}}`);
  const target = path.join(WORK, file);
  fs.writeFileSync(target, `schema_version: "1.0.0"
standard: {id: OWASP-AISVS, version: "1.01"}
application: {name: ${name}, owner: ${owner}, next_review_date: "${review}"}
target_level: ${level}
capabilities: {llm: true, rag: true, production: true}
scope:
  C1: {in_scope: false, justification: "No training or fine-tuning."}
results:
${lines.join("\n")}
`);
  return target;
};

const verified = (ids) => Object.fromEntries(ids.map((id) => [id, ["verified", "tests/ai-security/"]]));
const SEARCH = assessment("search.yml", "document-search", "Knowledge team", 1, "2027-03-01", {
  ...verified(["C2.1.1", "C2.1.2", "C2.1.4", "C2.2.1", "C3.1.1", "C5.1.1", "C5.2.1", "C7.1.1",
    "C7.2.1", "C8.1.1", "C8.1.2", "C12.1.1"]),
  "C5.2.2": ["failed", "", "SEC-212"],
  "C8.2.1": ["partial", "", "SEC-215"],
});
const TRIAGE = assessment("triage.yml", "claims-triage-agent", "Claims team", 2, "2027-01-15", {
  ...verified(["C2.1.1", "C2.1.2", "C2.2.1", "C5.1.1", "C7.1.1", "C9.1.2"]),
  "C9.1.1": ["failed"],
  "C9.5.3": ["failed", "", "SEC-198"],
});

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1200, height: 760 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  await page.goto("file://" + PORTAL);
  await page.locator("#import-files").setInputFiles([EXAMPLE, SEARCH, TRIAGE]);
  await page.getByText("3 applications imported.").waitFor();
  await page.reload(); // clears the import message
  await page.getByRole("link", { name: "customer-support-assistant" }).waitFor();
  await page.screenshot({ path: path.join(OUT, "portal-portfolio.png"), fullPage: true });

  const row = page.locator("tbody tr", { hasText: "customer-support-assistant" });
  await row.getByRole("link", { name: "Assess" }).click();
  const first = page.locator("article.requirement").first();
  await first.locator("summary").click();
  await first.getByText("What to build").waitFor();
  await page.screenshot({ path: path.join(OUT, "portal-assess.png") });

  await page.getByRole("link", { name: "Scorecard", exact: true }).click();
  await page.getByRole("heading", { name: /Scorecard/ }).first().waitFor();
  await page.screenshot({ path: path.join(OUT, "portal-scorecard.png") });

  await browser.close();
  console.log(`Wrote three screenshots to ${OUT}`);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
