<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Contributing to AISVS Toolkit

Thank you for helping. This guide explains how to set up the project, what we expect in
a change, and how changes are reviewed.

By taking part you agree to follow the [code of conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- Report a problem or suggest an idea through
  [GitHub Issues](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose).
- Improve the documentation.
- Work on an item from the [roadmap](ROADMAP.md).

If you find a mistake in the wording of a requirement, the fix belongs in the
[OWASP AISVS project](https://github.com/OWASP/AISVS). This toolkit copies requirement
text exactly and never edits it.

For security problems, follow the [security policy](SECURITY.md) instead of opening an
issue.

## Set up your environment

You need [Git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/). uv installs
the right Python version and all dependencies for you.

```bash
git clone https://github.com/Kaademos/aisvs-toolkit.git
cd aisvs-toolkit
uv sync
```

## Check your change

Run these before you open a pull request. CI runs the same checks on
[CircleCI](https://circleci.com/); the configuration is in
[`.circleci/config.yml`](.circleci/config.yml).

GitHub Actions is turned off for this repository, so do not add workflows under
`.github/workflows/`. The workflow in [`starter-kit/`](starter-kit/README.md) is a
template for adopters who use GitHub Actions in their own repositories.

```bash
uv run ruff format .          # format the code
uv run ruff check .           # lint
uv run pytest                 # run the tests
uv run aisvs-catalog check    # confirm the catalogue files are up to date
uv run aisvs-guidance check   # confirm guidance is complete and its pages are up to date
uv run aisvs-toolbox check    # confirm the workbooks are up to date
uv run aisvs-portal check     # confirm the portal file is up to date
uv run reuse lint             # confirm every file states its licence
npx --yes markdownlint-cli2   # lint the Markdown (needs Node.js)
```

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Released, stable state. Every release is a tag on `main` |
| `develop` | Integration branch for the next release |
| `feat/...`, `fix/...`, `docs/...` | Short-lived branches for one change, opened against `develop` |

A change to a file format, a command, an option or an exit code must follow the
[compatibility policy](docs/compatibility.md). The release steps are in
[releasing](docs/releasing.md).

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):

```text
<type>(<optional scope>): <short summary in the imperative>

<optional body explaining what and why>
```

Common types: `feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci`, `chore`.
Common scopes: `catalog`, `toolbox`, `assessment`, `guidance`, `profiles`, `starter`,
`cli`, `docs`, `ci`.

Examples:

```text
feat(catalog): add AISVS v1.02 requirements catalogue
fix(catalog): reject requirement rows without a level
docs: explain how to filter the CSV by level
```

## Pull requests

- Keep each pull request to one topic.
- Add or update tests for code changes.
- Update the documentation and the `Unreleased` section of the
  [changelog](CHANGELOG.md) when behaviour or content changes.
- Fill in the pull request template.

## Rules for AISVS content

These rules protect the accuracy of the catalogue and keep us within the AISVS licence.

1. **Never edit files in `catalog/sources/`.** They are exact copies of the upstream
   standard and are checked against recorded checksums.
2. **Never edit generated files by hand.** For `catalog/json`, `catalog/yaml` and
   `catalog/csv`, change the generator and run `uv run aisvs-catalog build`. For the
   `.xlsx` workbooks, change `src/aisvs_toolkit/toolbox/` (or the example assessment
   file) and run `uv run aisvs-toolbox build`. For the `.md` pages and `guidance.json`
   under `guidance/`, and the `.md` pages under `profiles/architectures/`, change the
   `.yaml` file and run `uv run aisvs-guidance build`. For `portal/*.html`, change the
   files in `src/aisvs_toolkit/portal/assets/` and run `uv run aisvs-portal build`.
   The portal also embeds the catalogue, guidance and questionnaire, so rebuild it
   after changing any of those.
3. **Keep our guidance separate from OWASP's text.** Anything we write (interpretation,
   implementation advice, test ideas) must be clearly labelled as toolkit guidance.
4. **Always use versioned identifiers** such as `v1.01-C9.1.1` in documentation and data.

See [maintaining the catalogue](docs/maintaining-the-catalogue.md) for the full process.

## Writing guidance

The [developer guidance](docs/developer-guidance.md) lives in `guidance/v1.01/`, one
YAML file per chapter. Each requirement has five fields: `build`, `why`,
`applies_when`, `test` and `evidence`.

- **Write for a developer who is not a security specialist.** Short sentences, plain
  words, direct instructions ("Reject input over the limit").
- **Do not copy the requirement.** Say how to meet it.
- **Do not add obligations.** Guidance helps with the requirement as written. It must
  not ask for more than the requirement does.
- **Stay vendor-neutral.** Name open standards and formats where they help. Do not name
  commercial products.
- **Make `test` something a person can do**, with the result they should expect.
- **Do not let a missing prerequisite make a requirement "not applicable".** If a team
  has not built something the requirement depends on, the requirement is unmet.
  `applies_when` describes the application, not the team's progress.
- **Say when you are interpreting.** If the requirement wording can be read in more
  than one way, add an `interpretation` field that says how the guidance reads it.
- **Check protocol details against the specification**, and name the revision you
  checked, as the MCP chapter does.

- **Make `evidence` concrete**: two or three artefacts a reviewer could open.
- **Be accurate.** If you are not sure what a requirement means, say so in the pull
  request so a reviewer can check.

Each chapter file has a `review` block. It stays `status: draft` until a security
practitioner has reviewed the whole chapter. To record a review, set
`status: reviewed` and add `reviewed_by` and `reviewed_on`. See
[how the guidance is written and reviewed](docs/developer-guidance.md#how-the-guidance-is-written-and-reviewed).

Length limits are in the
[schema](src/aisvs_toolkit/guidance/guidance.schema.json). After editing, run:

```bash
uv run aisvs-guidance build   # regenerate the pages and guidance.json
uv run aisvs-toolbox build    # regenerate the workbooks
```

## Licensing of contributions

Your contribution is licensed under the licence that applies to the files you change:

- **Software** (code, tests, CI configuration):
  [Apache License 2.0](LICENSES/Apache-2.0.txt).
- **Content** (documentation, guidance, catalogue data, workbooks):
  [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).
- **Starter kit templates** (`starter-kit/`, apart from its README):
  [CC0 1.0](LICENSES/CC0-1.0.txt). By contributing to them you waive your rights in
  that contribution, so adopters can copy the templates with no attribution. Do not add
  a licence header to these files; they are declared in `REUSE.toml`.

Every file must state its licence. For a new file, add the matching header at the top.

<!-- REUSE-IgnoreStart -->

Software, using the comment style of the language:

```python
# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0
```

Markdown documentation:

```markdown
<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->
```

You can let the tool write the header for you:

```bash
uv run reuse annotate --copyright "AISVS Toolkit contributors" --year 2026 \
  --license Apache-2.0 path/to/new_file.py
```

Files that cannot hold a comment (JSON, CSV, spreadsheets) are declared in
[`REUSE.toml`](REUSE.toml) instead. Content that includes AISVS text must also credit
The AISVS Project there.

If you bring in material from somewhere else, say so in the pull request and include its
licence. We can only accept material whose licence allows it.

<!-- REUSE-IgnoreEnd -->

[LICENSING.md](LICENSING.md) explains the licensing model in full.
