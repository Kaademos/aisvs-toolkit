## What does this change?

<!-- A short description of the change and why it is needed. -->

## Related issue

<!-- For example: Closes #123 -->

## Checklist

- [ ] The title follows [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)
- [ ] `uv run ruff format --check .`, `uv run ruff check .` and `uv run pytest` pass
- [ ] `uv run aisvs-catalog check`, `uv run aisvs-guidance check`, `uv run aisvs-toolbox check` and `uv run reuse lint` pass
- [ ] New files state their licence (SPDX header or `REUSE.toml`)
- [ ] Documentation and the `Unreleased` section of `CHANGELOG.md` are updated, if needed
- [ ] No file in `catalog/sources/` was edited, and generated catalogue files were not
      edited by hand
- [ ] Any guidance I wrote is clearly separate from official AISVS requirement text
