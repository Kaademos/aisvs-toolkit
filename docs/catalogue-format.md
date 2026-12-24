<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Catalogue format

Reference for the files in [`catalog/`](../catalog/). The JSON and YAML files have the
same structure. The CSV file is a flat view of the same requirements.

The format has its own version number, `schema_version`, which is separate from the AISVS
version. It follows [semantic versioning](https://semver.org/): a field is only removed
or changed in meaning in a new major version. See the
[compatibility policy](compatibility.md#file-formats).

## JSON and YAML

Validated by [`catalog/schema/catalog.schema.json`](../catalog/schema/catalog.schema.json).

### Top level

| Field | Type | Description |
| --- | --- | --- |
| `schema_version` | string | Version of this file format, for example `1.0.0` |
| `standard.id` | string | Always `OWASP-AISVS` |
| `standard.name` | string | Full name of the standard |
| `standard.version` | string | AISVS version, for example `1.01` |
| `source.repository` | string | Upstream repository URL |
| `source.tag` | string | Upstream release tag, for example `v1.01` |
| `source.commit` | string | Full commit hash the tag pointed to when the files were copied |
| `source.path` | string | Folder in the upstream repository |
| `license.spdx` | string | Always `CC-BY-SA-4.0` |
| `license.url` | string | Link to the licence |
| `license.copyright` | string | Copyright notice of the upstream release |
| `license.attribution` | string | Attribution text to keep when you share the data |
| `license.changes` | array of strings | What was changed compared with the original |
| `summary` | object | Counts of chapters, sections and requirements |
| `chapters` | array | The chapters, in order: `C1` to `C12`, then `AC` |

### Chapter

| Field | Type | Description |
| --- | --- | --- |
| `id` | string | `C1` to `C12` for core chapters, `AC` for Appendix C |
| `kind` | string | `chapter` (core standard) or `appendix` (AI-assisted secure coding) |
| `title` | string | Chapter title |
| `objective` | string | The chapter's control objective, as written upstream |
| `source_file` | string | Upstream file name, also found in `catalog/sources/` |
| `sections` | array | The sections of the chapter |

### Section

| Field | Type | Description |
| --- | --- | --- |
| `id` | string | For example `C9.1` or `AC.3` |
| `title` | string | Section title |
| `description` | string | The introduction to the section, as written upstream |
| `requirements` | array | The requirements of the section |

### Requirement

| Field | Type | Description |
| --- | --- | --- |
| `id` | string | For example `C9.1.1` or `AC.3.2` |
| `versioned_id` | string | ID with the AISVS version, for example `v1.01-C9.1.1`. Use this in reports and tools |
| `level` | integer or null | `1`, `2` or `3`. `null` only when `status` is `removed` |
| `status` | string | `active` or `removed` |
| `description` | string | The requirement, word for word from AISVS |

### Example

```json
{
  "id": "C9.1.1",
  "versioned_id": "v1.01-C9.1.1",
  "level": 1,
  "status": "active",
  "description": "Verify that per-tool quotas and timeouts (e.g., CPU, memory, disk, egress, and execution time) are enforced by the runtime."
}
```

## CSV

UTF-8, comma-separated, with a header row and `\n` line endings. One row per requirement.

| Column | Description |
| --- | --- |
| `versioned_id` | For example `v1.01-C9.1.1` |
| `id` | For example `C9.1.1` |
| `kind` | `chapter` or `appendix` |
| `chapter_id` | For example `C9` |
| `chapter_title` | Chapter title |
| `section_id` | For example `C9.1` |
| `section_title` | Section title |
| `level` | `1`, `2` or `3`. Empty for removed requirements |
| `status` | `active` or `removed` |
| `description` | The requirement text |

The CSV has no metadata rows. Source and licence information is in
[`catalog/README.md`](../catalog/README.md), [LICENSING.md](../LICENSING.md) and
[NOTICE](../NOTICE).

## Things to be aware of

- **Removed requirements.** When AISVS retires a requirement, its identifier is kept and
  never reused. The catalogue keeps the row with `status: removed` so that numbering
  stays aligned with the standard. In v1.01 this applies to `C10.2.6`. Filter on
  `status == "active"` when counting or assessing.
- **Levels are cumulative.** A Level 2 target includes Level 1 requirements. Filter with
  `level <= target`, not `level == target`.
- **Text may contain Markdown.** A few descriptions include inline Markdown such as
  backticks. The text is not altered.
- **Appendix C identifiers** start with `AC.` and have no `C<number>` prefix, exactly as
  in the standard.
