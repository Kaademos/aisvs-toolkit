<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Starter kit for your repository

Files to copy into the repository of an AI application, so that its AISVS status lives
next to the code and is checked on every change.

| File | Purpose |
| --- | --- |
| [`security/aisvs-profile.yml`](security/aisvs-profile.yml) | What the application is, its AI capabilities and its target level |
| [`security/aisvs-assessment.yml`](security/aisvs-assessment.yml) | The result and evidence for each requirement |
| [`.circleci/config.yml`](.circleci/config.yml) | CircleCI job that runs `aisvs validate` |
| [`.github/workflows/aisvs.yml`](.github/workflows/aisvs.yml) | GitHub Actions workflow that runs `aisvs validate` |
| [`.github/ISSUE_TEMPLATE/aisvs-requirement.yml`](.github/ISSUE_TEMPLATE/aisvs-requirement.yml) | Issue form for a requirement that is failed or partial |
| [`.github/pull_request_template.md`](.github/pull_request_template.md) | Pull request checklist for changes to AI features |

## Set it up

1. **Copy the files** you want into your repository, keeping the folder names. You can
   create the two `security/` files with [`aisvs init`](../docs/cli.md#aisvs-init)
   instead of copying them. Use one
   CI file, not both. If you already have a CI configuration or a pull request
   template, merge the contents into yours.
2. **Fill in `security/aisvs-profile.yml`.** Change the name and owner, choose the
   target level and answer the ten capability questions.
3. **Make `security/aisvs-assessment.yml` match.** Its name, target level and
   capabilities must be the same as in the profile.
4. **Check the toolkit version.** The CI file installs release `v1.0.0`. To upgrade
   later, change that one value. For the strongest guarantee, use the commit SHA of the
   release instead of the tag, because a tag can be moved:

   ```bash
   git ls-remote https://github.com/Kaademos/aisvs-toolkit "v1.0.0^{}"
   ```

5. **Commit and open a pull request.** The check should pass with nothing assessed yet.
6. **Start assessing.** Record results in the assessment file as you go. The
   [developer guidance](../docs/developer-guidance.md) explains each requirement.

The full walkthrough, including what the check looks for and how to create issues from
an assessment, is in the [repository integration guide](../docs/repository-integration.md).

## Good to know

- The check verifies that the files are consistent and backed by evidence. It does not
  set a pass mark for coverage, and it does not decide whether your application is
  secure.
- The CI templates install AISVS Toolkit straight from GitHub. There is no package on
  PyPI.
- The CircleCI template's steps were run in the same container image it uses, and they
  pass. The GitHub Actions workflow passes `actionlint` but has not been run on GitHub
  by this project, which uses CircleCI. Please report problems.
- The templates install a fixed release, so the check does not change until you change
  the version. The [compatibility policy](../docs/compatibility.md) says what an
  upgrade may and may not change.
- **Copy these files freely.** The templates are dedicated to the public domain under
  [CC0 1.0](../LICENSES/CC0-1.0.txt). You owe no attribution and need not keep any
  notice. Your own assessment content stays yours. See
  [licensing](../LICENSING.md#using-the-starter-kit-templates-cc0-10).
