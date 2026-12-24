<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Maintaining the catalogue

For maintainers and contributors. This page explains how the catalogue is produced and
how to add a new AISVS release.

## How it works

```text
OWASP/AISVS release tag
        │  aisvs-catalog fetch     (copies files, records commit and checksums)
        ▼
catalog/sources/v<version>/        (exact upstream Markdown + SOURCE.json)
        │  aisvs-catalog build     (verifies checksums, parses, renders)
        ▼
catalog/json, catalog/yaml, catalog/csv
        │  aisvs-catalog check     (run by CircleCI: fails if out of date)
        ▼
committed, reviewed, released
```

Design choices:

- **Pinned.** `SOURCE.json` records the upstream tag, the commit it pointed to, the
  upstream copyright notice, and a SHA-256 checksum for every file. `build` refuses to
  run if any file differs.
- **Offline and repeatable.** The upstream Markdown is stored in this repository, so the
  build needs no network access and always gives the same output.
- **Strict.** The parser stops with an error if a requirement row does not look as
  expected. An upstream format change can never silently drop or alter a requirement.
- **Generated.** The JSON, YAML and CSV files are never edited by hand.

## Commands

Run from the repository root after `uv sync`.

| Command | What it does |
| --- | --- |
| `uv run aisvs-catalog check` | Confirms the committed files match the vendored sources |
| `uv run aisvs-catalog build` | Regenerates JSON, YAML and CSV |
| `uv run aisvs-catalog fetch` | Downloads the pinned release again and rewrites `catalog/sources/` |
| `uv run aisvs-catalog --version 1.02 fetch` | Vendors a different AISVS release |

`--version` selects the AISVS release and defaults to `1.01`. It must come before the
subcommand.

## Add a new AISVS release

Only add **released** versions. Development folders upstream (such as `1.02-dev`) change
without notice and must not be published as a catalogue.

1. Confirm the release on the
   [AISVS repository](https://github.com/OWASP/AISVS): there should be a release tag
   (for example `v1.02`) and a matching folder.
2. Vendor it:

   ```bash
   uv run aisvs-catalog --version 1.02 fetch
   ```

3. Build it:

   ```bash
   uv run aisvs-catalog --version 1.02 build
   ```

   If the parser reports an error, upstream changed its layout. Update the parser in
   `src/aisvs_toolkit/catalog/parser.py` and add a test. Do not edit the vendored files.
4. Review the result. Compare the counts with the upstream chapters and spot-check a few
   requirements against the official PDF.
5. Add tests for the new version in `tests/test_catalog.py`, and add a
   `aisvs-catalog --version 1.02 check` step to `.circleci/config.yml`.
6. Add a rule for any new chapter to `profiles/applicability.yaml`, then build the
   workbook for the new version with `uv run aisvs-toolbox --version 1.02 build`.
7. Add the new `catalog/sources/v<version>/` paths to `REUSE.toml`, using the copyright
   notice recorded in the new `SOURCE.json`, and run `uv run reuse lint`.
8. Update `catalog/README.md`, `NOTICE`, `LICENSING.md`, the README and the changelog.

Existing catalogue files for older versions stay as they are. Teams that pinned
`v1.01` identifiers must be able to keep using them.

## If an upstream tag moves

`fetch` compares the tag's commit with the one in `SOURCE.json` and stops if they
differ. Do not override this without checking with the AISVS maintainers why the tag
changed. To accept a new commit deliberately, pass it explicitly:

```bash
uv run aisvs-catalog --version 1.01 fetch --commit <new-commit-hash>
```

## Changing the file format

The [compatibility policy](compatibility.md#file-formats) applies.

- Adding an optional field: raise the minor part of `SCHEMA_VERSION` in
  `src/aisvs_toolkit/catalog/model.py` and of the `catalog` entry in
  `src/aisvs_toolkit/formats.py`, and update the schema and
  [catalogue format](catalogue-format.md). This needs a minor release of the toolkit.
- Removing or renaming a field, or changing its meaning: raise the major part and
  describe the migration in the changelog. This needs a major release of the toolkit.
