# Breaking-Change Detection for npm Packages

How to find out what actually changed in a dependency's new major version
*before* you touch `package.json`, and how to estimate how much of your own
codebase it will affect. This is deliberately generic/procedural — it does
not assert specific breaking changes for any real package's version history,
because those claims go stale the moment a new release ships. Apply the
method fresh, every time.

## 1. Where to find the changelog

Check these sources, in order of reliability, and stop once you have a
complete picture between your current version and the target:

1. **The package's own `CHANGELOG.md` / `HISTORY.md`.** If installed locally,
   it's at `node_modules/<pkg>/CHANGELOG.md`. It is also usually in the
   package's GitHub repo root.
2. **GitHub Releases page.** `https://github.com/<org>/<repo>/releases` —
   often more detailed than CHANGELOG.md, with migration notes and linked
   PRs. Find the repo URL with `npm view <pkg> repository.url`.
3. **A dedicated migration guide.** Frameworks and larger libraries
   (bundlers, test runners, UI frameworks, linters) frequently publish a
   standalone upgrade guide (commonly linked from the release notes or the
   project docs site, e.g. `upgrading-to-vN` pages). Search
   `"<package> vN migration guide"` if the changelog references one but
   doesn't inline it.
3. **npm registry metadata.** `npm view <pkg>` shows `repository`,
   `homepage`, and `deprecated` fields. `npm info <pkg> time --json` gives
   publish dates per version, useful for judging how mature/battle-tested a
   new major is before adopting it.
4. **`npm diff`.** `npm diff --diff=<pkg>@<old> --diff=<pkg>@<new>` shows the
   literal file-level diff between two published versions of a package when
   you need to verify a claim the changelog made (or didn't make).

If none of these exist or the changelog is sparse, treat the upgrade as
higher-risk: lean harder on the codebase grep in step 4 below, and consider a
more conservative batch size (one dependency per commit instead of grouping).

## 2. Interpreting semver correctly

Given `MAJOR.MINOR.PATCH`:

- **PATCH** bump (`1.2.3` → `1.2.4`): bug fixes only, no API change by
  convention. Low risk, but "low risk" is not "zero risk" — still run tests.
- **MINOR** bump (`1.2.3` → `1.3.0`): new backward-compatible functionality.
  Should not break existing usage. Watch for soft/non-enforced breaking
  changes that authors sometimes ship in minors anyway (deprecation
  warnings added, default option values changed) — these show up as new
  console warnings in your test output, not hard failures.
- **MAJOR** bump (`1.2.3` → `2.0.0`): breaking changes are explicitly
  permitted by semver. Always requires changelog review per this document.
- **Pre-1.0.0 packages (`0.x.y`):** semver explicitly says the public API
  should not be considered stable. Many maintainers treat a `0.x` → `0.(x+1)`
  bump as equivalent to a major — read its changelog with major-bump rigor,
  regardless of what the classifier script labels it.
- **Pre-release tags** (`2.0.0-beta.1`, `2.0.0-rc.2`): never auto-upgrade into
  these from `latest`-based tooling; they require an explicit opt-in and
  carry the highest risk.

## 3. Spotting deprecated-API-removal patterns in release notes

Release notes don't always say "BREAKING CHANGE" in bold. Watch for these
phrasings, which usually mean "this will break your build or runtime if you
use the old API":

- "Removed support for ___" / "Dropped ___"
- "`X` is no longer exported" / "`X` has been renamed to `Y`"
- "The default value of `option` changed from `a` to `b`"
- "Minimum supported Node.js version is now ___" (check against the
  project's `engines` field and CI Node version)
- "Dropped CommonJS support" / "Package is now ESM-only" (breaks `require()`
  call sites, needs either a dynamic `import()` or the consumer's own module
  system to be ESM-ready)
- A `BREAKING CHANGE:` footer in Conventional-Commits-style changelog entries
  (common in projects using `semantic-release` or `changesets`) — grep the
  raw changelog markdown for this literal string, it's a strong, structured
  signal.
- Peer dependency range bumps in the package's own `package.json`
  (`npm view <pkg>@<new> peerDependencies`) — these ripple into *your*
  dependency tree even if the package's own API didn't change.

## 4. Estimating blast radius by grepping your codebase

Before upgrading, find every place your code touches the package, so you can
check each call site against the changelog's claims:

```bash
# Named imports / requires (ESM + CJS)
rg "from ['\"]<pkg>['\"]" --type ts --type js
rg "require\(['\"]<pkg>['\"]\)" --type ts --type js

# Subpath imports (common breakage point when a package reorganizes exports)
rg "from ['\"]<pkg>/" --type ts --type js

# Specific named export usage, once you know which export changed
rg "\b<exportName>\b" --type ts --type js
```

With the `search_files` tool instead of raw `rg`, the equivalent is:
`search_files(pattern="from ['\"]<pkg>['\"]", file_glob="*.ts,*.tsx,*.js,*.jsx")`
followed by a second pass once you know the specific removed/renamed export,
e.g. `search_files(pattern="\\b<exportName>\\b", file_glob="*.ts,*.tsx")`.

Cross-reference the result list against the changelog's list of removed or
renamed exports:

- **Zero hits** on a removed export → safe to upgrade without code changes
  for that specific breaking change (still worth a quick sanity check that
  the grep pattern wasn't too narrow — check for aliased imports too,
  `import { x as y } from '<pkg>'`).
- **Hits found** → each hit is a required code change; list them in the
  migration note (`templates/migration-note.md`) before starting the edit,
  so the scope is known up front rather than discovered mid-refactor.
- **TypeScript type-only usage** (`import type { X } from '<pkg>'`) also
  counts — a removed/renamed type is a compile-time break even with zero
  runtime impact; `tsc --noEmit` after upgrading is how you catch these.

## 5. After upgrading: confirm the blast radius was fully handled

Re-run the same grep for anything the changelog said was removed. Zero
remaining matches to the *old* API confirms the migration is complete for
that specific change. Then let the test suite and typechecker do the rest —
this grep pass is a targeted pre-check, not a substitute for running tests.
