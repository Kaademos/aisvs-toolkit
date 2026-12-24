<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Releasing

For maintainers. A release is a tag on `main`, with a GitHub release that carries the
built files.

## Before you start

- Decide the version number from the [compatibility policy](compatibility.md): patch,
  minor or major.
- Every change is merged to `develop` and CircleCI is green there.

## 1. Prepare the release on `develop`

1. Set the version in `pyproject.toml` and `src/aisvs_toolkit/__init__.py`, then run
   `uv lock`.
2. Update the pinned version in the places adopters copy from:
   `starter-kit/.circleci/config.yml`, `starter-kit/.github/workflows/aisvs.yml`, and
   the install commands in `README.md`, `docs/cli.md`, `docs/repository-integration.md`
   and `starter-kit/README.md`.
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
git merge --no-ff develop -m "chore(release): v1.0.0"
git tag -a v1.0.0 -m "AISVS Toolkit 1.0.0"
git push origin main
git push origin v1.0.0
```

Use `git tag -s` instead of `-a` to sign the tag if you have a signing key set up.

Do not move or delete a tag after it is pushed. Adopters pin to it. If a release is
wrong, publish a new patch release.

## 3. Build the files for the release

Build from the tag, so the files match it exactly.

```bash
git switch --detach v1.0.0
rm -rf dist
uv build --out-dir dist
cp portal/aisvs-portal-v1.01.html dist/
cp toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx dist/
cp catalog/json/aisvs-v1.01.json catalog/yaml/aisvs-v1.01.yaml catalog/csv/aisvs-v1.01.csv dist/
(cd dist && sha256sum * > SHA256SUMS)
git switch develop
```

`dist/` is ignored by git.

## 4. Publish the GitHub release

With the [GitHub CLI](https://cli.github.com/):

```bash
gh release create v1.0.0 dist/* \
  --verify-tag \
  --title "AISVS Toolkit 1.0.0" \
  --notes-file release-notes.md
```

Write `release-notes.md` from the changelog entry for the version. Or, on the GitHub
website: **Releases**, **Draft a new release**, choose the tag, paste the notes and
attach the files in `dist/`.

## 5. Check the release

```bash
pipx run --spec "git+https://github.com/Kaademos/aisvs-toolkit@v1.0.0" aisvs --version
```

Then confirm that:

- the release page shows the files and `SHA256SUMS`;
- the CircleCI badge in the README is green for `main`;
- a copy of the starter kit's CI file runs in a test repository.

## 6. Afterwards

- Add an empty **Unreleased** section to the changelog on `develop` if it is missing.
- Merge `main` back into `develop` if the merge commit is not there:
  `git switch develop && git merge --ff-only main || git merge main`.
