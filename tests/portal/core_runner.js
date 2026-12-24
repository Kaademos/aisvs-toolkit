// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// Runs the portal's logic module in Node for tests/test_portal.py.
// Reads {data, document, today} as JSON on standard input and prints the results.
"use strict";

const path = require("path");
const assets = path.join(__dirname, "..", "..", "src", "aisvs_toolkit", "portal", "assets");
const Core = require(path.join(assets, "core.js"));
const yaml = require(path.join(assets, "vendor", "js-yaml.min.js"));

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => {
  const { data, document, text, today } = JSON.parse(input);
  const raw = text === undefined ? document : yaml.load(text, { schema: yaml.CORE_SCHEMA });
  const { doc, problems } = Core.clean(raw, data.catalog, data.questionnaire);
  const output = { problems, doc };
  if (doc) {
    output.score = Core.score(data.catalog, doc);
    output.findings = Core.findings(data.catalog, data.questionnaire, doc, today);
    output.yaml = Core.toYaml(doc, data.catalog);
    output.reparsed = yaml.load(output.yaml, { schema: yaml.CORE_SCHEMA });
    output.summary = Core.summary(data.catalog, data.questionnaire, doc, today);
    output.csv = Core.toCsv(Core.REQUIREMENT_HEADER, Core.requirementRows(data.catalog, doc));
    output.suggested_level = Core.suggestedLevel(data.questionnaire, doc.capabilities);
    output.suggestions = data.catalog.chapters.map((chapter) =>
      Core.suggestion(data.questionnaire, chapter.id, doc.capabilities));
    output.polluted = {}.polluted !== undefined || Object.prototype.status !== undefined;
  }
  process.stdout.write(JSON.stringify(output));
});
