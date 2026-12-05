# Lockfile Management: npm, yarn, pnpm

Each package manager's lockfile has a different format, different
regeneration semantics, and different failure modes. Using the wrong command
— or mixing lockfiles from two managers — is one of the most common ways an
otherwise-correct dependency upgrade turns into a broken CI pipeline.

## 1. Identify which manager owns the repo

Check in this order (stop at the first match):

1. `package.json` → `"packageManager"` field (e.g.
   `"packageManager": "pnpm@9.1.0"`) — this is the authoritative, explicit
   declaration when present (Corepack reads it too).
2. Which lockfile exists on disk: `package-lock.json` → npm,
   `yarn.lock` → yarn, `pnpm-lock.yaml` → pnpm, `npm-shrinkwrap.json` → npm
   (shrinkwrap variant, used by some published libraries).
3. If **more than one** lockfile is present, that's already a bug (see
   Pitfall 3 below) — resolve it before doing anything else.

`scripts/check_outdated.sh` automates this detection.

## 2. Regeneration commands by manager

| Action | npm | yarn classic (v1) | yarn berry (v2+) | pnpm |
|---|---|---|---|---|
| Install deps as declared, update lockfile | `npm install` | `yarn install` | `yarn install` | `pnpm install` |
| Install from lockfile exactly, fail if out of sync (CI) | `npm ci` | `yarn install --frozen-lockfile` | `yarn install --immutable` | `pnpm install --frozen-lockfile` |
| Update lockfile only, skip `node_modules` write | `npm install --package-lock-only` | `yarn install --mode=update-lockfile` (berry) | same | `pnpm install --lockfile-only` |
| Install one package at a version | `npm install <pkg>@<ver>` | `yarn add <pkg>@<ver>` | `yarn add <pkg>@<ver>` | `pnpm add <pkg>@<ver>` |
| Upgrade in place within declared range | `npm update <pkg>` | `yarn upgrade <pkg>` | `yarn up <pkg>` | `pnpm update <pkg>` |
| Collapse duplicate transitive versions | `npm dedupe` | `yarn dedupe` (berry only) | `yarn dedupe` | `pnpm dedupe` |
| Regenerate lockfile from scratch | delete `package-lock.json`, then `npm install` | delete `yarn.lock`, then `yarn install` | delete `yarn.lock`, then `yarn install` | delete `pnpm-lock.yaml`, then `pnpm install` |

**Rule of thumb:** after any `package.json` edit, run the plain `install`
command for the detected manager — not the CI-frozen variant, which is a
*check*, not a regeneration step. Run the frozen/immutable variant
*afterward* as verification that the lockfile you just produced is actually
consistent with the manifest (see SKILL.md step 6).

## 3. Common lockfile corruption and merge-conflict fixes

### Git merge conflicts inside the lockfile

Lockfiles are machine-generated and not meant to be hand-merged. The correct
fix is almost always: resolve `package.json` conflicts by hand (that's the
human-authored source of truth), then regenerate the lockfile from the
resolved manifest — never hand-edit the lockfile's conflict markers.

```bash
# npm
git checkout --ours package.json   # resolve package.json conflicts normally first
rm package-lock.json
npm install                         # regenerates clean, consistent with resolved package.json

# yarn (classic or berry)
rm yarn.lock
yarn install

# pnpm
rm pnpm-lock.yaml
pnpm install
```

After regenerating, diff against the pre-conflict lockfile from `main`/`base`
to confirm only the intended dependency changed (see section 5).

### "Integrity checksum mismatch" / "EINTEGRITY" errors

Usually caused by a corrupted local cache or a registry mirror serving a
different tarball than what's recorded. Fix:

```bash
# npm
npm cache verify         # or, if that doesn't resolve it:
npm cache clean --force
rm -rf node_modules package-lock.json
npm install

# yarn
yarn cache clean
rm -rf node_modules yarn.lock
yarn install

# pnpm
pnpm store prune
rm -rf node_modules pnpm-lock.yaml
pnpm install
```

### Lockfile version / format mismatch after a package-manager upgrade

Lockfile *schema* versions change across major releases of the tool itself
(`package-lock.json` `lockfileVersion: 1/2/3`; pnpm's `lockfileVersion` key in
`pnpm-lock.yaml`). If CI uses an older package-manager version than what
generated the lockfile, `npm ci` / `pnpm install --frozen-lockfile` will
fail or silently downgrade the format. Fix: pin the package manager version
consistently between local dev and CI — use the `"packageManager"` field in
`package.json` (Corepack-enforced) rather than relying on whatever's
globally installed on each machine.

### `npm ci` fails with "package.json and package-lock.json are not in sync"

This means a `package.json` edit was made without regenerating the lockfile
(e.g. someone hand-edited a version string). Fix is always to run plain
`npm install` locally and commit the resulting lockfile diff — never try to
make `npm ci` pass by reverting `package.json` instead, unless that reversion
is actually the intended fix.

## 4. Mixed lockfiles (the repo has more than one)

If both `package-lock.json` and `yarn.lock` (or any other combination) exist:

1. Determine which one CI actually uses (check `.github/workflows/*.yml` or
   equivalent CI config for `npm ci` vs `yarn install --immutable` vs
   `pnpm install --frozen-lockfile`).
2. Delete the other lockfile(s) and any manager-specific artifacts
   (`.yarnrc.yml` if abandoning yarn berry, `.npmrc` registry overrides that
   only matter to the manager you're dropping).
3. Regenerate the authoritative lockfile fresh from `package.json`.
4. Add the abandoned lockfile's filename to `.gitignore` to prevent it from
   silently reappearing from a contributor's local machine running the wrong
   command.

## 5. Avoiding silent transitive version drift

Regenerating a lockfile can shift versions of packages you never intended to
touch, because the resolver is free to pick a new version within any
dependency's declared range. To keep a regeneration scoped to what you
actually meant to change:

1. **Diff before and after**: `git diff -- package-lock.json` (or
   `yarn.lock` / `pnpm-lock.yaml`) after every regeneration, before
   committing.
2. **Read the diff by package, not by line count.** A lockfile diff can be
   hundreds of lines for a single intentional upgrade (transitive
   sub-dependencies of the package you bumped legitimately move too) — the
   question is whether every *top-level* version change traces back to
   something you intended, not whether the diff is small.
3. **If an unrelated package's version shifted**, check whether it was
   already allowed to float within its existing range (common, often
   harmless — a transitive dep's patch release) versus whether your edit
   accidentally widened a range in `package.json` (a copy-paste error in a
   version specifier). `npm ls <pkg>` shows why a given version was
   selected and by what parent dependency.
4. **Use `--save-exact` / exact pinning** for dependencies where the team
   wants zero drift tolerance between lockfile regenerations (common for
   build tooling, less common for application dependencies where ranges are
   the whole point of semver).
5. **pnpm users**: `pnpm why <pkg>` is the equivalent of `npm ls <pkg>` for
   tracing why a specific version was resolved.
