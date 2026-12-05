# Migration Note: `<package-name>`

> Fill in every bracketed field. Delete this instruction block before
> committing. One note per package per major bump; patch/minor batches may
> share a single note covering the whole batch.

## Summary

- **Package:** `<package-name>`
- **Old version:** `<old-version>`
- **New version:** `<new-version>`
- **Bump type:** `patch` / `minor` / `major` (delete the two that don't apply)
- **Date:** `<YYYY-MM-DD>`
- **Upgraded by:** `<human or agent identifier>`

## Why This Upgrade

<One or two sentences: security fix, feature need, blocked by another
upgrade, routine maintenance, etc. Be specific — "routine maintenance" is
fine if true, but don't write "various improvements" as a substitute for
actually knowing why.>

## Changelog Sources Consulted

- `<link to CHANGELOG.md / GitHub Releases / migration guide actually read>`
- `<link to any issue/PR discussing this specific upgrade>`

## Breaking Changes Found

<List every breaking change from the changelog that intersects with this
codebase's actual usage of the package. If none were found after a genuine
review, write exactly: "None found — reviewed changelog between
<old-version> and <new-version>, no breaking changes affect this codebase's
usage." Do not leave this section blank.>

1. `<breaking change 1 — what changed, and why it matters here>`
2. `<breaking change 2>`

## Code Changes Made

<List every file/call-site touched to accommodate the above breaking
changes. Link to the actual diff/PR if available.>

- `<path/to/file.ts>` — `<what changed and why>`
- `<path/to/other-file.ts>` — `<what changed and why>`

## Peer Dependency / engines Impact

- **Peer dependency conflicts encountered:** `<none, or list + resolution>`
- **`engines.node` requirement change:** `<none, or old → new, and whether
  this repo's/CI's Node version satisfies it>`

## Test Results

- **Test suite:** `<pass/fail>` — `<command run, e.g. npm test>`
- **Lint:** `<pass/fail>` — `<command run>`
- **Typecheck:** `<pass/fail>` — `<command run, e.g. tsc --noEmit>`
- **Manual verification performed:** `<describe any manual smoke test done
  beyond automated tests, or "none — automated coverage was sufficient">`

## Lockfile

- **Package manager:** npm / yarn / pnpm
- **Regeneration command used:** `<exact command>`
- **Frozen-install verification:** `<pass/fail>` — `<npm ci / yarn install
  --immutable / pnpm install --frozen-lockfile>`
- **Unexpected transitive version changes:** `<none, or list + justification>`

## Rollback

<How to revert this specific change if it causes problems post-merge, e.g.
"revert commit <sha>, then npm ci against the prior package-lock.json.">
