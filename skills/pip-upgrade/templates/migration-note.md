# Migration Note: `<package-name>`

> Fill in every bracketed field. One of these per package that had a major (or pre-1.0 minor)
> version bump. Delete this instruction block when done.

## Summary

- **Package:** `<package-name>`
- **Old version:** `<old-version>`
- **New version:** `<new-version>`
- **Bump type:** `<patch | minor | major>`
- **Manager:** `<pip | pip-tools | poetry | pdm>`
- **Date:** `<YYYY-MM-DD>`

## Changelog sources consulted

- PyPI release history: `<https://pypi.org/project/<package-name>/#history>`
- Changelog / release notes: `<url>`
- GitHub releases (if applicable): `<url>`

## Breaking changes found

<!-- One bullet per breaking change actually documented upstream. Quote or paraphrase the
     upstream changelog entry; do not invent claims not present in the source. -->

- `<breaking change 1 — what changed upstream, cite the changelog entry>`
- `<breaking change 2>`

If no breaking changes were documented upstream, state that explicitly:

- [ ] No breaking changes found in release notes between `<old-version>` and `<new-version>`.
      Upgrade proceeded on test-suite coverage as the safety net.

## Blast radius in this codebase

- **Symbols/APIs affected that this codebase uses:** `<list, or "none found via grep">`
- **Grep command used:** `<e.g. grep -rn "package_name\." --include="*.py" .>`
- **Files touched as a result:** `<list of files, or "none required">`

## Code changes made

<!-- Concrete description of what was edited to accommodate the upgrade, or "none required". -->

- `<file path>`: `<what changed and why>`
- `<file path>`: `<what changed and why>`

## Test results

- **Command run:** `<e.g. pytest -q>`
- **Result:** `<PASS | FAIL, with summary>`
- **New warnings introduced:** `<e.g. DeprecationWarning: ... | none>`

## Follow-up / known risk

- `<anything deferred, e.g. "extra feature X of this package not exercised by our test suite">`
- `<any pin held back intentionally, with reason>`
