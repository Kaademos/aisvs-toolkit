// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// Portal logic with no browser code: scoring, checks, import cleaning and export.
// The rules mirror src/aisvs_toolkit/assessment/scoring.py and starter/validate.py.
// tests/test_portal.py runs this file in Node and compares it with the Python results,
// so a change to the rules must be made in both places.
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.AISVSCore = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const STATUSES = ["verified", "partial", "failed", "not_assessed", "not_applicable"];
  const STATUS_LABELS = {
    verified: "Verified",
    partial: "Partial",
    failed: "Failed",
    not_assessed: "Not assessed",
    not_applicable: "Not applicable",
  };
  const METHODS = ["Automated test", "Manual review", "Automated and manual", "Vendor assurance"];
  const ENVIRONMENTS = ["Development", "Staging", "Production"];
  const PRIORITIES = ["High", "Medium", "Low"];
  const STATES = ["Open", "In progress", "Done"];
  const EXPIRY_NOTICE_DAYS = 30;
  const DATE = /^\d{4}-\d{2}-\d{2}$/;
  // Version of the assessment file format this portal reads and writes. Files with the
  // same major version and the same or an older minor version are read.
  const FORMAT_VERSION = "1.0.0";
  const FORMAT_MAJOR = 1;
  const FORMAT_MINOR = 0;

  const APPLICATION_FIELDS = [
    "name", "repository", "owner", "team", "environment", "architecture",
    "assessment_lead", "assessment_date", "appsec_reviewer", "next_review_date",
  ];
  const RESULT_FIELDS = ["status", "method", "evidence", "owner", "ticket", "review_date", "notes"];
  const REMEDIATION_FIELDS = [
    "requirement", "gap", "action", "owner", "ticket", "priority", "due_date", "state",
  ];
  const EXCEPTION_FIELDS = [
    "id", "requirement", "risk", "compensating_controls", "approved_by", "approved_on",
    "expires_on",
  ];

  const text = (value) => (typeof value === "string" ? value : "");
  const filled = (value) => text(value).trim() !== "";
  const isObject = (value) =>
    value !== null && typeof value === "object" && !Array.isArray(value);
  const own = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

  /** Active requirements in catalogue order, each with its chapter and section. */
  function activeRequirements(catalog) {
    const list = [];
    for (const chapter of catalog.chapters) {
      for (const section of chapter.sections) {
        for (const requirement of section.requirements) {
          if (requirement.status === "active") {
            list.push({ chapter, section, requirement });
          }
        }
      }
    }
    return list;
  }

  function result(doc, id) {
    const results = doc.results || {};
    return own(results, id) ? results[id] : { status: "not_assessed" };
  }

  /** "verified" needs evidence and "not_applicable" needs a reason, or it does not count. */
  function effectiveStatus(entry) {
    if (entry.status === "verified" && !filled(entry.evidence)) return "not_assessed";
    if (entry.status === "not_applicable" && !filled(entry.notes)) return "not_assessed";
    return entry.status;
  }

  /** A chapter is excluded only when marked out of scope with a justification. */
  function chapterInScope(doc, chapterId) {
    const scope = doc.scope || {};
    if (!own(scope, chapterId)) return true;
    const decision = scope[chapterId];
    if (decision.in_scope !== false) return true;
    return !filled(decision.justification);
  }

  function tally() {
    const counts = {};
    for (const status of STATUSES) counts[status] = 0;
    return { counts };
  }

  function finish(bucket) {
    const counts = bucket.counts;
    const inScope = STATUSES.reduce((sum, status) => sum + counts[status], 0);
    const applicable = inScope - counts.not_applicable;
    return {
      counts,
      in_scope: inScope,
      applicable,
      gaps: applicable - counts.verified,
      coverage: applicable ? counts.verified / applicable : null,
    };
  }

  /** Evidence-backed verification coverage: verified divided by applicable. */
  function score(catalog, doc) {
    const overall = tally();
    const byChapter = {};
    const byLevel = { 1: tally(), 2: tally(), 3: tally() };
    let verifiedWithoutEvidence = 0;
    let notApplicableWithoutJustification = 0;
    let chaptersExcludedWithoutJustification = 0;
    const scope = doc.scope || {};
    for (const chapter of catalog.chapters) {
      const bucket = (byChapter[chapter.id] = tally());
      const decision = own(scope, chapter.id) ? scope[chapter.id] : {};
      if (decision.in_scope === false && !filled(decision.justification)) {
        chaptersExcludedWithoutJustification += 1;
      }
      const inScope = chapterInScope(doc, chapter.id);
      for (const section of chapter.sections) {
        for (const requirement of section.requirements) {
          if (requirement.status !== "active") continue;
          if (!inScope || requirement.level > doc.target_level) continue;
          const entry = result(doc, requirement.id);
          const status = effectiveStatus(entry);
          if (entry.status === "verified" && status !== "verified") verifiedWithoutEvidence += 1;
          if (entry.status === "not_applicable" && status !== "not_applicable") {
            notApplicableWithoutJustification += 1;
          }
          for (const target of [overall, bucket, byLevel[requirement.level]]) {
            target.counts[status] += 1;
          }
        }
      }
    }
    const card = {
      overall: finish(overall),
      by_chapter: {},
      by_level: {},
      verified_without_evidence: verifiedWithoutEvidence,
      not_applicable_without_justification: notApplicableWithoutJustification,
      chapters_excluded_without_justification: chaptersExcludedWithoutJustification,
    };
    for (const id of Object.keys(byChapter)) card.by_chapter[id] = finish(byChapter[id]);
    for (const level of [1, 2, 3]) card.by_level[level] = finish(byLevel[level]);
    card.target_demonstrated = card.overall.applicable > 0 && card.overall.gaps === 0;
    return card;
  }

  // ------------------------------------------------------------------ questionnaire

  function suggestion(questionnaire, chapterId, capabilities) {
    const rule = questionnaire.chapters[chapterId];
    return rule.review_if.some((id) => capabilities[id] === true) ? "Review" : "Confirm scope";
  }

  function suggestedLevel(questionnaire, capabilities) {
    let level = questionnaire.level_default;
    for (const rule of questionnaire.level_rules) {
      if (rule.when.some((id) => capabilities[id] === true)) level = Math.max(level, rule.level);
    }
    return level;
  }

  // ------------------------------------------------------------------------- checks

  function daysBetween(from, to) {
    const parse = (value) => Date.UTC(+value.slice(0, 4), +value.slice(5, 7) - 1, +value.slice(8, 10));
    return Math.round((parse(to) - parse(from)) / 86400000);
  }

  const validDate = (value) => typeof value === "string" && DATE.test(value);

  /**
   * The same findings `aisvs validate` reports for an assessment file, with the same
   * codes. `today` is an ISO date. Evidence-file checks need the command line.
   */
  function findings(catalog, questionnaire, doc, today) {
    const list = [];
    const add = (severity, code, message, ids) => list.push({ severity, code, message, ids: ids || [] });
    const join = (ids) => ids.join(", ");
    const results = doc.results || {};
    const scope = doc.scope || {};
    const inScope = new Set(
      activeRequirements(catalog)
        .filter((item) => chapterInScope(doc, item.chapter.id) && item.requirement.level <= doc.target_level)
        .map((item) => item.requirement.id)
    );

    const suggested = suggestedLevel(questionnaire, doc.capabilities || {});
    if (doc.target_level < suggested) {
      add("warning", "profile-level",
        `target level is ${doc.target_level}; the questionnaire suggests at least ${suggested} for these capabilities`);
    }
    const unjustified = Object.keys(scope)
      .filter((id) => scope[id].in_scope === false && !filled(scope[id].justification))
      .sort();
    if (unjustified.length) {
      add("error", "scope-justification",
        `chapters excluded without a justification: ${join(unjustified)}`, unjustified);
    }
    const noEvidence = Object.keys(results).filter(
      (id) => results[id].status === "verified" && !filled(results[id].evidence));
    if (noEvidence.length) {
      add("error", "verified-without-evidence",
        `marked verified but no evidence is recorded: ${join(noEvidence)}`, noEvidence);
    }
    const noReason = Object.keys(results).filter(
      (id) => results[id].status === "not_applicable" && !filled(results[id].notes));
    if (noReason.length) {
      add("error", "not-applicable-without-reason",
        `marked not applicable but no justification is in the notes: ${join(noReason)}`, noReason);
    }
    for (const item of doc.exceptions || []) {
      const label = `exception ${item.id} for ${item.requirement}`;
      if (validDate(item.expires_on)) {
        const days = daysBetween(today, item.expires_on);
        if (days < 0) {
          add("error", "exception-expired", `${label} expired on ${item.expires_on}`, [item.requirement]);
        } else if (days <= EXPIRY_NOTICE_DAYS) {
          add("warning", "exception-expiring", `${label} expires on ${item.expires_on}`, [item.requirement]);
        }
      }
      const status = result(doc, item.requirement).status;
      if (status !== "failed" && status !== "partial") {
        add("warning", "exception-unneeded",
          `${label}: the requirement is '${status}', so an accepted risk is not expected`,
          [item.requirement]);
      }
    }
    const planned = new Set((doc.remediation || []).map((item) => item.requirement));
    for (const item of doc.exceptions || []) planned.add(item.requirement);
    const unplanned = Object.keys(results).filter((id) =>
      (results[id].status === "failed" || results[id].status === "partial") &&
      inScope.has(id) && !planned.has(id) && !filled(results[id].ticket));
    if (unplanned.length) {
      add("warning", "gap-without-plan",
        `failed or partial with no ticket, remediation item or exception: ${join(unplanned)}`, unplanned);
    }
    for (const item of doc.remediation || []) {
      if (validDate(item.due_date) && item.due_date < today && (item.state || "Open") !== "Done") {
        add("warning", "remediation-overdue",
          `remediation for ${item.requirement} was due on ${item.due_date}`, [item.requirement]);
      }
    }
    const review = (doc.application || {}).next_review_date;
    if (validDate(review) && review < today) {
      add("warning", "review-overdue", `next review date ${review} has passed`);
    }
    return list;
  }

  // ------------------------------------------------------------------------- import

  /**
   * Build a clean assessment document from parsed, untrusted data. Only known fields
   * are copied, so nothing unexpected is stored or shown. Returns the document and a
   * list of problems; the document is null when it cannot be used at all.
   */
  function clean(data, catalog, questionnaire) {
    const problems = [];
    if (!isObject(data)) return { doc: null, problems: ["The file is not an AISVS assessment."] };
    const standard = isObject(data.standard) ? data.standard : {};
    const version = String(standard.version === undefined ? "" : standard.version);
    if (standard.id !== "OWASP-AISVS") {
      return { doc: null, problems: ["The file does not say it is for OWASP AISVS (standard.id)."] };
    }
    if (version !== catalog.standard.version) {
      return {
        doc: null,
        problems: [`The file is for AISVS ${version || "?"}. This portal holds AISVS ${catalog.standard.version}.`],
      };
    }
    const format = /^(\d+)\.(\d+)\.\d+$/.exec(typeof data.schema_version === "string" ? data.schema_version : "");
    if (format && (Number(format[1]) !== FORMAT_MAJOR || Number(format[2]) > FORMAT_MINOR)) {
      const newer = Number(format[1]) >= FORMAT_MAJOR;
      return {
        doc: null,
        problems: [
          newer
            ? `The file uses format ${data.schema_version}, which is newer than this portal understands (${FORMAT_VERSION}). Use a newer portal.`
            : `The file uses format ${data.schema_version}, which this portal no longer reads (it reads ${FORMAT_MAJOR}.x).`,
        ],
      };
    }
    const application = {};
    const sourceApp = isObject(data.application) ? data.application : {};
    for (const field of APPLICATION_FIELDS) {
      if (!filled(sourceApp[field])) continue;
      const value = sourceApp[field].trim();
      if (field.endsWith("_date") && !DATE.test(value)) continue;
      application[field] = value;
    }
    if (!application.name) return { doc: null, problems: ["The file has no application name."] };
    if (application.environment && !ENVIRONMENTS.includes(application.environment)) {
      problems.push(`Unknown environment "${application.environment}" was dropped.`);
      delete application.environment;
    }
    let level = data.target_level;
    if (![1, 2, 3].includes(level)) {
      problems.push("The target level was missing or invalid. Level 1 is used.");
      level = 1;
    }
    const capabilities = {};
    const sourceCaps = isObject(data.capabilities) ? data.capabilities : {};
    for (const capability of questionnaire.capabilities) {
      capabilities[capability.id] = sourceCaps[capability.id] === true;
    }
    const chapterIds = new Set(catalog.chapters.map((chapter) => chapter.id));
    const scope = {};
    const sourceScope = isObject(data.scope) ? data.scope : {};
    for (const id of Object.keys(sourceScope)) {
      const decision = sourceScope[id];
      if (!chapterIds.has(id) || !isObject(decision)) {
        problems.push(`Scope entry "${id}" is not a chapter of AISVS ${version} and was dropped.`);
        continue;
      }
      if (decision.in_scope === false) {
        scope[id] = { in_scope: false };
        if (filled(decision.justification)) scope[id].justification = decision.justification.trim();
      }
    }
    const active = new Set(activeRequirements(catalog).map((item) => item.requirement.id));
    const results = {};
    const sourceResults = isObject(data.results) ? data.results : {};
    const dropped = [];
    for (const item of activeRequirements(catalog)) {
      const id = item.requirement.id;
      if (!own(sourceResults, id) || !isObject(sourceResults[id])) continue;
      const entry = cleanResult(sourceResults[id]);
      if (entry) results[id] = entry;
    }
    for (const id of Object.keys(sourceResults)) if (!active.has(id)) dropped.push(id);
    if (dropped.length) {
      problems.push(`Results for IDs that are not active requirements were dropped: ${dropped.join(", ")}.`);
    }
    const doc = {
      schema_version: FORMAT_VERSION,
      standard: { id: "OWASP-AISVS", version },
      application,
      target_level: level,
      capabilities,
      scope,
      results,
      remediation: cleanRows(data.remediation, REMEDIATION_FIELDS, { priority: PRIORITIES, state: STATES }),
      exceptions: cleanRows(data.exceptions, EXCEPTION_FIELDS, {}),
    };
    return { doc, problems };
  }

  function cleanResult(source) {
    if (!STATUSES.includes(source.status)) return null;
    const entry = { status: source.status };
    for (const field of RESULT_FIELDS.slice(1)) {
      if (!filled(source[field])) continue;
      const value = source[field].trim();
      if (field === "method" && !METHODS.includes(value)) continue;
      if (field === "review_date" && !DATE.test(value)) continue;
      entry[field] = value;
    }
    return Object.keys(entry).length === 1 && entry.status === "not_assessed" ? null : entry;
  }

  function cleanRows(source, fields, choices) {
    if (!Array.isArray(source)) return [];
    const rows = [];
    for (const item of source) {
      if (!isObject(item)) continue;
      const row = {};
      for (const field of fields) {
        if (!filled(item[field])) continue;
        const value = item[field].trim();
        if (choices[field] && !choices[field].includes(value)) continue;
        if (/_(date|on)$/.test(field) && !DATE.test(value)) continue;
        row[field] = value;
      }
      if (Object.keys(row).length) rows.push(row);
    }
    return rows;
  }

  function newDocument(catalog, questionnaire, name) {
    const capabilities = {};
    for (const capability of questionnaire.capabilities) capabilities[capability.id] = false;
    return {
      schema_version: FORMAT_VERSION,
      standard: { id: "OWASP-AISVS", version: catalog.standard.version },
      application: { name },
      target_level: 1,
      capabilities,
      scope: {},
      results: {},
      remediation: [],
      exceptions: [],
    };
  }

  // ------------------------------------------------------------------------- export

  const PLAIN = /^[A-Za-z][A-Za-z0-9 _./()-]*[A-Za-z0-9)]$/;
  const RESERVED = /^(true|false|null|yes|no|on|off|y|n|~)$/i;

  /** A YAML scalar. Anything that is not obviously plain is written as a JSON string. */
  function scalar(value) {
    if (typeof value === "boolean" || typeof value === "number") return String(value);
    const string = String(value);
    if (PLAIN.test(string) && !RESERVED.test(string) && !string.includes("  ")) return string;
    return JSON.stringify(string);
  }

  function yamlMap(lines, indent, object, fields) {
    for (const field of fields) {
      if (own(object, field) && object[field] !== "" && object[field] !== undefined) {
        lines.push(`${indent}${field}: ${scalar(object[field])}`);
      }
    }
  }

  /** The assessment as a YAML file that `aisvs validate` accepts. */
  function toYaml(doc, catalog) {
    const lines = [
      "# AISVS assessment: the result for each requirement, with evidence.",
      "# Written by the AISVS Toolkit portal. Check it with: aisvs validate",
      `schema_version: ${scalar(doc.schema_version)}`,
      "standard:",
      `  id: ${doc.standard.id}`,
      `  version: ${JSON.stringify(doc.standard.version)}`,
      "",
      "application:",
    ];
    yamlMap(lines, "  ", doc.application, APPLICATION_FIELDS);
    lines.push("", `target_level: ${doc.target_level}`, "", "capabilities:");
    for (const id of Object.keys(doc.capabilities)) lines.push(`  ${id}: ${doc.capabilities[id] === true}`);
    const scopeIds = catalog.chapters.map((c) => c.id).filter((id) => own(doc.scope, id));
    lines.push("", scopeIds.length ? "scope:" : "scope: {}");
    for (const id of scopeIds) {
      lines.push(`  ${id}:`, `    in_scope: ${doc.scope[id].in_scope !== false}`);
      if (filled(doc.scope[id].justification)) {
        lines.push(`    justification: ${scalar(doc.scope[id].justification)}`);
      }
    }
    const resultIds = activeRequirements(catalog)
      .map((item) => item.requirement.id)
      .filter((id) => own(doc.results, id));
    lines.push("", resultIds.length ? "results:" : "results: {}");
    for (const id of resultIds) {
      lines.push(`  ${id}:`);
      yamlMap(lines, "    ", doc.results[id], RESULT_FIELDS);
    }
    for (const [key, fields] of [["remediation", REMEDIATION_FIELDS], ["exceptions", EXCEPTION_FIELDS]]) {
      const rows = doc[key] || [];
      lines.push("", rows.length ? `${key}:` : `${key}: []`);
      for (const row of rows) {
        const item = [];
        yamlMap(item, "    ", row, fields);
        if (!item.length) continue;
        item[0] = "  - " + item[0].slice(4);
        lines.push(...item);
      }
    }
    return lines.join("\n") + "\n";
  }

  /** One CSV cell. Text that a spreadsheet could read as a formula is defused. */
  function csvCell(value) {
    let string = value === null || value === undefined ? "" : String(value);
    if (/^[=+\-@\t\r]/.test(string)) string = "'" + string;
    return /[",\n\r]/.test(string) ? '"' + string.replace(/"/g, '""') + '"' : string;
  }

  function toCsv(header, rows) {
    return [header, ...rows].map((row) => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
  }

  /** One row per in-scope requirement, for the CSV export. */
  function requirementRows(catalog, doc) {
    const version = catalog.standard.version;
    const rows = [];
    for (const item of activeRequirements(catalog)) {
      const requirement = item.requirement;
      if (!chapterInScope(doc, item.chapter.id) || requirement.level > doc.target_level) continue;
      const entry = result(doc, requirement.id);
      rows.push([
        `v${version}-${requirement.id}`, item.chapter.id, requirement.level,
        STATUS_LABELS[effectiveStatus(entry)], entry.method || "", entry.evidence || "",
        entry.owner || "", entry.ticket || "", entry.review_date || "", entry.notes || "",
        requirement.description,
      ]);
    }
    return rows;
  }

  const REQUIREMENT_HEADER = [
    "Requirement", "Chapter", "Level", "Status", "Method", "Evidence", "Owner", "Ticket",
    "Review date", "Notes", "Requirement text (OWASP AISVS)",
  ];

  /** The figures the portfolio view shows for one application. */
  function summary(catalog, questionnaire, doc, today) {
    const card = score(catalog, doc);
    const list = findings(catalog, questionnaire, doc, today);
    return {
      name: doc.application.name,
      owner: doc.application.owner || "",
      target_level: doc.target_level,
      in_scope: card.overall.in_scope,
      applicable: card.overall.applicable,
      verified: card.overall.counts.verified,
      partial: card.overall.counts.partial,
      failed: card.overall.counts.failed,
      not_assessed: card.overall.counts.not_assessed,
      gaps: card.overall.gaps,
      coverage: card.overall.coverage,
      accepted_risks: (doc.exceptions || []).length,
      expired_risks: list.filter((item) => item.code === "exception-expired").length,
      errors: list.filter((item) => item.severity === "error").length,
      warnings: list.filter((item) => item.severity === "warning").length,
      next_review_date: doc.application.next_review_date || "",
    };
  }

  return {
    STATUSES, STATUS_LABELS, METHODS, ENVIRONMENTS, PRIORITIES, STATES, DATE,
    APPLICATION_FIELDS, RESULT_FIELDS, REMEDIATION_FIELDS, EXCEPTION_FIELDS,
    REQUIREMENT_HEADER,
    activeRequirements, result, effectiveStatus, chapterInScope, score, suggestion,
    suggestedLevel, findings, clean, newDocument, toYaml, toCsv, csvCell,
    requirementRows, summary, filled,
  };
});
