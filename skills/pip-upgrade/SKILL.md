---
name: pip-upgrade
description: Safely plan and execute Python dependency upgrades across pip, pip-tools, and Poetry.
version: 1.0.0
author: UpgradePath Contributors
license: MIT
metadata:
  tags: [python, pip, poetry, pip-tools, pdm, dependency-upgrade, pep440, lockfile, migration, security]
  related_skills: [npm-upgrade]
---

# Python Dependency Upgrade (pip / Poetry / pip-tools)

Plans and executes dependency upgrades for Python projects without breaking the build. Covers plain
`pip` + `requirements.txt`, `pip-tools` (`requirements.in` → compiled `.txt`), and `Poetry`
(`pyproject.toml` + `poetry.lock`). Does not cover Conda environments or `setup.py`-only packages
with no lockfile — use the general procedure below but skip the lockfile-regeneration step.

## When to Use

- "Upgrade our Python dependencies" / "update requirements.txt" / "bump our pyproject.toml deps"
- A vulnerability scanner (Dependabot, `pip-audit`, Snyk) flags an outdated/insecure package
- `pip install` or `poetry lock` fails with a resolver conflict and needs untangling
- The user just bumped one major dependency (e.g. Django 4→5, Pydantic 1→2) and needs the fallout fixed
- Routine maintenance: "are we behind on any packages?"

**Don't use for:** upgrading the Python interpreter itself, Conda/mamba environments, or
non-Python package managers (see the `npm-upgrade` skill for Node.js).

## Prerequisites

- A Python environment with the project's package manager installed (`pip`, `pip-tools`'
  `pip-compile`, or `poetry`) and activated (virtualenv, venv, or Poetry's own env).
- Network access to PyPI (and GitHub, for release notes) for version and changelog lookups.
- The project's test suite runnable locally (`pytest`, or whatever `tox`/`nox`/CI config shows).
- Read access to `requirements.txt` / `requirements.in` / `pyproject.toml` / lockfiles.

## Quick Reference

```bash
# Detect project type and list outdated deps (one shot)
bash skills/pip-upgrade/scripts/check_outdated.sh

# Classify outdated packages as patch/minor/major (stdlib only, no deps)
pip list --outdated --format=json | python3 skills/pip-upgrade/scripts/classify_updates.py

# pip + requirements.txt: upgrade one package, re-pin
pip install --upgrade "requests==2.32.3"
pip freeze > requirements.txt

# pip-tools: upgrade one package, recompile deterministically
pip-compile --upgrade-package requests requirements.in -o requirements.txt
pip-sync requirements.txt

# Poetry: inspect, upgrade, relock
poetry show --outdated
poetry add requests@^2.32
poetry lock --no-update   # regenerate lock to match pyproject.toml only
poetry lock               # regenerate + allow transitive deps to move

# Run tests after every batch
pytest -q
```

## Procedure

### 1. Detect the dependency manager

Run `terminal(command="bash skills/pip-upgrade/scripts/check_outdated.sh")` from the repo root. It
inspects the tree and tells you which of these applies — treat its output as ground truth, don't
guess from memory:

| Signal | Manager |
|---|---|
| `pyproject.toml` contains `[tool.poetry]` | Poetry |
| `pyproject.toml` contains `[tool.pdm]` | PDM |
| `requirements.in` exists | pip-tools |
| `requirements.txt` exists, no `.in` | plain pip |

**Completion criterion:** you can name the exact manager and the exact file(s) you will edit.

### 2. Read current pinned versions

- Plain pip: `read_file` the `requirements.txt` (and any `requirements-dev.txt` /
  `constraints.txt`). Pins may use `==`, `>=`, or no version at all — note which.
- pip-tools: `read_file` `requirements.in` (the source of truth) separately from the compiled
  `requirements.txt` (the derived lock). Never hand-edit the compiled file.
- Poetry: `read_file` `pyproject.toml`'s `[tool.poetry.dependencies]` /
  `[tool.poetry.group.*.dependencies]` for the version *constraints*, and `poetry.lock` for the
  resolved versions actually installed.

**Completion criterion:** a list of `{package, current_constraint, current_resolved_version}` for
every dependency you intend to touch.

### 3. Get outdated + latest versions

```bash
pip list --outdated --format=json          # plain pip / pip-tools venvs
poetry show --outdated                      # Poetry (reads poetry.lock)
```

Pipe the `pip list` JSON into `scripts/classify_updates.py` (stdin or file argument) to get each
package bucketed as `patch` / `minor` / `major` by PEP 440 version-tuple comparison. For Poetry,
either `pip install` into the Poetry venv to borrow the same JSON format, or parse `poetry show
--outdated`'s columnar output into the same `{name, version, latest_version}` shape before piping
it in.

**Completion criterion:** every candidate package has a classification and, if major, is flagged
for step 4 before anything is installed.

### 4. Research breaking changes for every major bump — before upgrading

For each package classified `major` (and any minor bump of a pre-1.0 package, since those count as
breaking under PEP 440 semantics), fetch the changelog *before* touching the pin:

- PyPI project page release history: `https://pypi.org/project/<name>/#history`
- The project's own changelog file if linked from PyPI ("Changelog" / "History" project URL)
- GitHub releases: `https://github.com/<org>/<repo>/releases` (PyPI's "Source" link usually points
  at the repo)

Use `web_extract` or `browser_exec` to read the release notes between the current and target
version — read every version in between, not just the target, since breaking changes are often
introduced mid-range. See `references/breaking-change-detection.md` for how to interpret PEP 440
pre/post-release segments and how to grep the codebase for usage of the affected public API to
estimate blast radius.

**Completion criterion:** for every major bump, you can state in one sentence what changed and
whether this codebase uses the affected API — or you have explicitly noted "changelog gave no
actionable signal, proceeding cautiously with full test coverage as the safety net."

### 5. Upgrade in safe batches

Never upgrade everything in one shot. Batch by risk:

1. **Patch releases** (bug fixes, PEP 440 micro version only) — batch together, low risk.
2. **Minor releases** (new features, backward compatible per SemVer-for-Python convention) — batch
   together, moderate risk.
3. **Major releases** — one package at a time, each isolated so a test failure points at a single
   cause.

```bash
# plain pip, one batch
pip install --upgrade pkg-a pkg-b pkg-c
pip freeze > requirements.txt

# pip-tools, one package per major bump
pip-compile --upgrade-package django requirements.in -o requirements.txt

# Poetry, one package per major bump
poetry add django@^5.0
```

**Completion criterion:** each batch is a single, revertible change (ideally its own commit) before
moving to the next.

### 6. Run the test suite after every batch

```bash
pytest -q
```

If the project has a `tox.ini`, `noxfile.py`, or CI workflow, run the equivalent matrix locally
when feasible (at minimum the same Python version CI uses). A batch that fails tests gets reverted
or fixed before the next batch starts — don't stack unverified upgrades.

**Completion criterion:** green test run (or a documented, intentional skip with reason) recorded
per batch before proceeding.

### 7. Regenerate the lockfile correctly

- **pip-tools:** `pip-compile requirements.in -o requirements.txt` (full recompile) or
  `pip-compile --upgrade-package <pkg> requirements.in -o requirements.txt` (scoped — preferred,
  leaves untouched transitive pins alone). Then `pip-sync requirements.txt` to match the venv.
- **Poetry:** `poetry lock --no-update` after editing `pyproject.toml` by hand keeps all other
  locked versions untouched; `poetry lock` (no flag) re-resolves everything and may move unrelated
  transitive pins — only do this deliberately.
- **PDM:** `pdm lock --update-reuse` keeps existing resolutions where compatible;
  `pdm update <pkg>` targets one package.

See `references/lockfile-management.md` for merge-conflict resolution and a full comparison table.

**Completion criterion:** lockfile diff reviewed and every changed line is either the intended
package or an unavoidable transitive consequence you can explain.

### 8. Write a migration note and PR description

Fill in `templates/migration-note.md` per package with a major/breaking bump, and
`templates/pr-description.md` summarizing the whole upgrade PR (table of packages, breaking changes
handled, test status, rollback plan).

**Completion criterion:** both templates filled with real values (no `<placeholder>` text left) and
committed alongside the code changes.

## Pitfalls

- **Python version constraints.** `pyproject.toml`'s `requires-python` (or a package's own
  `python_requires`) can silently block an upgrade — the resolver will refuse a version that
  doesn't support your interpreter. Check `python_requires` / `requires-python` for both your
  project and the target package version before assuming a conflict is about the package itself.
- **C-extension wheels.** Packages like `numpy`, `pydantic-core`, `cryptography`, or `psycopg2`
  ship compiled wheels per Python version/platform/ABI. A version bump can lack a prebuilt wheel
  for your exact interpreter/OS combo, forcing a slow source build or failing outright — check
  PyPI's "Download files" tab for your target before upgrading on CI runners with restricted build
  toolchains.
- **Poetry's resolver is stricter than pip's.** Poetry performs full backtracking dependency
  resolution and will reject an upgrade pip would happily install with a looser (or ignored)
  constraint. A `poetry lock` failure often means a *transitive* dependency's constraint — not your
  direct one — can't be satisfied; `poetry show --tree` reveals the conflicting path.
- **Extras multiply constraints.** `package[extra1,extra2]` pulls in each extra's own dependency
  set; upgrading the base package can conflict with an extra's pinned sub-dependency. Check
  `poetry show <pkg>` or `pip show <pkg>` for `Requires` under every installed extra.
- **Hand-editing compiled files.** Never edit `requirements.txt` produced by `pip-compile` or
  `poetry.lock` directly — edits are silently overwritten on the next compile/lock and hide the
  real source of truth (`requirements.in` / `pyproject.toml`).
- **Pre-1.0 packages break on minor bumps.** PEP 440 doesn't mandate SemVer, but by convention
  `0.x` minor bumps (`0.4.0` → `0.5.0`) can carry breaking changes — treat them like majors for
  changelog review.

## Verification

This skill worked if, for the upgrade just performed:

- [ ] The detected manager (pip / pip-tools / Poetry / PDM) matches what `check_outdated.sh` reported.
- [ ] Every package touched has a patch/minor/major classification you can justify.
- [ ] Every major (and pre-1.0 minor) bump has a one-line breaking-change summary sourced from an
      actual changelog/release-notes read, not assumed.
- [ ] `pytest -q` (or the project's real test command) passes after the final batch.
- [ ] The lockfile (`requirements.txt`, `poetry.lock`, or `pdm.lock`) is regenerated and its diff
      contains no unexplained transitive pin changes.
- [ ] `templates/migration-note.md` and `templates/pr-description.md` are filled with real values,
      not placeholders.
- [ ] `pip check` (or `poetry check`) reports no broken dependency set post-upgrade.
