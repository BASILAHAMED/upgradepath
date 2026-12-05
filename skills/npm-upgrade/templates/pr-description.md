# chore(deps): upgrade `<package-name(s)>`

> Fill in every bracketed field. Delete this instruction block before
> opening the PR. For a multi-package batch, list every package in the table
> below; for a single major-version migration, this PR should cover exactly
> one package.

## Summary

<One or two sentences describing the upgrade and its motivation — e.g.
"Routine patch/minor batch upgrade across N dependencies" or "Major version
migration of <package> from vX to vY to unblock <reason>.">

## Packages Upgraded

| Package | Old Version | New Version | Bump Type | Breaking Changes? |
|---|---|---|---|---|
| `<pkg-1>` | `<old>` | `<new>` | patch/minor/major | yes/no |
| `<pkg-2>` | `<old>` | `<new>` | patch/minor/major | yes/no |

## Breaking Changes Handled

<For every package marked "yes" above, summarize what was breaking and what
was changed in response. Link to the full migration note(s) in
`docs/migrations/` or wherever this repo stores them. If no packages in this
PR had breaking changes, write: "No breaking changes in this batch — all
packages were patch/minor bumps within their existing semver range.">

- `<package-1>`: `<summary>` — see `<link to migration note>`

## Test Status

- [ ] Full test suite passes locally (`<command>`)
- [ ] Full test suite passes in CI
- [ ] Lint passes (`<command>`)
- [ ] Typecheck passes (`<command>`)
- [ ] `npm ci` / `yarn install --immutable` / `pnpm install --frozen-lockfile`
      succeeds against the committed lockfile

## Lockfile Changes

<Confirm the lockfile diff was reviewed and every top-level version change
traces back to an intended upgrade in the table above. Note any unrelated
transitive drift and why it's expected/harmless.>

- **Package manager:** npm / yarn / pnpm
- **Lockfile reviewed:** yes/no
- **Unexpected transitive drift noted:** `<none, or describe>`

## Risk / Rollback Plan

- **Risk level:** low / medium / high
- **Rollback procedure:** `<e.g. "Revert this PR's merge commit, then run
  the package manager's frozen install against the restored lockfile.">`
- **Monitoring after merge:** `<what to watch post-deploy, if anything —
  e.g. error-rate dashboards, specific feature smoke test>`

## Related Links

- `<link to migration note(s) in this repo>`
- `<link to upstream changelog(s)/release(s) consulted>`
- `<link to tracking issue, if any>`
