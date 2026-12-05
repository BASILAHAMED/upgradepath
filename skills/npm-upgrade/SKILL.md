---
name: npm-upgrade
description: Plan and execute safe npm/yarn/pnpm dependency upgrades and migrations.
version: 1.0.0
author: UpgradePath Contributors
license: MIT
metadata:
  tags: [npm, yarn, pnpm, nodejs, dependency-upgrade, semver, lockfile, migration]
  ecosystem: javascript
  related_skills: []
---

# npm/yarn/pnpm Dependency Upgrade Skill

Teaches an AI coding agent how to safely upgrade Node.js dependencies — from a
routine patch bump to a major-version migration with breaking API changes —
without silently corrupting the lockfile, breaking peer dependency trees, or
shipping an unverified change. This skill is procedural, not package-specific:
it never assumes what any given library changed between versions; it tells the
agent how to find out before touching code.

## When to Use

- User asks to "upgrade dependencies," "update packages," "bump to latest," or
  "update the lockfile" in a Node.js project (has `package.json`).
- User asks to fix `npm audit` / `yarn audit` / `pnpm audit` vulnerabilities.
- A dependency major version bump (e.g. `react@17` → `react@18`,
  `eslint@8` → `eslint@9`) needs to be applied and the resulting breakage
  fixed.
- Lockfile is out of sync with `package.json` (CI fails on `npm ci`,
  `yarn install --immutable`, or `pnpm install --frozen-lockfile`).
- Dependabot/Renovate PR needs manual continuation past a major bump.

**Don't use for:** adding a brand-new dependency (no upgrade involved), pure
TypeScript/tooling config changes unrelated to package versions, or
non-Node ecosystems (see the `pip-upgrade` sibling skill for Python).

## Prerequisites

- A working Node.js + the project's package manager installed (`node -v`;
  check `package.json` `"packageManager"` field or lockfile presence for which
  of npm/yarn/pnpm to use — never assume npm by default).
- Network access to the npm registry (`registry.npmjs.org` or the project's
  configured registry in `.npmrc`).
- The project's test suite must be runnable locally (`npm test` or equivalent)
  before you start — if it doesn't pass on `HEAD`, fix or note that first;
  otherwise you cannot tell which failures you introduced.
- A clean git working tree (`git status --porcelain` empty) so every upgrade
  batch is a reviewable, revertible commit.

## Quick Reference

```bash
# Detect package manager + list outdated deps (see scripts/check_outdated.sh)
bash skills/npm-upgrade/scripts/check_outdated.sh

# npm
npm outdated --json                 # machine-readable outdated report
npm info <pkg> versions --json      # full version history of a package
npm info <pkg> time --json          # publish dates per version (deprecation signal)
npm view <pkg> repository.url       # find source repo for changelog lookup
npm ls <pkg>                        # where a transitive dep is pulled in from, at what versions
npm install <pkg>@<version>         # install one dependency at a specific version
npm install                         # regenerate package-lock.json after package.json edits
npm dedupe                          # collapse duplicate transitive versions after upgrades
npm audit --json                    # vulnerability report
npm audit fix                       # auto-fix within semver-compatible range only

# yarn (classic v1)
yarn outdated --json
yarn info <pkg> versions
yarn upgrade <pkg>@<version>
yarn install                        # regenerates yarn.lock

# yarn (berry / v2+)
yarn outdated
yarn up <pkg>@<version>
yarn install                        # regenerates yarn.lock in berry format too

# pnpm
pnpm outdated --format json
pnpm info <pkg> versions
pnpm add <pkg>@<version>
pnpm install                        # regenerates pnpm-lock.yaml
pnpm audit --json

# Classification helper (ships with this skill)
npm outdated --json | python3 skills/npm-upgrade/scripts/classify_updates.py
```

## Procedure

### 1. Identify the package manager and current state

Check, in order: `package.json`'s `"packageManager"` field, then which
lockfile exists (`package-lock.json` → npm, `yarn.lock` → yarn,
`pnpm-lock.yaml` → pnpm). Run `scripts/check_outdated.sh` — it auto-detects
and prints the right `outdated` command's output.

**Done when:** you know which package manager owns this repo and have a raw
outdated report.

### 2. Classify every outdated dependency

Feed the JSON outdated report through `scripts/classify_updates.py`, which
buckets each package into `patch` / `minor` / `major` by comparing current vs.
latest with real semver rules (not string comparison). Treat pre-1.0.0
packages per semver's own instability rule: a `0.x.y` → `0.x.z` bump that
changes `y` is being treated by many authors as a breaking change in practice
— verify, don't assume.

**Done when:** you have three lists: patches+minors (batchable together),
and majors (one per upgrade, each needing its own investigation).

### 3. For every major bump, research breaking changes BEFORE upgrading

See `references/breaking-change-detection.md` for the full method. Minimum
bar before touching `package.json`:

- Read the package's CHANGELOG.md / GitHub Releases between current and
  target version (not just the latest entry — every intermediate major).
- Grep the codebase for every import/`require` of that package to know your
  blast radius: `search_files(pattern="from ['\"]<pkg>", file_glob="*.ts,*.js")`.
- Cross-reference removed/renamed exports against actual usage sites.
- If the package publishes a migration guide (common for frameworks — React,
  ESLint, Webpack, Next.js), read it fully before editing code.

**Done when:** you can list, in plain language, every breaking change in this
major bump that intersects with how this codebase actually uses the package,
or you've confirmed there are none.

### 4. Upgrade in safe batches

- **Batch 1 — all patches + minors together.** These are semver-promised
  backward compatible; batch them to save review cycles, but still run tests
  after.
- **Batch 2+ — one major version at a time, separately.** Never combine two
  unrelated majors in one commit — if tests fail you won't know which
  upgrade caused it. If a package needs multiple major hops (e.g. v2 → v5),
  step through each intermediate major individually unless the changelog
  explicitly says direct jump is supported.
- Install with the package manager's native command (see Quick Reference),
  never by hand-editing version strings in `package.json` and hoping — that
  skips peer-dependency resolution.

**Done when:** `package.json` reflects the batch's target versions and
`npm install` / `yarn install` / `pnpm install` completed without unresolved
peer-dependency errors.

### 5. Run the test suite after every batch

Run the project's full test command (`npm test`, `npm run test:ci`, etc.) plus
lint/typecheck if present (`npm run lint`, `tsc --noEmit`). A batch is only
complete when tests pass — fix breakage introduced by that batch before
moving to the next one. Never accumulate failures across batches.

**Done when:** exit code 0 on tests, lint, and typecheck for this batch, or
documented pre-existing failures that predate your changes (verified by
checking they also fail on `git stash`).

### 6. Regenerate the lockfile correctly

Lockfile regeneration commands differ by manager and by *what changed* — see
`references/lockfile-management.md` for the full decision tree, including how
to avoid silently bumping unrelated transitive dependencies. Summary:

| Manager | Correct regen after `package.json` edit |
|---|---|
| npm | `npm install` (not `npm i --package-lock-only` unless you explicitly want install skipped) |
| yarn classic | `yarn install` |
| yarn berry | `yarn install` (respects `.yarnrc.yml` resolution mode) |
| pnpm | `pnpm install` |

Always diff the lockfile after regeneration (`git diff -- package-lock.json`)
and confirm every changed entry traces back to a dependency you intentionally
touched, not an incidental transitive drift.

**Done when:** `npm ci` / `yarn install --immutable` / `pnpm install
--frozen-lockfile` succeeds against the regenerated lockfile (this is the
authoritative check that the lockfile and manifest agree).

### 7. Write the migration note

Fill in `templates/migration-note.md` per batch (or per major, at minimum) and
commit it alongside the code changes. This is the paper trail the next
engineer (or next agent run) needs — don't skip it even for "boring" patch
batches; a one-line note is still faster to write than to reconstruct later.

**Done when:** the note exists, is committed, and lists real version numbers,
real breaking changes (or "none found"), and real test results — never
placeholder text.

### 8. Fill the PR description

Use `templates/pr-description.md`. Include the packages-upgraded table, the
breaking-changes-handled section, test status, and an explicit rollback plan
(usually: revert the commit, `npm ci` against the prior lockfile).

**Done when:** the PR description is complete and would let a reviewer
approve without re-doing your research.

## Common Pitfalls

1. **Peer dependency conflicts.** A major bump of one package can conflict
   with another package's `peerDependencies` range. `npm install` will error
   (`ERESOLVE`) instead of silently resolving — read the error, it names the
   exact conflicting packages. Do not reach for `--force` or
   `--legacy-peer-deps` as a default; they suppress the signal. Only use them
   after confirming the conflict is cosmetic (the peer still works at the
   installed version) and note that decision in the migration note.
2. **Lockfile format mismatch between package managers.** If a repo has both
   `package-lock.json` and `yarn.lock` present (e.g. someone ran the wrong
   tool once), pick ONE authoritative manager, delete the other lockfile, and
   regenerate cleanly. Running two lockfiles in parallel silently diverges.
3. **`engines` field / Node version mismatch.** A package's new major may
   raise its minimum supported Node version. Check `npm info <pkg>
   engines --json` against the project's own `package.json` `"engines"` field
   and the CI runner's Node version before upgrading — a passing local
   install with a newer local Node can still break CI on an older pinned
   Node.
4. **Monorepo / workspace upgrade ordering.** In npm/yarn/pnpm workspaces,
   upgrade a shared internal package's consumers in dependency order
   (leaves first) and re-run each workspace's tests, not just the root. Use
   `npm ls <pkg> -ws` / `pnpm -r ls <pkg>` / `yarn workspaces list` to find
   every workspace that depends on the package before starting, so a partial
   upgrade doesn't leave two workspaces on incompatible versions of an
   internal shared lib.
5. **`npm audit fix --force`.** This flag will happily force a major-version
   bump to "fix" a vulnerability, skipping all the batching/testing discipline
   above. Never run `--force` blindly — inspect what it proposes first with
   plain `npm audit fix --dry-run --json`.
6. **Trusting `wanted` over `latest` without checking the range.** `npm
   outdated` and `npm outdated --json`'s `"wanted"` field is "satisfies the
   current semver range in package.json," not necessarily what the project
   wants long-term. A `^1.2.0` range can quietly let `wanted` creep within
   1.x; `latest` is what requires conscious review.
7. **Silent transitive drift.** Regenerating a lockfile can change unrelated
   transitive dependency versions. Always diff the lockfile after
   regeneration; see `references/lockfile-management.md`.

## How to Verify This Skill Worked (Acceptance Checklist)

- [ ] Correct package manager detected and used consistently (no mixed
      lockfiles left behind).
- [ ] Every outdated dependency was classified patch/minor/major before any
      install command ran.
- [ ] For every major bump, changelog/release notes were read and breaking
      changes relevant to this codebase's actual usage were listed (or "none
      found" was explicitly stated) — not skipped.
- [ ] Upgrades were applied in separate batches (patches+minors together,
      each major alone), each with its own test run.
- [ ] Full test suite (and lint/typecheck, if present) passes on the final
      state.
- [ ] Lockfile was regenerated with the correct command for the detected
      manager and verified with the manager's frozen/immutable install check
      (`npm ci`, `yarn install --immutable`, or `pnpm install
      --frozen-lockfile`).
- [ ] Lockfile diff was reviewed — no unexplained transitive version drift.
- [ ] A migration note (`templates/migration-note.md`) was written with real
      version numbers and real findings.
- [ ] A PR description (`templates/pr-description.md`) was filled in,
      including a rollback plan.
- [ ] `engines` field / CI Node version compatibility was checked for any
      package whose new major raises its Node requirement.

## Reference Material

- `references/breaking-change-detection.md` — how to find and interpret
  changelogs, semver, and codebase blast-radius before a major upgrade.
- `references/lockfile-management.md` — npm/yarn/pnpm lockfile regeneration,
  corruption recovery, and merge-conflict resolution.
- `templates/migration-note.md` — fill-in template for the per-upgrade
  migration note.
- `templates/pr-description.md` — fill-in template for the upgrade PR.
- `scripts/check_outdated.sh` — detects the package manager and prints its
  outdated-dependency report.
- `scripts/classify_updates.py` — classifies `npm outdated --json` output
  into patch/minor/major.
- `test-fixtures/` — a toy npm project with deliberately outdated
  dependencies to exercise the scripts above.
