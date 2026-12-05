# Contributing to UpgradePath

UpgradePath is a library of `SKILL.md`-format skills that teach AI coding
agents how to plan and execute dependency upgrades safely. Contributions that
add ecosystems, harden existing skills, or improve test fixtures are welcome.

## Ways to contribute

- **Add a new ecosystem module** (Cargo, Go modules, Maven/Gradle, Bundler,
  Composer, NuGet, etc.) following the structure in [`skills/TEMPLATE/`](skills/TEMPLATE).
- **Harden an existing module**: add edge cases to `references/`, extend a
  `scripts/` helper, or add a trickier `test-fixtures/` scenario (monorepo,
  conflicting peer deps, private registry).
- **Report a bad recommendation**: if a skill tells an agent to do something
  unsafe (silently force-upgrading a major version, skipping tests, etc.),
  open an issue with the exact `SKILL.md` section and why it's wrong.
- **Improve the validator**: `scripts/validate_skills.py` checks structural
  consistency across modules; PRs that add stricter checks are welcome.

## Module structure contract

Every ecosystem module under `skills/<ecosystem>-upgrade/` must contain:

```
skills/<ecosystem>-upgrade/
├── SKILL.md                  # frontmatter + workflow, under ~500 lines
├── references/
│   ├── breaking-change-detection.md
│   └── lockfile-management.md
├── templates/
│   ├── migration-note.md
│   └── pr-description.md
├── scripts/
│   ├── check_outdated.sh
│   └── classify_updates.py
└── test-fixtures/
    ├── README.md
    └── ...                   # a runnable toy project pinned to old versions
```

`SKILL.md` frontmatter must include `name`, `description`, `version`,
`author`, `license`, and `metadata.tags`. Keep the body procedural and link
out to `references/` for depth — agents read the whole file on every
invocation, so bloat costs context budget for every user.

## Before opening a PR

1. Run `python3 scripts/validate_skills.py` from the repo root — it checks
   frontmatter completeness and that every required subfolder/file exists for
   every module.
2. Actually run the `scripts/check_outdated.sh` and `scripts/classify_updates.py`
   in your new module against your `test-fixtures/` and confirm the output
   matches what the fixture's `README.md` claims.
3. No invented CVE numbers, no fabricated claims about a real package's
   version history — keep breaking-change guidance procedural (how to find
   out), not a hardcoded list of claims that will go stale.

## Code of conduct

Participation in this project is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).
