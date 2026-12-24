// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// End-to-end test of the portal in a real browser (Playwright, Chromium).
// It creates an assessment, exports it, imports files (including hostile ones) and
// checks that the page cannot reach the network or run injected code.
//
// Run from the repository root, inside the Playwright container image:
//   npm install --no-save --ignore-scripts playwright@1.66.1
//   node tests/portal/e2e.js
// Optional: PORTAL_OUT=<folder> keeps the downloads and screenshots.
"use strict";

const { chromium } = require("playwright");
const fs = require("fs");
const os = require("os");
const path = require("path");
const assert = require("assert");

const ROOT = path.join(__dirname, "..", "..");
const PORTAL = path.join(ROOT, "portal", "aisvs-portal-v1.01.html");
const EXAMPLE = path.join(ROOT, "examples", "customer-support-assistant", "aisvs-assessment.yml");
const WORK = fs.mkdtempSync(path.join(os.tmpdir(), "aisvs-portal-"));
const OUT = process.env.PORTAL_OUT || path.join(WORK, "out");
fs.mkdirSync(OUT, { recursive: true });

const fixture = (name, text) => {
  const file = path.join(WORK, name);
  fs.writeFileSync(file, text);
  return file;
};
const HOSTILE = fixture("hostile.yml", `schema_version: "1.0.0"
standard: {id: OWASP-AISVS, version: "1.01"}
application:
  name: '<img src=x onerror="window.pwned=1">'
  owner: "=cmd|' /C calc'!A0"
  __proto__: {polluted: true}
target_level: 2
capabilities: {llm: true, __proto__: {x: 1}}
results:
  C99.1.1: {status: failed}
  C2.1.1: {status: verified, evidence: "<script>window.pwned=1</script>", review_date: 2026-12-01}
  __proto__: {status: failed}
`);
const WRONG_VERSION = fixture("wrong-version.yml", `schema_version: "1.0.0"
standard: {id: OWASP-AISVS, version: "9.99"}
application: {name: x}
target_level: 1
capabilities: {}
`);
const GARBAGE = fixture("garbage.yml", "a: [1, 2\n  b: }\n");

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const problems = [];
  const requests = [];
  page.on("console", (m) => { if (m.type() === "error") problems.push("console: " + m.text()); });
  page.on("pageerror", (e) => problems.push("pageerror: " + e.message));
  page.on("request", (r) => requests.push(r.url()));
  const url = "file://" + PORTAL;
  await page.goto(url);
  assert.equal(await page.locator("h1").textContent(), "Applications");
  assert.ok(await page.getByText("No applications yet").isVisible());
  assert.ok(!/^(false|null|undefined)$/m.test(await page.locator("main").innerText()));

  // Every form control must have an accessible name.
  const unlabelled = () => page.evaluate(() =>
    Array.from(document.querySelectorAll("main input, main select, main textarea"))
      .filter((el) => !(el.labels && el.labels.length) && !el.getAttribute("aria-label")).length);

  // New application -> profile
  await page.getByRole("button", { name: "New application" }).click();
  await page.getByLabel("Application name").fill("Claims triage bot");
  await page.getByLabel("Owner").fill("Claims team");
  await page.getByLabel(/life-safety decisions/).check();
  assert.match(await page.locator("p.notice").first().textContent(), /Suggested minimum target level: 3/);
  await page.getByLabel("Target level").selectOption("2");
  assert.equal(await unlabelled(), 0);
  await page.screenshot({ path: path.join(OUT, "1-profile.png"), fullPage: true });

  // Scope
  await page.getByRole("link", { name: "Next: confirm scope" }).click();
  await page.getByRole("checkbox", { name: /^C1 / }).uncheck();
  assert.ok(await page.getByText("Add a reason. Without one the chapter still counts as in scope.").isVisible());
  await page.getByLabel("Reason for excluding C1", { exact: true }).fill("No training or fine-tuning.");
  assert.equal(await unlabelled(), 0);
  await page.screenshot({ path: path.join(OUT, "2-scope.png"), fullPage: true });

  // Assess
  await page.getByRole("link", { name: "Next: assess requirements" }).click();
  const first = page.locator("article.requirement").first();
  assert.match(await first.locator("h3").textContent(), /v1\.01-C2\.1\.1/);
  await first.getByLabel("Status").selectOption("verified");
  assert.ok(await first.getByText("Add evidence. Without it this counts as not assessed.").isVisible());
  assert.match(await page.locator("p.notice").first().textContent(), / 0 verified/);
  await first.getByLabel("Evidence").fill("tests/test_input.py");
  assert.match(await page.locator("p.notice").first().textContent(), / 1 verified/);
  await first.locator("summary").click();
  assert.ok(await first.getByText("What to build").isVisible());
  const second = page.locator("article.requirement").nth(1);
  await second.getByLabel("Status").selectOption("failed");
  assert.equal(await unlabelled(), 0);
  await page.screenshot({ path: path.join(OUT, "3-assess.png") });
  await page.getByLabel("Search").fill("C2.1.1");
  assert.equal(await page.locator("article.requirement").count(), 1);
  await page.getByLabel("Search").fill("");

  // Plan
  await page.getByRole("link", { name: "Next: plan the gaps" }).click();
  await page.getByRole("button", { name: "Add accepted risk" }).click();
  const risk = page.locator("fieldset.row").last();
  await risk.getByLabel("ID").fill("EX-1");
  await risk.getByLabel("Requirement").fill("C2.1.2");
  await risk.getByLabel("Risk", { exact: true }).fill("Accepted for the pilot: \"quoted\" # not a comment");
  await risk.getByLabel("Approved by").fill("CISO");
  await risk.getByLabel("Expires on").fill("2020-01-01");
  assert.equal(await unlabelled(), 0);

  // Scorecard
  await page.getByRole("link", { name: "Next: see the scorecard" }).click();
  await page.getByText("exception EX-1 for C2.1.2 expired on 2020-01-01").waitFor();
  assert.ok(await page.getByText(/target level is 2; the questionnaire suggests at least 3/).isVisible());
  await page.screenshot({ path: path.join(OUT, "4-scorecard.png"), fullPage: true });

  // Export YAML
  await page.getByRole("link", { name: "Export files" }).click();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download aisvs-assessment.yml" }).click(),
  ]);
  await download.saveAs(path.join(OUT, "exported.yml"));
  const [csv] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name: "Download CSV" }).click(),
  ]);
  await csv.saveAs(path.join(OUT, "exported.csv"));

  // Import the worked example and a hostile file
  await page.getByRole("link", { name: "Applications", exact: true }).first().click();
  await page.locator("#import-files").setInputFiles([EXAMPLE, HOSTILE, WRONG_VERSION, GARBAGE]);
  await page.getByText("2 applications imported.").waitFor();
  const messages = await page.locator("ul.notice li").allTextContents();
  assert.ok(messages.some((m) => m.includes("wrong-version.yml: The file is for AISVS 9.99")), messages.join("|"));
  assert.ok(messages.some((m) => m.includes("garbage.yml")), messages.join("|"));
  assert.ok(messages.some((m) => m.includes("C99.1.1")), messages.join("|"));
  const row = page.locator("tbody tr", { hasText: "customer-support-assistant" });
  assert.match(await row.textContent(), /70 of 145/);
  assert.match(await row.textContent(), /48%/);
  // The hostile name is shown as text and nothing ran.
  assert.ok(await page.getByText('<img src=x onerror="window.pwned=1">').first().isVisible());
  assert.equal(await page.evaluate(() => window.pwned), undefined);
  assert.equal(await page.locator("main img").count(), 0);
  await page.screenshot({ path: path.join(OUT, "5-portfolio.png"), fullPage: true });

  // Sorting
  await page.getByRole("button", { name: "Coverage" }).click();
  await page.getByRole("button", { name: /Coverage/ }).click();
  assert.match(await page.locator("tbody tr").first().textContent(), /customer-support-assistant/);

  // Portfolio CSV
  const [pcsv] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name: "Download portfolio (CSV)" }).click(),
  ]);
  await pcsv.saveAs(path.join(OUT, "portfolio.csv"));
  const [bak] = await Promise.all([
    page.waitForEvent("download"), page.getByRole("button", { name: "Back up all (JSON)" }).click(),
  ]);
  await bak.saveAs(path.join(OUT, "backup.json"));

  // Persistence across a reload
  await page.reload();
  assert.equal(await page.locator("tbody tr").count(), 3);

  // The page cannot reach the network.
  const blocked = await page.evaluate(async () => {
    try { await fetch("https://example.com/"); return "allowed"; } catch (e) { return "blocked"; }
  });
  assert.equal(blocked, "blocked");
  const inline = await page.evaluate(() => {
    const s = document.createElement("script"); s.textContent = "window.injected = 1"; document.body.append(s);
    return window.injected;
  });
  assert.equal(inline, undefined);
  const outside = requests.filter((u) => !u.startsWith(url) && !u.startsWith("blob:"));
  assert.deepEqual(outside, []);

  // Restore from backup into a clean browser profile
  const other = await (await browser.newContext()).newPage();
  await other.goto(url);
  await other.locator("#import-files").setInputFiles([path.join(OUT, "backup.json")]);
  await other.getByText("3 applications imported.").waitFor();

  // Scorecard of the example, dark scheme, and print layout
  await page.emulateMedia({ colorScheme: "dark" });
  await row.getByRole("link", { name: "customer-support-assistant" }).click();
  await page.screenshot({ path: path.join(OUT, "6-example-scorecard-dark.png"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 800 });
  await page.screenshot({ path: path.join(OUT, "7-mobile.png") });

  const expected = problems.filter((p) => !/Content Security Policy|Refused to|Failed to fetch|violates the following/i.test(p));
  assert.deepEqual(expected, [], "unexpected page errors");
  fs.writeFileSync(path.join(OUT, "problems.txt"), problems.join("\n"));
  await browser.close();
  console.log("Portal end-to-end test passed.");
})().catch((e) => { console.error("Portal end-to-end test FAILED:", e.message.split("\n").slice(0, 12).join("\n")); process.exit(1); });
