# Contributing to Piraye

## Local development

Run `uv sync --python 3.12 --locked --all-extras --dev --group lint` from the
repository root to install the project in editable mode. The package source is
in `src/piraye/` and imports use `piraye`. Run the suite with
`uv run --locked pytest tests`. In VS Code, select the project's `.venv`
interpreter if it is not already selected.

## Commit messages

Use `type(scope): description`. The scope is optional. Separate any body and
footer block with blank lines. CI uses git-cliff to warn about invalid headers
and unsupported types.
If you squash a pull request, preserve the Conventional Commit header and any
release footers in the squash commit.

| Type or marker | Changelog section in display order | Automatic bump |
| --- | --- | --- |
| `BREAKING CHANGE:` or `!` | 💥 Breaking Changes | Minor |
| `feat` | ✨ Features | Minor |
| `fix` | 🐛 Bug Fixes | Patch |
| `DEPRECATED:` | ⚠️ Deprecations | Minor |
| `perf` | ⚡ Performance Improvements | Patch |
| `refactor` | ♻️ Code Refactoring | Patch |
| `revert` | ↩️ Reverts | Patch |
| `docs` | 📚 Documentation | Patch |
| `build` | Omitted | None |
| `ci` | Omitted | None |
| `test` | Omitted | None |
| `chore` | Omitted | None |
| `style` | Omitted | None |

Each commit appears once. A breaking footer or `!` takes priority over a
deprecation footer, and a deprecation footer takes priority over the commit
type. This also applies to omitted types. If both footers are present, the
breaking entry includes both descriptions.

Start each footer with a nonempty description. Explain how users should migrate
and, for a deprecation, when removal is planned if known. Maintainers review the
migration guidance. Include a `BREAKING CHANGE:` footer when using `!`.

```text
feat(normalizer)!: change normalization return type

BREAKING CHANGE: normalize() returns a NormalizationResult.
Use result.text to access the normalized text.
```

```text
feat(tokenizer): introduce tokenize_sentences

DEPRECATED: split_sentences() will be removed in version 2.0.0.
Use tokenize_sentences() instead.
```

```text
revert: feat(normalizer): add aggressive normalization

This reverts commit 8fa312bc94e2.

The change caused incorrect normalization of Arabic text.
```

Standard merge commits are ignored by commit lint. The release workflow uses
`chore(release): X.Y.Z` for stable release commits.
GitHub Actions runs the commit checks in the [Lint workflow](.github/workflows/lint.yml).

Run the required Python lint checks locally with `uv run --locked --only-group lint ruff check`.

## Verification

```sh
uv sync --locked --all-extras --dev --group lint
uv run --locked --no-sync pytest --cov --cov-report=term-missing tests
uv run --locked --no-sync mypy
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
```

The suite enforces 90% aggregate branch and statement coverage for Piraye.
The test workflow also checks the wheel and source distribution in separate
core and full environments outside the checkout. The offline probe blocks
network and NLTK data access. Each executable Python documentation block
runs independently against the installed artifact. Put
`<!-- requires-full -->` immediately above blocks that use optional dependencies.

## Releasing

Add optional handwritten notes to [UNRELEASED.md](UNRELEASED.md). The release
preview places these notes before the generated sections. Stable releases put
the complete entry in [CHANGELOG.md](CHANGELOG.md) and reset the notes file.

1. In GitHub Actions, choose **Release → Run workflow** on `main`. Keep
   `dry_run` enabled and review the version and notes in the run summary.
2. To publish that release, dispatch again with `dry_run` disabled. Leave
   `version` blank for the automatic bump. Use explicit `X.Y.Z` for a major
   release or when there are handwritten notes and no commit qualifies for
   an automatic bump.
3. Select `alpha`, `beta` or `rc` to publish a prerelease. Tags are numbered
   per version and channel, for example `1.2.0-rc.1`. Prereleases compare
   against the latest reachable stable tag and carry the handwritten notes
   forward for the next stable release.

The [release workflow](.github/workflows/publish.yml) generates the preview
with git-cliff. Use the GitHub CLI to retrieve published release notes.

```sh
gh release view 2.0.0 --json body --jq .body
```

The workflow builds and smoke-tests the wheel and source distribution before
recording the tag. Stable releases push the changelog commit and tag atomically.
The workflow then creates a GitHub Release and publishes the same verified
distributions to PyPI. If tagging, GitHub release creation or a PyPI upload
fails, rerun the failed jobs from the original run while its artifact is
available. If the workflow reports that `main` advanced before tagging, start
a new release run from the updated branch.

The PyPI Trusted Publisher for `piraye` uses owner `arushadev`, repository
`piraye`, workflow `publish.yml` and environment `pypi`. GitHub rules for
`main` and release tags must permit the workflow's GitHub token to push the
stable release commit and create tags.
[PyPI Trusted Publisher setup](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).
