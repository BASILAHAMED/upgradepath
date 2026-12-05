# Dependency Upgrade: `<short-title>`

> Fill in every bracketed field before opening the PR. Delete this instruction block when done.

## Summary

`<One or two sentences: what prompted this upgrade (routine maintenance / vulnerability fix /
unblocking a feature / resolver conflict) and the overall scope.>`

- **Manager:** `<pip | pip-tools | poetry | pdm>`
- **Files changed:** `<requirements.txt / requirements.in / pyproject.toml / poetry.lock / pdm.lock>`

## Packages upgraded

| Package | Old version | New version | Bump type | Changelog reviewed? |
|---|---|---|---|---|
| `<name>` | `<old>` | `<new>` | `<patch/minor/major>` | `<yes/no + link>` |
| `<name>` | `<old>` | `<new>` | `<patch/minor/major>` | `<yes/no + link>` |

## Breaking changes handled

<!-- Summarize each major-bump migration note from templates/migration-note.md here,
     or link to the note files if committed separately. -->

- **`<package>`:** `<one-line summary of the breaking change and how it was addressed>`
- **`<package>`:** `<one-line summary, or "none — minor/patch bump, no action needed">`

## Code changes

- `<file path>`: `<what changed>`
- `<file path>`: `<what changed>`

(If no source code changes were required beyond the dependency manifest/lockfile, state that.)

## Test status

- **Command:** `<e.g. pytest -q>`
- **Result:** `<PASS/FAIL + summary, e.g. "142 passed, 0 failed">`
- **CI status:** `<link to CI run, or "pending">`
- **Manual verification performed:** `<e.g. smoke-tested the affected endpoint locally, or "none beyond automated tests">`

## Lockfile diff review

- [ ] Lockfile regenerated with the scoped command (`--upgrade-package` / `--no-update` /
      `--update-reuse`), not a full unscoped re-resolution.
- [ ] Reviewed the full lockfile diff; every changed transitive pin is explained by the direct
      upgrades above.

## Rollback plan

`<e.g. "Revert this commit; no data migrations or schema changes are involved, so rollback is a
clean git revert followed by reinstalling from the previous lockfile.">`

- **Revert command:** `<git revert <sha>, or specific steps>`
- **Anything not covered by a simple revert:** `<e.g. "none" or describe a stateful side effect>`
