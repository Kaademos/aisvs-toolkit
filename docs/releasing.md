<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Releasing

For maintainers. A release is a tag on `main`, a GitHub release that carries the built
files, and the same package on [PyPI](https://pypi.org/project/aisvs-toolkit/).

The commands below use `1.1.0` as the example version. Replace it with yours.

## Before you start

- Decide the version number from the [compatibility policy](compatibility.md): patch,
  minor or major.
- Every change is merged to `develop` and CircleCI is green there.
- You have done the [one-time PyPI setup](#one-time-pypi-setup).

## One-time PyPI setup

PyPI is the public index that `pip` and `pipx` install from. A published file can never
be replaced or uploaded again, even after deleting it, so every release is rehearsed on
TestPyPI first. TestPyPI is a separate copy of PyPI for practice, with its own accounts.

1. **Secure your PyPI account.** Sign in at <https://pypi.org>, open **Account
   settings**, confirm your email address is verified, and switch on **two-factor
   authentication** with an authenticator app or a security key. PyPI does not allow
   uploads without it. Save the recovery codes somewhere safe.
2. **Create a TestPyPI account** at <https://test.pypi.org/account/register/> and
   switch on two-factor authentication there too.
3. **Create an API token on each site.** Open **Account settings**, then **API
   tokens**, then **Add API token**. For the very first upload the project does not
   exist yet, so the scope has to be **Entire account (all projects)**. The token starts
   with `pypi-` and is shown once. Keep it in a password manager, never in the
   repository.
4. **After the first upload, narrow the token.** Delete the account-wide token and
   create a new one with the scope **Project: aisvs-toolkit**. Use that from then on.

PyPI's token-free "trusted publishing" works from GitHub Actions and GitLab CI/CD, but
not from CircleCI, so releases are uploaded by hand with a token.

## 1. Prepare the release on `develop`

1. Set the version in `pyproject.toml` and `src/aisvs_toolkit/__init__.py`, then run
   `uv lock`.
2. Set the same version in the two CI templates adopters copy:
   `starter-kit/.circleci/config.yml` and `starter-kit/.github/workflows/aisvs.yml`. A
   test fails if they differ from the package version.
3. In `CHANGELOG.md`, move the entries under **Unreleased** to a heading for the new
   version with today's date, and update the links at the bottom of the file.
4. Rebuild the generated files and run every check:

   ```bash
   uv run aisvs-guidance build
   uv run aisvs-toolbox build
   uv run aisvs-portal build
   uv run ruff format --check . && uv run ruff check .
   uv run pytest
   uv run aisvs-catalog check && uv run aisvs-guidance check
   uv run aisvs-toolbox check && uv run aisvs-portal check
   npx --yes markdownlint-cli2@0.25.0
   uv run reuse lint
   ```

5. Commit, push `develop` and wait for CircleCI to pass.

## 2. Merge and tag

```bash
git switch main
git pull --ff-only
git merge --no-ff develop -m "chore(release): v1.1.0"
git tag -a v1.1.0 -m "AISVS Toolkit 1.1.0"
git push origin main
git push origin v1.1.0
```

Use `git tag -s` instead of `-a` to sign the tag if you have a signing key set up.

Do not move or delete a tag after it is pushed. Adopters pin to it. If a release is
wrong, publish a new patch release.

## 3. Build the package from the tag

Build from the tag, so the files match it exactly.

```bash
git switch --detach v1.1.0
rm -rf dist
uv build --out-dir dist
uvx twine check --strict dist/aisvs_toolkit-1.1.0*
```

`dist/` now holds two files: `aisvs_toolkit-1.1.0-py3-none-any.whl` and
`aisvs_toolkit-1.1.0.tar.gz`. The folder is ignored by git.

## 4. Publish to PyPI

Rehearse on TestPyPI first. Paste the **TestPyPI** token when the first command waits
for input; nothing is shown as you paste.

```bash
read -rs UV_PUBLISH_TOKEN && export UV_PUBLISH_TOKEN
uv publish --publish-url https://test.pypi.org/legacy/ \
  dist/aisvs_toolkit-1.1.0-py3-none-any.whl dist/aisvs_toolkit-1.1.0.tar.gz
unset UV_PUBLISH_TOKEN
```

Open <https://test.pypi.org/project/aisvs-toolkit/> and check that the description
reads well, the links work and the licence line is right. Then try the uploaded file.
`--no-deps` makes sure only this package comes from TestPyPI:

```bash
pip download --no-deps --index-url https://test.pypi.org/simple/ \
  --dest /tmp/aisvs-rehearsal "aisvs-toolkit==1.1.0"
pipx run --spec /tmp/aisvs-rehearsal/aisvs_toolkit-1.1.0-py3-none-any.whl aisvs --version
```

If anything is wrong, fix it and release a new version number. Do not continue.

When the rehearsal is good, publish for real. Paste the **PyPI** token this time:

```bash
read -rs UV_PUBLISH_TOKEN && export UV_PUBLISH_TOKEN
uv publish dist/aisvs_toolkit-1.1.0-py3-none-any.whl dist/aisvs_toolkit-1.1.0.tar.gz
unset UV_PUBLISH_TOKEN
```

Check it from a fresh install. It can take a minute to appear:

```bash
pipx run --spec "aisvs-toolkit==1.1.0" aisvs --version
```

## 5. Publish the GitHub release

Add the other downloads next to the package and write the checksums:

```bash
cp portal/aisvs-portal-v1.01.html dist/
cp toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx dist/
cp catalog/json/aisvs-v1.01.json catalog/yaml/aisvs-v1.01.yaml catalog/csv/aisvs-v1.01.csv dist/
(cd dist && sha256sum * > SHA256SUMS)
```

With the [GitHub CLI](https://cli.github.com/):

```bash
gh release create v1.1.0 dist/* \
  --verify-tag \
  --title "AISVS Toolkit 1.1.0" \
  --notes-file release-notes.md
git switch develop
```

Write `release-notes.md` from the changelog entry for the version. Or, on the GitHub
website: **Releases**, **Draft a new release**, choose the tag, paste the notes and
attach the files in `dist/`.

Then confirm that:

- the release page shows the files and `SHA256SUMS`;
- the CircleCI badge in the README is green for `main`;
- the PyPI badge in the README shows the new version;
- a copy of the starter kit's CI file runs in a test repository.

## 6. Afterwards

- Add an empty **Unreleased** section to the changelog on `develop` if it is missing.
- Merge `main` back into `develop` if the merge commit is not there:
  `git switch develop && git merge --ff-only main || git merge main`.
