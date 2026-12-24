<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Self-service portal

The portal lets a team assess an application against OWASP AISVS in a browser, with no
installation and no account. It also shows every application you have assessed in one
table, so a security team can see the whole portfolio.

It is one HTML file. It has no server, and it never sends anything anywhere.

## Open it

Pick one:

- **Download it.** Get
  [`portal/aisvs-portal-v1.01.html`](../portal/aisvs-portal-v1.01.html) (on GitHub:
  open the file, then **Download raw file**) and open it in a browser.
- **Create it with the command line tool.**

  ```bash
  aisvs portal --output aisvs-portal.html
  ```

- **Host it for your organisation.** Put the file on any internal web server or file
  share. Read [where your data is kept](#where-your-data-is-kept) first: each person's
  answers stay in their own browser, not on the server.

It works in current versions of Chrome, Edge, Firefox and Safari.

## Assess an application

Choose **New application**, then work through the tabs.

| Step | What you do |
| --- | --- |
| 1. Profile | Name the application and its owner. Answer ten yes/no questions about what it does. The portal suggests a target level; you choose the level |
| 2. Scope | Every chapter is in scope unless you take it out and give a reason |
| 3. Assess | For each requirement, read the OWASP text, open the guidance if you need it, and record a status with evidence |
| 4. Plan | Record what will be done about gaps, and any risk someone has accepted |
| Scorecard | Coverage overall, by chapter and by level, plus a list of things to fix |
| Export | Download the assessment |

Your work is saved in the browser as you type.

The rules are the same as everywhere else in AISVS Toolkit:

- **Verified** needs evidence. Without it the requirement counts as not assessed.
- **Not applicable** needs a reason in the notes. Without it the requirement counts as
  not assessed.
- A chapter excluded without a reason still counts as in scope.
- An accepted risk never changes a status.
- The score is **evidence-backed coverage**: verified requirements divided by
  applicable requirements. AISVS itself defines no score. Coverage does not mean the
  application is secure.

## See all your applications

The first page lists every application held in this browser with its target level,
coverage, gaps, failed requirements, accepted risks, things to fix and next review
date. Select a column heading to sort.

To build a portfolio from assessments kept in repositories, choose **Import files** and
select the `aisvs-assessment.yml` file from each one. You can select several at once.

**Download portfolio (CSV)** gives the table as a spreadsheet file.

Applications assessed at different target levels are not directly comparable: a higher
level has more requirements.

## Move work in and out

| You want to | Do this |
| --- | --- |
| Keep the assessment in your repository | **Export**, then **Download aisvs-assessment.yml**. Commit it as `security/aisvs-assessment.yml` and check it with [`aisvs validate`](cli.md#aisvs-validate) |
| Open an assessment from a repository | **Import files** and choose its `aisvs-assessment.yml` |
| Move everything to another browser or computer | **Back up all (JSON)**, then **Import files** on the other side |
| Give results to someone without the portal | **Export** the requirements as CSV, or print the scorecard to PDF |

The portal reads and writes the same [assessment file](assessment-file.md) as the
workbook and the command line tool. The [application profile](repository-integration.md)
is not created by the portal: use `aisvs init` for that.

On import the portal keeps only the fields it knows. It tells you about anything it
dropped, such as results for IDs that are not requirements.

## Where your data is kept

- **In your browser's local storage**, for this copy of the file only. Opening a
  second copy from a different folder or address starts empty.
- **Nowhere else.** The page has a security policy that blocks every network request,
  so it cannot send data even if something went wrong in the code.
- **Until you clear it.** Clearing site data or browsing history deletes your
  assessments. Private browsing windows forget them when closed. Download a backup or
  the YAML file for anything you want to keep.
- **Not encrypted.** Anyone who can use your browser profile can read it. Do not paste
  secrets into evidence or notes: link to where the evidence lives.

There are no accounts, so two people cannot edit the same assessment at once. To work
together, keep the YAML file in the application's repository and review changes there.

## What the portal does not do

- It does not run tests or read automated test results. Use
  [`aisvs validate --evidence`](cli.md#automated-and-reviewed-evidence) in CI.
- It does not create the application profile, the Excel workbook or issue drafts.
- It does not decide whether a requirement is met. A person does, from the evidence.
- It holds one AISVS version. A file for another version is refused with a message.

## How it was checked

- The scoring and the checks are written twice, in Python and in JavaScript. Automated
  tests run both on the same assessments and require identical results, including the
  wording of every finding.
- A file exported by the portal is loaded by the Python tools in the tests and must
  give the same results.
- A browser test creates an assessment, exports it, imports files and confirms that the
  page cannot reach the network, that injected script does not run, and that text from
  a hostile file is shown as text.
- These browser checks use Chromium. Firefox and Safari have not been tested by this
  project. Please [report problems](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose).

## For maintainers

The portal is built from `src/aisvs_toolkit/portal/assets/` together with the
catalogue, the guidance and the questionnaire.

```bash
uv run aisvs-portal build    # write portal/aisvs-portal-v1.01.html
uv run aisvs-portal check    # fail if that file is out of date
uv run pytest tests/test_portal.py
```

The browser test needs Chromium. The simplest way is the Playwright container:

```bash
docker run --rm -v "$PWD:/repo" -w /repo mcr.microsoft.com/playwright:v1.66.1-noble \
  bash -c "npm install --no-save --ignore-scripts playwright@1.66.1 && node tests/portal/e2e.js"
```

The only third-party code in the portal is [js-yaml](https://github.com/nodeca/js-yaml)
4.3.3, used to read YAML. It is copied unchanged from the npm package, and the build
fails if the file does not match its recorded checksum.
