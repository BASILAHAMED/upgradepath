# Lockfile Management: pip-tools vs Poetry vs PDM

Comparison of lockfile mechanics across the three ecosystems this skill supports, plus merge-conflict
resolution and how to regenerate without silently moving unrelated transitive pins.

## The three lockfile models

| | Source of truth | Lockfile | Regenerate (all) | Regenerate (one package) | Sync venv to lock |
|---|---|---|---|---|---|
| **pip-tools** | `requirements.in` | `requirements.txt` (compiled) | `pip-compile requirements.in -o requirements.txt` | `pip-compile --upgrade-package <pkg> requirements.in -o requirements.txt` | `pip-sync requirements.txt` |
| **Poetry** | `pyproject.toml` `[tool.poetry.dependencies]` | `poetry.lock` | `poetry lock` | `poetry lock --no-update` (after editing pyproject.toml) or `poetry update <pkg>` | `poetry install --sync` |
| **PDM** | `pyproject.toml` `[project.dependencies]` | `pdm.lock` | `pdm lock` | `pdm update <pkg>` or `pdm lock --update-reuse` | `pdm sync` |

Plain `pip` + a single `requirements.txt` (no `.in` file, no `pip-tools`) has **no real lockfile** —
the `requirements.txt` itself is both the human-edited constraint file and the de-facto lock. There
is no separate "compile" step; `pip freeze > requirements.txt` after installing is the closest
equivalent, but it captures the *entire* environment, including things not declared as direct
dependencies, so review its diff carefully before committing.

## pip-tools: requirements.in → requirements.txt

- `requirements.in` holds **direct** dependencies with loose or no version constraints
  (`requests>=2.28`, `flask`). This file is hand-edited.
- `pip-compile` resolves the full transitive graph and writes `requirements.txt` with every package
  pinned to an exact version, annotated with a `# via` comment showing why it's there. This file is
  **generated — never hand-edit it.**
- Multiple input files are supported and common: `requirements.in` (runtime) +
  `requirements-dev.in` (dev/test tools), each compiled to its own `.txt`, often with
  `-c requirements.txt` as a constraint on the dev compile so dev tools don't silently bump a
  runtime pin.
- `pip-compile --upgrade-package <pkg>` is the scoped upgrade: it re-resolves only what's needed to
  bump `<pkg>` (and whatever transitive deps that forces), leaving every other already-resolved pin
  untouched. Running bare `pip-compile` with no flags re-resolves everything against the latest
  versions available on PyPI at compile time — this *will* move unrelated transitive pins and
  should be a deliberate, separate decision from a targeted upgrade.
- `pip-compile --generate-hashes` produces hash-pinned output (`--hash=sha256:...` per package) for
  supply-chain integrity; if the existing `requirements.txt` has hashes, preserve that with every
  recompile or `pip install` will refuse to install.

## Poetry: poetry.lock

- `pyproject.toml`'s `[tool.poetry.dependencies]` holds **constraints**
  (`requests = "^2.31"`), not exact pins. `poetry.lock` holds the exact resolved versions plus a
  content hash of `pyproject.toml`'s dependency section.
- Poetry refuses to install from a lock whose embedded hash doesn't match the current
  `pyproject.toml` (`pyproject.toml changed significantly since poetry.lock was last generated`) —
  this is Poetry's way of forcing an explicit relock after you edit constraints.
- `poetry lock --no-update` (Poetry ≥1.2 syntax; older Poetry used `poetry lock --no-update` as well)
  re-resolves **only** what's needed to satisfy the current `pyproject.toml`, reusing every already
  -locked version it still can — the scoped, safe option after a manual `pyproject.toml` edit.
- `poetry lock` with no flag re-resolves the entire dependency graph from scratch against current
  PyPI metadata — equivalent in risk to bare `pip-compile`, use deliberately.
- `poetry update <pkg>` both bumps `<pkg>` to the latest version satisfying its constraint **and**
  relocks, scoped to that package's subtree — the closest Poetry equivalent to
  `pip-compile --upgrade-package`.
- `poetry show --tree` and `poetry show --why <pkg>` are the tools for understanding *why* a
  package is present and which direct dependency pulled it in — essential for debugging the stricter
  resolver (see Pitfalls in `SKILL.md`).

## PDM: pdm.lock

- Mechanically close to Poetry: `pyproject.toml` (PEP 621 standard `[project.dependencies]`, not a
  Poetry-specific table) holds constraints, `pdm.lock` holds resolved versions + a `content_hash`
  field that PDM checks against `pyproject.toml` before allowing `pdm sync`/`pdm install` to proceed
  without a relock warning.
- `pdm lock` fully re-resolves. `pdm lock --update-reuse` keeps every currently-locked version that
  still satisfies updated constraints, only re-resolving what changed — the scoped option.
- `pdm update <pkg>` bumps one package and relocks its subtree, analogous to `poetry update <pkg>`
  and `pip-compile --upgrade-package`.
- PDM lockfiles store resolutions per-Python-version/platform marker when the project uses
  environment markers (e.g. a package only needed on Windows) — a diff touching marker-gated
  sections for a platform your CI doesn't test is worth a second look.

## Resolving lockfile merge conflicts

Lockfiles are machine-generated and not meant to be hand-merged. The safe procedure for any of the
three formats:

1. **Never hand-resolve the conflict markers inside the lockfile.** Picking "ours" or "theirs" lines
   piecemeal produces an internally inconsistent lock (mismatched hashes, orphaned transitive
   entries) that may install successfully today and corrupt silently later.
2. Resolve the conflict in the **source file** first: merge `requirements.in` (pip-tools) or the
   `[dependencies]` table in `pyproject.toml` (Poetry/PDM) by hand — this is small and human-
   readable, so normal git conflict resolution works fine here.
3. Delete/discard the conflicted lockfile entirely and regenerate from the merged source:
   ```bash
   git checkout --ours requirements.txt   # or just delete it
   pip-compile requirements.in -o requirements.txt

   # Poetry
   poetry lock --no-update

   # PDM
   pdm lock --update-reuse
   ```
4. Diff the regenerated lockfile against both parent branches' versions to confirm only the
   intentionally-merged changes show up, not an unrelated full re-resolution.

## Regenerating without silently moving unrelated pins

The recurring failure mode across all three tools is running the **unscoped** regenerate command
(`pip-compile` with no `--upgrade-package`, bare `poetry lock`, bare `pdm lock`) when you only meant
to bump one package. Each tool's scoped form exists specifically to avoid this:

```bash
# Scoped — only touches what's needed for the named package(s)
pip-compile --upgrade-package requests --upgrade-package urllib3 requirements.in -o requirements.txt
poetry lock --no-update          # after editing pyproject.toml by hand
pdm lock --update-reuse
```

After any regenerate, always diff the lockfile and read every changed line:

```bash
git diff -- requirements.txt poetry.lock pdm.lock
```

If a transitive package you didn't intend to touch changed version, check whether it was *forced*
by the package you did upgrade (its own updated dependency constraint) — that's expected and should
be noted in the migration note — versus an accidental full re-resolution from using the unscoped
command by mistake.
