<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Security policy

## Reporting a vulnerability

Please **do not** open a public issue for a security problem.

Report it privately through GitHub:
[Report a vulnerability](https://github.com/Kaademos/aisvs-toolkit/security/advisories/new).

Include as much of the following as you can:

- What the problem is and what an attacker could do with it.
- The file, command or workflow that is affected.
- Steps to reproduce it.

## What to expect

- We aim to acknowledge reports within 5 working days.
- We will keep you informed while we investigate and fix the problem.
- We will credit you in the release notes unless you prefer otherwise.

This is a volunteer-run project, so these are goals rather than guarantees.

## Supported versions

Security fixes are made for the latest release only. Upgrade to the latest release to
receive them. The [compatibility policy](docs/compatibility.md) explains what an upgrade
may change.

## Scope

In scope:

- Code in this repository, including the catalogue build tooling and CI configuration.
- Integrity of the published catalogue, for example a requirement whose text or level
  differs from the pinned AISVS release.

Out of scope:

- The content of AISVS itself. Please raise that with the
  [OWASP AISVS project](https://github.com/OWASP/AISVS).
