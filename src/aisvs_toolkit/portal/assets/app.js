// SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
//
// SPDX-License-Identifier: Apache-2.0

// Portal user interface. Everything runs in this page: no request is ever sent, and
// the page's Content-Security-Policy forbids it. Assessments are kept in the
// browser's local storage and leave only when the user downloads a file.
//
// Text from files and from the user is always written with textContent, never as HTML.
(function () {
  "use strict";

  const Core = window.AISVSCore;
  const DATA = JSON.parse(document.getElementById("aisvs-data").textContent);
  const CATALOG = DATA.catalog;
  const QUESTIONS = DATA.questionnaire;
  const VERSION = CATALOG.standard.version;
  const ACTIVE = Core.activeRequirements(CATALOG);
  const PREFIX = "aisvs-portal:v1:";
  const main = document.getElementById("main");
  const status = document.getElementById("status");

  // ------------------------------------------------------------------- DOM helper

  function h(tag, props, ...children) {
    const element = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === false || value === null || value === undefined) continue;
      if (key === "class") element.className = value;
      else if (key === "text") element.textContent = value;
      else if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
      else if (key === "value") element.value = value;
      else if (key === "checked" || key === "disabled" || key === "selected" || key === "open") {
        element[key] = Boolean(value);
      } else element.setAttribute(key, value === true ? "" : String(value));
    }
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      element.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return element;
  }

  /** Add content to the page, leaving out anything that is switched off. */
  function show(...children) {
    main.append(...children.flat(Infinity).filter((child) => child instanceof Node));
  }

  const today = () => {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  };
  const percent = (value) => (value === null ? "n/a" : `${Math.round(value * 100)}%`);
  let counter = 0;
  const uid = (prefix) => `${prefix}-${++counter}`;

  function announce(message) {
    status.textContent = message;
  }

  // ------------------------------------------------------------------------ store

  const store = {
    memory: new Map(),
    persistent: true,
    read(key) {
      try {
        const value = window.localStorage.getItem(PREFIX + key);
        return value === null ? this.memory.get(key) || null : value;
      } catch (error) {
        this.persistent = false;
        return this.memory.get(key) || null;
      }
    },
    write(key, value) {
      try {
        window.localStorage.setItem(PREFIX + key, value);
      } catch (error) {
        this.persistent = false;
        this.memory.set(key, value);
      }
    },
    remove(key) {
      this.memory.delete(key);
      try {
        window.localStorage.removeItem(PREFIX + key);
      } catch (error) {
        this.persistent = false;
      }
    },
    index() {
      try {
        const list = JSON.parse(this.read("index") || "[]");
        return Array.isArray(list) ? list.filter((id) => typeof id === "string") : [];
      } catch (error) {
        return [];
      }
    },
    load(id) {
      try {
        const record = JSON.parse(this.read("doc:" + id) || "null");
        if (!record) return null;
        const { doc } = Core.clean(record.doc, CATALOG, QUESTIONS);
        return doc ? { id, updated: String(record.updated || ""), doc } : null;
      } catch (error) {
        return null;
      }
    },
    save(id, doc) {
      const index = this.index();
      if (!index.includes(id)) {
        index.push(id);
        this.write("index", JSON.stringify(index));
      }
      this.write("doc:" + id, JSON.stringify({ updated: new Date().toISOString(), doc }));
    },
    add(doc) {
      const id = window.crypto && window.crypto.randomUUID
        ? window.crypto.randomUUID()
        : `a${Date.now()}${Math.floor(Math.random() * 1e6)}`;
      this.save(id, doc);
      return id;
    },
    delete(id) {
      this.write("index", JSON.stringify(this.index().filter((item) => item !== id)));
      this.remove("doc:" + id);
    },
    all() {
      return this.index().map((id) => this.load(id)).filter(Boolean);
    },
  };

  // Typing saves after a short pause. Anything still waiting is written before the
  // view changes or the page is hidden, so an edit is never lost.
  let saveTimer = null;
  let pending = null;
  function flush() {
    window.clearTimeout(saveTimer);
    if (!pending) return;
    store.save(pending.id, pending.doc);
    pending = null;
    announce(store.persistent ? "Saved in this browser." : "Not saved: browser storage is unavailable.");
  }
  function saveSoon(record) {
    window.clearTimeout(saveTimer);
    pending = record;
    saveTimer = window.setTimeout(flush, 250);
  }
  function saveNow(record) {
    pending = record;
    flush();
  }

  // ---------------------------------------------------------------------- download

  function download(filename, text, type) {
    const url = URL.createObjectURL(new Blob([text], { type }));
    const link = h("a", { href: url, download: filename });
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    announce(`Downloaded ${filename}.`);
  }

  const slug = (name) =>
    name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "application";

  // ------------------------------------------------------------------------ import

  function parseFile(text) {
    // CORE_SCHEMA keeps dates as text and never builds anything but plain data.
    return window.jsyaml.load(text, { schema: window.jsyaml.CORE_SCHEMA });
  }

  async function importFiles(files) {
    const messages = [];
    let added = 0;
    for (const file of files) {
      if (file.size > 5 * 1024 * 1024) {
        messages.push(`${file.name}: larger than 5 MB, skipped.`);
        continue;
      }
      let parsed;
      try {
        parsed = parseFile(await file.text());
      } catch (error) {
        messages.push(`${file.name}: could not be read as YAML or JSON.`);
        continue;
      }
      const documents = parsed && Array.isArray(parsed.assessments) ? parsed.assessments : [parsed];
      for (const item of documents) {
        const { doc, problems } = Core.clean(item, CATALOG, QUESTIONS);
        for (const problem of problems) messages.push(`${file.name}: ${problem}`);
        if (doc) {
          store.add(doc);
          added += 1;
        }
      }
    }
    messages.unshift(`${added} application${added === 1 ? "" : "s"} imported.`);
    return messages;
  }

  // ------------------------------------------------------------------------ routing

  function route() {
    flush();
    const parts = window.location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
    main.replaceChildren();
    if (parts[0] === "app" && parts[1]) {
      const record = store.load(parts[1]);
      if (record) return renderApplication(record, parts[2] || "profile");
    }
    if (parts[0] === "about") return renderAbout();
    return renderPortfolio();
  }

  function go(hash) {
    if (window.location.hash === hash) route();
    else window.location.hash = hash;
  }

  // ---------------------------------------------------------------------- portfolio

  let portfolioSort = { key: "name", ascending: true };
  let portfolioMessages = [];

  function renderPortfolio() {
    document.title = "Applications | AISVS Toolkit portal";
    const records = store.all();
    const rows = records.map((record) => ({
      record,
      summary: Core.summary(CATALOG, QUESTIONS, record.doc, today()),
    }));
    const picker = h("input", {
      type: "file", id: "import-files", multiple: true, accept: ".yml,.yaml,.json", class: "visually-hidden",
      onchange: async (event) => {
        portfolioMessages = await importFiles(Array.from(event.target.files));
        route();
      },
    });
    show(
      h("h1", { text: "Applications" }),
      h("p", { class: "lead" },
        `Assess applications against OWASP AISVS ${VERSION} and see them side by side. `,
        "Nothing is uploaded: your answers stay in this browser until you download them."),
      !store.persistent && h("p", { class: "notice warning", role: "alert" },
        "This browser is blocking local storage, so nothing will be kept when you close the page. Download your work before you leave."),
      h("div", { class: "toolbar" },
        h("button", { type: "button", class: "primary", onclick: newApplication }, "New application"),
        h("label", { class: "button", for: "import-files" }, "Import files"), picker,
        h("button", { type: "button", disabled: !rows.length, onclick: () => exportPortfolio(rows) }, "Download portfolio (CSV)"),
        h("button", { type: "button", disabled: !rows.length, onclick: () => backup(records) }, "Back up all (JSON)")),
      portfolioMessages.length ? h("ul", { class: "notice", role: "status" },
        portfolioMessages.map((message) => h("li", { text: message }))) : null);
    portfolioMessages = [];
    if (!rows.length) {
      show(h("div", { class: "empty" },
        h("h2", { text: "No applications yet" }),
        h("p", {}, "Choose ", h("strong", { text: "New application" }), " to start an assessment, or ",
          h("strong", { text: "Import files" }), " to open ", h("code", { text: "aisvs-assessment.yml" }),
          " files from your repositories or a backup made here.")));
      return;
    }
    const columns = [
      ["name", "Application", (s) => s.name],
      ["owner", "Owner", (s) => s.owner],
      ["target_level", "Level", (s) => s.target_level],
      ["coverage", "Coverage", (s) => (s.coverage === null ? -1 : s.coverage)],
      ["verified", "Verified", (s) => s.verified],
      ["gaps", "Gaps", (s) => s.gaps],
      ["failed", "Failed", (s) => s.failed],
      ["accepted_risks", "Accepted risks", (s) => s.accepted_risks],
      ["errors", "To fix", (s) => s.errors],
      ["next_review_date", "Next review", (s) => s.next_review_date],
    ];
    const getter = columns.find((column) => column[0] === portfolioSort.key)[2];
    rows.sort((a, b) => {
      const x = getter(a.summary), y = getter(b.summary);
      const order = typeof x === "number" ? x - y : String(x).localeCompare(String(y));
      return portfolioSort.ascending ? order : -order;
    });
    const head = h("tr", {}, columns.map(([key, label]) => {
      const active = portfolioSort.key === key;
      return h("th", { scope: "col", "aria-sort": active ? (portfolioSort.ascending ? "ascending" : "descending") : null },
        h("button", {
          type: "button", class: "sort",
          onclick: () => {
            portfolioSort = { key, ascending: active ? !portfolioSort.ascending : true };
            route();
          },
        }, label, active ? (portfolioSort.ascending ? " ▲" : " ▼") : ""));
    }), h("th", { scope: "col", text: "Actions" }));
    const body = rows.map(({ record, summary }) => h("tr", {},
      h("th", { scope: "row" }, h("a", { href: `#/app/${record.id}/scorecard`, text: summary.name })),
      h("td", { text: summary.owner }),
      h("td", { text: summary.target_level }),
      h("td", {}, coverageMeter(summary.coverage)),
      h("td", { text: `${summary.verified} of ${summary.applicable}` }),
      h("td", { text: summary.gaps }),
      h("td", { class: summary.failed ? "bad" : null, text: summary.failed }),
      h("td", { class: summary.expired_risks ? "bad" : null,
        text: summary.expired_risks ? `${summary.accepted_risks} (${summary.expired_risks} expired)` : summary.accepted_risks }),
      h("td", { class: summary.errors ? "bad" : null, text: summary.errors }),
      h("td", { class: summary.next_review_date && summary.next_review_date < today() ? "bad" : null,
        text: summary.next_review_date || "Not set" }),
      h("td", {},
        h("a", { class: "button small", href: `#/app/${record.id}/assess` }, "Assess"), " ",
        h("button", { type: "button", class: "small danger", onclick: () => removeApplication(record) },
          "Delete", h("span", { class: "visually-hidden", text: ` ${summary.name}` })))));
    const totals = rows.reduce((sum, { summary }) => ({
      verified: sum.verified + summary.verified, applicable: sum.applicable + summary.applicable,
      failed: sum.failed + summary.failed, errors: sum.errors + summary.errors,
    }), { verified: 0, applicable: 0, failed: 0, errors: 0 });
    show(
      h("div", { class: "cards" },
        statCard("Applications", rows.length),
        statCard("Verified across all", `${totals.verified} of ${totals.applicable}`),
        statCard("Failed requirements", totals.failed),
        statCard("Things to fix", totals.errors)),
      h("div", { class: "table-wrap" },
        h("table", {}, h("caption", { text: "One row for each application. Coverage is verified requirements divided by applicable requirements at the target level." }),
          h("thead", {}, head), h("tbody", {}, body))),
      h("p", { class: "hint" }, "Applications assessed at different target levels are not directly comparable: a higher level has more requirements."));
  }

  function coverageMeter(coverage) {
    if (coverage === null) return h("span", { text: "n/a" });
    return h("span", { class: "meter" },
      h("meter", { min: 0, max: 1, value: coverage, "aria-label": `Coverage ${percent(coverage)}` }),
      " ", percent(coverage));
  }

  const statCard = (label, value) =>
    h("div", { class: "card" }, h("div", { class: "card-value", text: value }), h("div", { class: "card-label", text: label }));

  function newApplication() {
    const id = store.add(Core.newDocument(CATALOG, QUESTIONS, "New application"));
    go(`#/app/${id}/profile`);
    const name = main.querySelector("input");
    if (name) {
      name.focus();
      name.select();
    }
  }

  function removeApplication(record) {
    const name = record.doc.application.name;
    if (window.confirm(`Delete "${name}" from this browser? Download it first if you want to keep it.`)) {
      store.delete(record.id);
      portfolioMessages = [`Deleted ${name}.`];
      route();
    }
  }

  function exportPortfolio(rows) {
    const header = ["Application", "Owner", "AISVS version", "Target level", "In scope", "Applicable", "Verified",
      "Partial", "Failed", "Not assessed", "Gaps", "Coverage", "Accepted risks", "Expired accepted risks",
      "Things to fix", "Warnings", "Next review date"];
    const lines = rows.map(({ summary: s }) => [s.name, s.owner, VERSION, s.target_level, s.in_scope, s.applicable,
      s.verified, s.partial, s.failed, s.not_assessed, s.gaps, s.coverage === null ? "" : s.coverage.toFixed(3),
      s.accepted_risks, s.expired_risks, s.errors, s.warnings, s.next_review_date]);
    download(`aisvs-portfolio-${today()}.csv`, Core.toCsv(header, lines), "text/csv");
  }

  function backup(records) {
    const content = { aisvs_portal_backup: 1, created: new Date().toISOString(), assessments: records.map((r) => r.doc) };
    download(`aisvs-portal-backup-${today()}.json`, JSON.stringify(content, null, 2) + "\n", "application/json");
  }

  // -------------------------------------------------------------------- application

  const TABS = [
    ["profile", "1. Profile"], ["scope", "2. Scope"], ["assess", "3. Assess"],
    ["plan", "4. Plan"], ["scorecard", "Scorecard"], ["export", "Export"],
  ];

  function renderApplication(record, tab) {
    const doc = record.doc;
    document.title = `${doc.application.name} | AISVS Toolkit portal`;
    show(
      h("p", { class: "crumb" }, h("a", { href: "#/", text: "Applications" }), " / ", doc.application.name),
      h("h1", { text: doc.application.name }),
      h("nav", { "aria-label": "Assessment steps" }, h("ul", { class: "tabs" },
        TABS.map(([id, label]) => h("li", {},
          h("a", { href: `#/app/${record.id}/${id}`, "aria-current": id === tab ? "page" : null, text: label }))))));
    const views = { profile: viewProfile, scope: viewScope, assess: viewAssess, plan: viewPlan, scorecard: viewScorecard, export: viewExport };
    (views[tab] || viewProfile)(record);
  }

  function field(label, control, help) {
    const id = uid("f");
    control.id = id;
    const wrapper = h("div", { class: "field" }, h("label", { for: id, text: label }), control);
    if (help) {
      const helpId = id + "-help";
      control.setAttribute("aria-describedby", helpId);
      wrapper.append(h("p", { class: "hint", id: helpId, text: help }));
    }
    return wrapper;
  }

  function textInput(object, key, record, options) {
    const opts = options || {};
    const element = h(opts.multiline ? "textarea" : "input", {
      type: opts.multiline ? null : opts.type || "text", rows: opts.multiline ? opts.rows || 2 : null,
      maxlength: opts.max || 2000, value: object[key] || "",
      oninput: (event) => {
        const value = event.target.value;
        if (value.trim() === "" && !opts.keep) delete object[key];
        else object[key] = value;
        saveSoon(record);
        if (opts.after) opts.after();
      },
    });
    return element;
  }

  function choice(object, key, choices, record, options) {
    const opts = options || {};
    return h("select", {
      onchange: (event) => {
        if (event.target.value === "") delete object[key];
        else object[key] = opts.number ? Number(event.target.value) : event.target.value;
        saveSoon(record);
        if (opts.after) opts.after();
      },
    }, opts.blank !== false && h("option", { value: "", text: opts.blankLabel || "Not set" }),
    choices.map(([value, label]) => h("option", { value, selected: object[key] === value, text: label })));
  }

  // ------------------------------------------------------------------------ profile

  function viewProfile(record) {
    const doc = record.doc;
    const app = doc.application;
    const hint = h("p", { class: "notice", role: "status" });
    const refresh = () => {
      const suggested = Core.suggestedLevel(QUESTIONS, doc.capabilities);
      hint.textContent = `Suggested minimum target level: ${suggested}. ${QUESTIONS.level_note}`;
      hint.classList.toggle("warning", doc.target_level < suggested);
    };
    const same = (list) => list.map((value) => [value, value]);
    show(
      h("h2", { text: "About the application" }),
      h("div", { class: "grid" },
        field("Application name", textInput(app, "name", record, { keep: true, max: 200 })),
        field("Owner", textInput(app, "owner", record, { max: 200 }), "The person or team accountable for it."),
        field("Team", textInput(app, "team", record, { max: 200 })),
        field("Repository", textInput(app, "repository", record, { max: 300 })),
        field("Environment", choice(app, "environment", same(Core.ENVIRONMENTS), record)),
        field("Assessment lead", textInput(app, "assessment_lead", record, { max: 200 })),
        field("AppSec reviewer", textInput(app, "appsec_reviewer", record, { max: 200 })),
        field("Assessment date", textInput(app, "assessment_date", record, { type: "date" })),
        field("Next review date", textInput(app, "next_review_date", record, { type: "date" }))),
      field("Architecture", textInput(app, "architecture", record, { multiline: true, rows: 3 }),
        "A short description: which model, where it runs, what data it sees."),
      h("h2", { text: "What the application does" }),
      h("p", { class: "hint", text: "These answers suggest which chapters to review and a target level. They are AISVS Toolkit guidance, not part of the standard." }),
      h("fieldset", {}, h("legend", { class: "visually-hidden", text: "Capabilities" }),
        QUESTIONS.capabilities.map((capability) => {
          const id = uid("cap");
          return h("div", { class: "check" },
            h("input", { type: "checkbox", id, checked: doc.capabilities[capability.id] === true,
              "aria-describedby": id + "-help",
              onchange: (event) => {
                doc.capabilities[capability.id] = event.target.checked;
                saveSoon(record);
                refresh();
              } }),
            h("label", { for: id, text: capability.question }),
            h("p", { class: "hint", id: id + "-help", text: capability.help }));
        })),
      h("h2", { text: "Target level" }),
      hint,
      field("Target level", choice(doc, "target_level", [[1, "Level 1"], [2, "Level 2"], [3, "Level 3"]], record,
        { blank: false, number: true, after: refresh }),
        "AISVS Level N assumes the rest of the application is verified against OWASP ASVS Level N."),
      nextStep(record, "scope", "Next: confirm scope"));
    refresh();
  }

  const nextStep = (record, tab, label) =>
    h("p", { class: "next" }, h("a", { class: "button primary", href: `#/app/${record.id}/${tab}`, text: label }));

  // -------------------------------------------------------------------------- scope

  function viewScope(record) {
    const doc = record.doc;
    show(
      h("h2", { text: "Which chapters are in scope" }),
      h("p", { class: "lead", text: "Every chapter is in scope unless you take it out and say why. A chapter excluded without a reason still counts." }),
      h("p", { class: "hint", text: "AISVS itself only describes excluding requirements that are outside your organisation's control. The suggestions here are AISVS Toolkit guidance." }));
    const rows = CATALOG.chapters.map((chapter) => {
      const rule = QUESTIONS.chapters[chapter.id];
      const decision = doc.scope[chapter.id] || { in_scope: true };
      const checkId = uid("scope");
      const warning = h("p", { class: "hint bad", role: "status" });
      const justification = h("textarea", {
        rows: 2, maxlength: 1000, value: decision.justification || "",
        "aria-label": `Reason for excluding ${chapter.id}`,
        oninput: (event) => {
          if (!doc.scope[chapter.id]) return;
          if (event.target.value.trim()) doc.scope[chapter.id].justification = event.target.value;
          else delete doc.scope[chapter.id].justification;
          saveSoon(record);
          refresh();
        },
      });
      const refresh = () => {
        const excluded = doc.scope[chapter.id] && doc.scope[chapter.id].in_scope === false;
        justification.disabled = !excluded;
        warning.textContent = excluded && !Core.filled(doc.scope[chapter.id].justification)
          ? "Add a reason. Without one the chapter still counts as in scope." : "";
      };
      const row = h("tr", {},
        h("th", { scope: "row" }, h("label", { for: checkId }, `${chapter.id} `, h("span", { class: "plain", text: chapter.title }))),
        h("td", {}, h("span", { class: "pill", text: Core.suggestion(QUESTIONS, chapter.id, doc.capabilities) }),
          h("p", { class: "hint", text: rule.reason })),
        h("td", {}, h("input", {
          type: "checkbox", id: checkId, checked: decision.in_scope !== false,
          onchange: (event) => {
            if (event.target.checked) delete doc.scope[chapter.id];
            else doc.scope[chapter.id] = { in_scope: false, ...(justification.value.trim() ? { justification: justification.value } : {}) };
            saveSoon(record);
            refresh();
          },
        })),
        h("td", {}, justification, warning));
      refresh();
      return row;
    });
    show(
      h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, ["Chapter", "Suggestion", "In scope", "Reason for excluding"].map((label) => h("th", { scope: "col", text: label })))),
        h("tbody", {}, rows))),
      nextStep(record, "assess", "Next: assess requirements"));
  }

  // ------------------------------------------------------------------------- assess

  const assessFilter = { chapter: "", status: "", level: "", search: "" };

  function viewAssess(record) {
    const doc = record.doc;
    const inScopeChapters = CATALOG.chapters.filter((chapter) => Core.chapterInScope(doc, chapter.id));
    if (!inScopeChapters.some((chapter) => chapter.id === assessFilter.chapter)) {
      assessFilter.chapter = inScopeChapters.length ? inScopeChapters[0].id : "";
    }
    const summaryLine = h("p", { class: "notice", role: "status" });
    const list = h("div", { class: "requirements" });
    const refreshSummary = () => {
      const card = Core.score(CATALOG, doc);
      const o = card.overall;
      summaryLine.textContent =
        `Level ${doc.target_level}: ${o.in_scope} in scope, ${o.counts.verified} verified, ${o.counts.partial} partial, ` +
        `${o.counts.failed} failed, ${o.counts.not_assessed} not assessed, ${o.counts.not_applicable} not applicable. ` +
        `Coverage ${percent(o.coverage)}.`;
    };
    const draw = () => {
      const needle = assessFilter.search.trim().toLowerCase();
      const items = ACTIVE.filter(({ chapter, requirement }) => {
        if (!Core.chapterInScope(doc, chapter.id) || requirement.level > doc.target_level) return false;
        if (assessFilter.chapter !== "all" && chapter.id !== assessFilter.chapter) return false;
        if (assessFilter.level && requirement.level !== Number(assessFilter.level)) return false;
        const entry = Core.result(doc, requirement.id);
        if (assessFilter.status && Core.effectiveStatus(entry) !== assessFilter.status) return false;
        if (!needle) return true;
        return requirement.id.toLowerCase().includes(needle) || requirement.description.toLowerCase().includes(needle);
      });
      list.replaceChildren(
        h("p", { class: "hint", role: "status", text: `${items.length} requirement${items.length === 1 ? "" : "s"} shown.` }),
        ...items.map((item) => requirementCard(record, item, refreshSummary)));
    };
    const select = (key, label, options) => field(label, h("select", {
      onchange: (event) => {
        assessFilter[key] = event.target.value;
        draw();
      },
    }, options.map(([value, text]) => h("option", { value, selected: assessFilter[key] === value, text }))));
    show(
      h("h2", { text: "Assess the requirements" }),
      summaryLine,
      h("div", { class: "filters" },
        select("chapter", "Chapter", [...inScopeChapters.map((chapter) => [chapter.id, `${chapter.id} ${chapter.title}`]), ["all", "All chapters in scope"]]),
        select("status", "Status", [["", "Any status"], ...Core.STATUSES.map((value) => [value, Core.STATUS_LABELS[value]])]),
        select("level", "Level", [["", "Any level"], ...[1, 2, 3].filter((level) => level <= doc.target_level).map((level) => [String(level), `Level ${level}`])]),
        field("Search", h("input", {
          type: "search", value: assessFilter.search, maxlength: 100,
          oninput: (event) => {
            assessFilter.search = event.target.value;
            draw();
          },
        }))),
      list,
      nextStep(record, "plan", "Next: plan the gaps"));
    refreshSummary();
    draw();
  }

  function requirementCard(record, item, changed) {
    const doc = record.doc;
    const { requirement, section } = item;
    const id = requirement.id;
    const entry = () => {
      if (!Object.prototype.hasOwnProperty.call(doc.results, id)) doc.results[id] = { status: "not_assessed" };
      return doc.results[id];
    };
    const current = Core.result(doc, id);
    const working = { ...current };
    const warning = h("p", { class: "hint bad", role: "status" });
    const sync = () => {
      const target = entry();
      for (const key of Core.RESULT_FIELDS) {
        if (working[key] === undefined || working[key] === "") delete target[key];
        else target[key] = working[key];
      }
      target.status = working.status || "not_assessed";
      if (Object.keys(target).length === 1 && target.status === "not_assessed") delete doc.results[id];
      warning.textContent =
        working.status === "verified" && !Core.filled(working.evidence)
          ? "Add evidence. Without it this counts as not assessed."
          : working.status === "not_applicable" && !Core.filled(working.notes)
            ? "Add the reason in the notes. Without it this counts as not assessed."
            : "";
      article.dataset.status = Core.effectiveStatus(target);
      saveSoon(record);
      changed();
    };
    const guidance = DATA.guidance[id];
    const options = { after: sync };
    const article = h("article", { class: "requirement", "data-status": Core.effectiveStatus(current) },
      h("header", {},
        h("h3", {}, `v${VERSION}-${id}`, " ", h("span", { class: "pill", text: `Level ${requirement.level}` })),
        h("p", { class: "hint", text: `${section.id} ${section.title}` })),
      h("blockquote", {}, h("p", { text: requirement.description }),
        h("footer", { text: `OWASP AISVS ${VERSION}` })),
      guidance && h("details", {},
        h("summary", { text: "Guidance from AISVS Toolkit (not part of the standard)" }),
        h("dl", {},
          h("dt", { text: "What to build" }), h("dd", { text: guidance.build }),
          h("dt", { text: "Why it matters" }), h("dd", { text: guidance.why }),
          h("dt", { text: "When it applies" }), h("dd", { text: guidance.applies_when }),
          h("dt", { text: "How to test it" }), h("dd", { text: guidance.test }),
          h("dt", { text: "Evidence to keep" }), h("dd", {}, h("ul", {}, guidance.evidence.map((line) => h("li", { text: line })))),
          guidance.interpretation && [h("dt", { text: "How we read the requirement" }), h("dd", { text: guidance.interpretation })])),
      h("div", { class: "grid" },
        field("Status", choice(working, "status", Core.STATUSES.map((value) => [value, Core.STATUS_LABELS[value]]), record,
          { blank: false, after: sync })),
        field("How it was verified", choice(working, "method", Core.METHODS.map((value) => [value, value]), record, options)),
        field("Owner", textInput(working, "owner", record, { max: 200, after: sync })),
        field("Ticket", textInput(working, "ticket", record, { max: 300, after: sync })),
        field("Review date", textInput(working, "review_date", record, { type: "date", after: sync }))),
      field("Evidence", textInput(working, "evidence", record, { multiline: true, max: 2000, after: sync }),
        "A link or path a reviewer can open: a test, a document, a configuration file."),
      field("Notes", textInput(working, "notes", record, { multiline: true, max: 2000, after: sync })),
      warning);
    if (!working.status) working.status = "not_assessed";
    return article;
  }

  // --------------------------------------------------------------------------- plan

  function viewPlan(record) {
    const doc = record.doc;
    const ids = ACTIVE.map((item) => item.requirement.id);
    const same = (list) => list.map((value) => [value, value]);
    show(
      h("h2", { text: "Remediation plan" }),
      h("p", { class: "lead", text: "What will be done about each failed or partial requirement, by whom and by when." }),
      rowEditor(record, doc.remediation, "remediation item", [
        ["requirement", "Requirement", { list: ids }], ["gap", "Gap", { multiline: true }],
        ["action", "Action", { multiline: true }], ["owner", "Owner"], ["ticket", "Ticket"],
        ["priority", "Priority", { choices: same(Core.PRIORITIES) }], ["due_date", "Due date", { type: "date" }],
        ["state", "State", { choices: same(Core.STATES) }],
      ]),
      h("h2", { text: "Accepted risks" }),
      h("p", { class: "lead", text: "A gap someone with authority has agreed to live with for a limited time. Accepting a risk never changes a status: the requirement still counts as failed or partial." }),
      rowEditor(record, doc.exceptions, "accepted risk", [
        ["id", "ID"], ["requirement", "Requirement", { list: ids }], ["risk", "Risk", { multiline: true }],
        ["compensating_controls", "Compensating controls", { multiline: true }], ["approved_by", "Approved by"],
        ["approved_on", "Approved on", { type: "date" }], ["expires_on", "Expires on", { type: "date" }],
      ]),
      nextStep(record, "scorecard", "Next: see the scorecard"));
  }

  function rowEditor(record, rows, noun, fields) {
    const container = h("div", { class: "rows" });
    const listId = uid("ids");
    const draw = () => {
      container.replaceChildren(
        h("datalist", { id: listId }, fields.some(([, , o]) => o && o.list)
          ? fields.find(([, , o]) => o && o.list)[2].list.map((value) => h("option", { value })) : null),
        ...rows.map((row, index) => h("fieldset", { class: "row" },
          h("legend", { text: `${noun.charAt(0).toUpperCase()}${noun.slice(1)} ${index + 1}` }),
          h("div", { class: "grid" }, fields.map(([key, label, options]) => {
            const opts = options || {};
            if (opts.choices) return field(label, choice(row, key, opts.choices, record));
            const input = textInput(row, key, record, { multiline: opts.multiline, type: opts.type, max: opts.multiline ? 2000 : 300 });
            if (opts.list) input.setAttribute("list", listId);
            return field(label, input);
          })),
          h("button", { type: "button", class: "small danger", onclick: () => {
            rows.splice(index, 1);
            saveNow(record);
            draw();
          } }, `Remove ${noun} ${index + 1}`))),
        h("button", { type: "button", onclick: () => {
          rows.push({});
          saveNow(record);
          draw();
          const added = container.querySelector("fieldset.row:last-of-type input, fieldset.row:last-of-type select");
          if (added) added.focus();
        } }, `Add ${noun}`));
    };
    draw();
    return container;
  }

  // ---------------------------------------------------------------------- scorecard

  function viewScorecard(record) {
    const doc = record.doc;
    const card = Core.score(CATALOG, doc);
    const o = card.overall;
    const list = Core.findings(CATALOG, QUESTIONS, doc, today());
    const tableRow = (label, t) => h("tr", {},
      h("th", { scope: "row", text: label }),
      ...[t.in_scope, t.applicable, t.counts.verified, t.counts.partial, t.counts.failed, t.counts.not_assessed, t.counts.not_applicable]
        .map((value) => h("td", { text: value })),
      h("td", {}, t.in_scope ? coverageMeter(t.coverage) : "Not in scope"));
    const headings = ["", "In scope", "Applicable", "Verified", "Partial", "Failed", "Not assessed", "Not applicable", "Coverage"];
    const table = (caption, rows) => h("div", { class: "table-wrap" }, h("table", {},
      h("caption", { text: caption }),
      h("thead", {}, h("tr", {}, headings.map((label) => label ? h("th", { scope: "col", text: label }) : h("td", {})))),
      h("tbody", {}, rows)));
    show(
      h("h2", { text: `Scorecard: OWASP AISVS ${VERSION}, Level ${doc.target_level}` }),
      h("div", { class: "cards" },
        statCard("Evidence-backed coverage", percent(o.coverage)),
        statCard("Verified", `${o.counts.verified} of ${o.applicable}`),
        statCard("Gaps", o.gaps), statCard("Failed", o.counts.failed)),
      h("p", { class: card.target_demonstrated ? "notice good" : "notice" },
        card.target_demonstrated
          ? `Every applicable Level ${doc.target_level} requirement is verified with evidence.`
          : "Full target-level verification has not been demonstrated."),
      h("p", { class: "hint", text: "Coverage is verified requirements divided by applicable requirements. It is AISVS Toolkit's measure: AISVS defines no score, and coverage is not a statement that the application is secure." }),
      h("h3", { text: "Checks" }),
      list.length
        ? h("ul", { class: "findings" }, list.map((item) => h("li", { class: item.severity },
          h("strong", { text: item.severity === "error" ? "To fix: " : "Warning: " }), item.message)))
        : h("p", { text: "No problems found in the assessment." }),
      h("p", { class: "hint", text: "These are the checks aisvs validate runs on an assessment file. Checks against automated test results need the command line." }),
      table("By chapter", CATALOG.chapters.map((chapter) => tableRow(`${chapter.id} ${chapter.title}`, card.by_chapter[chapter.id]))),
      table("By level", [1, 2, 3].filter((level) => level <= doc.target_level).map((level) => tableRow(`Level ${level}`, card.by_level[level]))),
      h("div", { class: "toolbar no-print" },
        h("button", { type: "button", onclick: () => window.print() }, "Print or save as PDF"),
        h("a", { class: "button", href: `#/app/${record.id}/export`, text: "Export files" })));
  }

  // ------------------------------------------------------------------------- export

  function viewExport(record) {
    const doc = record.doc;
    const name = slug(doc.application.name);
    show(
      h("h2", { text: "Export" }),
      h("p", { class: "lead", text: "Downloads are created in this page. Nothing is sent anywhere." }),
      h("div", { class: "export" },
        h("div", {},
          h("h3", { text: "Assessment file (YAML)" }),
          h("p", {}, "Commit it to the application's repository as ", h("code", { text: "security/aisvs-assessment.yml" }),
            " and check it in CI with ", h("code", { text: "aisvs validate" }), ". It can be imported here again."),
          h("button", { type: "button", class: "primary", onclick: () => {
            saveNow(record);
            download("aisvs-assessment.yml", Core.toYaml(doc, CATALOG), "application/yaml");
          } }, "Download aisvs-assessment.yml")),
        h("div", {},
          h("h3", { text: "Requirements (CSV)" }),
          h("p", { text: "One row for each requirement in scope, with its status and evidence, for a spreadsheet." }),
          h("button", { type: "button", onclick: () =>
            download(`${name}-aisvs-requirements.csv`, Core.toCsv(Core.REQUIREMENT_HEADER, Core.requirementRows(CATALOG, doc)), "text/csv") },
          "Download CSV")),
        h("div", {},
          h("h3", { text: "Assessment (JSON)" }),
          h("p", { text: "The same content as the YAML file, for other tools." }),
          h("button", { type: "button", onclick: () =>
            download(`${name}-aisvs-assessment.json`, JSON.stringify(doc, null, 2) + "\n", "application/json") },
          "Download JSON"))));
  }

  // -------------------------------------------------------------------------- about

  function renderAbout() {
    document.title = "About | AISVS Toolkit portal";
    const link = (href, text) => h("a", { href, rel: "noopener noreferrer", target: "_blank", text });
    show(
      h("h1", { text: "About this portal" }),
      h("h2", { text: "Your data" }),
      h("ul", {},
        h("li", { text: "The portal is one HTML file. It works offline and has no server." }),
        h("li", { text: "It never sends a request. The page's security policy blocks all network access." }),
        h("li", { text: "Assessments are kept in this browser's local storage, under the address this page was opened from. Clearing site data deletes them, so download what you want to keep." }),
        h("li", { text: "Opened as a file from your computer, some browsers (Chrome and Edge among them) keep one storage area for all local files. Another HTML file opened from your disk could then read your assessments. For team use, put the portal on a web address of its own." }),
        h("li", { text: "Local storage is not encrypted. Anyone who can use this browser profile can read it." })),
      h("h2", { text: "What it contains" }),
      h("p", {}, `The requirement text is from OWASP AISVS ${VERSION}, `, "\u00a9 2025-2026 The AISVS Project, licensed under ",
        link("https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0"), ". It is reproduced unchanged from ",
        link(`https://github.com/OWASP/AISVS/tree/v${VERSION}`, `AISVS v${VERSION}`), "."),
      h("p", { text: "The guidance, the applicability questions, the scoring and the checks are written by the AISVS Toolkit project. They are not part of the standard and do not replace it. AISVS Toolkit is an independent community project and is not an OWASP project." }),
      h("p", {}, "The portal's code is licensed under Apache-2.0 and its guidance under CC BY-SA 4.0. It includes js-yaml (MIT licence, \u00a9 2011-2015 Vitaly Puzrin) to read YAML files."),
      h("p", {}, `AISVS Toolkit ${DATA.toolkit_version}. `, link("https://github.com/Kaademos/aisvs-toolkit", "Project page and documentation"), "."));
  }

  window.addEventListener("hashchange", route);
  window.addEventListener("pagehide", flush);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flush();
  });
  route();
})();
