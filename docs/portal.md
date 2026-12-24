<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Self-service portal

The portal lets you assess an application against OWASP AISVS in a web browser. There
is nothing to install and no account to create. It also lists every application you
have assessed in one table.

It is a single file. It has no server, and it never sends anything anywhere.

![The portal listing three applications with their coverage](images/portal-portfolio.png)

New to this? The [ten-minute walkthrough](walkthrough.md) shows a finished example.

## Set it up for yourself

1. **Download the file.** Open
   [`portal/aisvs-portal-v1.01.html`](../portal/aisvs-portal-v1.01.html) on GitHub and
   choose **Download raw file** (the arrow button above the file).
2. **Open it.** Double-click the downloaded file. It opens in your default browser. If
   your computer asks which program to use, choose your browser.
3. **Check it worked.** You should see the heading **Applications** and a green line
   saying "Everything stays in this browser. Nothing is uploaded."
4. **Keep the file where you will find it again**, for example in your Documents
   folder, and add a bookmark. Open it from the same place each time: your work is tied
   to where the file is opened from.

That is all. You can now disconnect from the internet and it still works.

If you have the command line tool, `aisvs portal --output aisvs-portal.html` writes the
same file.

## Assess an application

Choose **New application**, then work through the tabs from left to right.

| Tab | What you do |
| --- | --- |
| **1. Profile** | Name the application and its owner. Answer ten yes/no questions about what it does. The portal suggests a target level. You choose the level |
| **2. Scope** | Every chapter counts unless you take it out and give a reason |
| **3. Assess** | For each requirement, read the OWASP text, open the guidance if you need it, and record a status with evidence. Use the filters to work one chapter at a time |
| **4. Plan** | Record what will be done about gaps, and any risk someone has accepted |
| **Scorecard** | Your coverage overall, by chapter and by level, plus a list of things to fix |
| **Export** | Download the assessment as a file |

Your work is saved in the browser as you type. There is no save button.

The rules are the same as everywhere else in AISVS Toolkit:

- **Verified** needs evidence. Without it the requirement counts as not assessed.
- **Not applicable** needs a reason in the notes. Without it the requirement counts as
  not assessed.
- A chapter excluded without a reason still counts.
- An accepted risk never changes a status.
- The score is **evidence-backed coverage**: verified requirements divided by
  applicable requirements. AISVS itself defines no score. Coverage does not mean the
  application is secure.

## See all your applications

The first page lists every application held in this browser with its target level,
coverage, gaps, failed requirements, accepted risks, things to fix and next review
date. Select a column heading to sort.

To bring in assessments that teams keep in their repositories, choose **Import files**
and select each team's `aisvs-assessment.yml`. You can select several at once.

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

## Set it up for a team

The portal has no accounts and no shared database. Each person's answers stay in their
own browser. "Setting it up for a team" therefore means two things: giving everyone the
same page to open, and agreeing where finished assessments are kept.

### Step 1: Put the page somewhere everyone can open it

Any place that can serve one file will do. The file holds no data of yours, so nothing
confidential is published by hosting it.

| Option | Good when | How |
| --- | --- | --- |
| **GitHub Pages** | You have a GitHub account and are happy for the empty page to be reachable from the internet | [Steps below](#host-it-on-github-pages) |
| **An internal web server or intranet** | You already have one | Copy the file to the server, for example as `aisvs/index.html`. No server-side software or database is needed |
| **Any static file hosting** | You use a cloud provider | Upload the file to a storage bucket or static site service with website hosting switched on |
| **A shared drive** | Nothing else is available | Everyone copies the file to their own computer and opens it from there. See the [warning about local files](#where-your-data-is-kept) |

Give the page **an address of its own**: its own subdomain, or a site that serves
nothing else you do not control. Browsers keep the portal's data per site address, and
any other page on the same address can read it.

### Host it on GitHub Pages

1. Create a new repository on GitHub, for example `aisvs-portal`. On the free plan it
   must be public for GitHub Pages to work.
2. Download `aisvs-portal-v1.01.html` and rename your copy to `index.html`.
3. In the new repository choose **Add file**, then **Upload files**, add `index.html`
   and commit it to the `main` branch.
4. Open the repository's **Settings**, then **Pages**.
5. Under **Build and deployment**, set **Source** to **Deploy from a branch**. Choose
   the `main` branch and the `/ (root)` folder, then **Save**.
6. Wait a minute or two and reload the Pages settings. It shows the address, which
   looks like `https://your-account.github.io/aisvs-portal/`.
7. Open that address and check that the **Applications** page appears. Share the
   address with your team.

Good to know about GitHub Pages:

- The page is public unless your organisation has a plan with private Pages. Only the
  empty portal is public. Nobody's assessments are on GitHub: they are in each person's
  browser.
- Every Pages site of one account shares the address `your-account.github.io`. Use an
  account or organisation whose other Pages sites you trust, or set a
  [custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site)
  for the portal.
- GitHub Pages publishes with GitHub Actions behind the scenes, so Actions must be
  allowed for that repository.

### Step 2: Agree where finished assessments live

Because nothing is shared automatically, pick one place for the real record:

- **Recommended: each application's repository.** The team exports
  `aisvs-assessment.yml`, commits it as `security/aisvs-assessment.yml` and reviews
  changes like any other change. See [repository integration](repository-integration.md).
- **Or a shared folder**, with one exported file per application.

Two people cannot edit the same assessment at the same time. Whoever is working on it
imports the latest file first and exports it again when done.

### Step 3: Give one person the whole picture

Whoever needs the overview, such as a security lead, opens the portal, chooses **Import
files** and selects every team's `aisvs-assessment.yml` at once. The first page then
shows all applications in one table. Repeat whenever an update is wanted: importing a
file for an application that is already listed adds a second entry, so delete the old
one first.

### Updating to a new version

Replace the file at the same address with the new one. Existing work stays: it is kept
by the browser under the address, not inside the file. Ask people to download a backup
first with **Back up all (JSON)** to be safe.

## Where your data is kept

- **In your browser's local storage**, under the address the page was opened from. The
  same address in another browser, or another address in the same browser, starts
  empty.
- **Nowhere else.** The page has a security policy that blocks every network request,
  so it cannot send data even if something went wrong in the code.
- **Until you clear it.** Clearing site data or browsing history deletes your
  assessments. Private browsing windows forget them when closed. Download a backup or
  the YAML file for anything you want to keep.
- **Not encrypted.** Anyone who can use your browser profile can read it. Do not paste
  secrets into evidence or notes: link to where the evidence lives.

> [!WARNING]
> **Opening the portal as a file from your computer.** Browsers differ in how they keep
> data for local files. In Chrome, and browsers built on it such as Edge, every local
> file shares one storage area. Any other web page file you open from your disk could
> read your assessments, and two copies of the portal in different folders show the
> same data. This is fine for trying the portal out. For regular or team use, open it
> from a web address of its own, as described above.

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
- The storage behaviour for local files described above was tested in Chromium: two
  copies opened from different folders shared one storage area.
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

The portal screenshots in `docs/images/` are taken by `tests/portal/screenshots.js`,
run the same way as the browser test below. Retake them when the portal's appearance
changes. The terminal picture is drawn by `tests/portal/terminal_screenshot.js` from the
recorded session in `docs/images/terminal-quickstart.txt`.

The browser test needs Chromium. The simplest way is the Playwright container:

```bash
docker run --rm -v "$PWD:/repo" -w /repo mcr.microsoft.com/playwright:v1.66.1-noble \
  bash -c "npm install --no-save --ignore-scripts playwright@1.66.1 && node tests/portal/e2e.js"
```

The only third-party code in the portal is [js-yaml](https://github.com/nodeca/js-yaml)
4.3.3, used to read YAML. It is copied unchanged from the npm package, and the build
fails if the file does not match its recorded checksum.
