<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Portal

[`aisvs-portal-v1.01.html`](aisvs-portal-v1.01.html) is the self-service portal for
OWASP AISVS 1.01: one HTML file that runs an assessment in your browser and shows all
your applications side by side.

1. Download the file. On GitHub, open it and choose **Download raw file**.
2. Open it in a browser. It needs no installation, no server and no internet.

Nothing you enter is uploaded. See the [portal guide](../docs/portal.md) for how to use
it and what happens to your data.

The file is generated. Do not edit it: change the files in
`src/aisvs_toolkit/portal/assets/` and run `uv run aisvs-portal build`.

It contains the AISVS 1.01 requirement text (CC BY-SA 4.0, © The AISVS Project), our
guidance (CC BY-SA 4.0), the portal code (Apache-2.0) and
[js-yaml](https://github.com/nodeca/js-yaml) 4.3.3 (MIT). See
[LICENSING.md](../LICENSING.md).
