# UpgradePath

**Teach your AI coding agent to upgrade dependencies without breaking your build.**

[![Validate skills](https://github.com/BASILAHAMED/upgradepath/actions/workflows/validate.yml/badge.svg)](https://github.com/BASILAHAMED/upgradepath/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![SKILL.md](https://img.shields.io/badge/format-SKILL.md-blue)](https://github.com/anthropics/skills)

Every AI coding agent can run `npm install` or `pip install -U`. Almost none
of them read the changelog first, batch upgrades safely, or tell you what
actually changed. **UpgradePath** is a library of [`SKILL.md`](https://github.com/anthropics/skills)
skills — drop-in instructions for Claude Code, Hermes Agent, Cursor, and any
other agent that reads the Agent Skills format — that make dependency
upgrades something you can actually hand off.

## See it work

This is real, unedited output — `npm outdated --json` piped through the
skill's own `classify_updates.py`, run against the committed test fixture.
No staged transcript, no invented numbers:

![UpgradePath classifying real outdated npm packages into safe-to-batch vs. major-bump-review-first groups](assets/demo.gif)

That classification step is the first move of the full workflow below.

## What a full agent run looks like

*Illustrative — this is the sequence `SKILL.md` instructs the agent to
follow end to end, assembled from the real steps above plus the batching,
testing, and migration-note stages documented in each skill. Run it on your
own repo to see your own real output.*

```
$ cd my-project && claude
> Upgrade my npm dependencies and fix the vulnerable ones.

✓ Detected package manager: pnpm (pnpm-lock.yaml found)
✓ 14 packages outdated — 9 patch, 3 minor, 2 major
⚠ 2 major bumps need a changelog review before upgrading: express 4→5, chalk 4→5
✓ Upgraded 12 patch/minor packages in one batch — tests pass
✓ Upgraded express 4→5 alone — breaking change found (req.query parsing), 1 call site fixed
✓ Upgraded chalk 4→5 alone — package is now ESM-only, updated 1 require() to import
✓ Regenerated pnpm-lock.yaml
✓ Wrote migration note → MIGRATION-2026-12-05.md
✓ All tests pass. PR description drafted.
```

## Why this exists

Dependency upgrades are a universal, recurring pain, and the leading agent
skill libraries don't cover them — the content that exists is scattered
across dozens of personal one-off repos, none comprehensive, none tested.
UpgradePath consolidates that into one consistent, verifiable library: every
module ships with runnable test fixtures so you can check the skill actually
works before you trust it on your own repo.

## Supported ecosystems

| Ecosystem | Package managers | Status |
|---|---|---|
| JavaScript / TypeScript | npm, yarn, pnpm | ✅ [`skills/npm-upgrade/`](skills/npm-upgrade) |
| Python | pip, pip-tools, Poetry | ✅ [`skills/pip-upgrade/`](skills/pip-upgrade) |
| Rust | Cargo | 🚧 planned — v1.1 |
| Go | Go modules | 🚧 planned — v1.2 |
| Java / Kotlin | Maven, Gradle | 🚧 planned — v1.3 |

Want one sooner? See [Contributing a new ecosystem](CONTRIBUTING.md#module-structure-contract) —
the module contract is the same for every ecosystem, so a new one is mostly
new content, not new architecture.

## Install

**Claude Code / any Agent Skills–compatible client**

```bash
npx skills add BASILAHAMED/upgradepath -a claude-code --copy -y
```

**Hermes Agent**

```bash
npx skills add BASILAHAMED/upgradepath -a hermes-agent --copy -y
```

**Manual install (any agent that reads `SKILL.md` from a skills directory)**

```bash
git clone https://github.com/BASILAHAMED/upgradepath.git
cp -r upgradepath/skills/npm-upgrade  ~/.claude/skills/npm-upgrade
cp -r upgradepath/skills/pip-upgrade  ~/.claude/skills/pip-upgrade
```

## Try it without installing anything

Each module ships a runnable fixture so you can see the classification logic
work before you trust it on a real project:

```bash
git clone https://github.com/BASILAHAMED/upgradepath.git
cd upgradepath/skills/npm-upgrade/test-fixtures
npm outdated --json | python3 ../scripts/classify_updates.py
```

## What's inside a module

Every ecosystem under `skills/<ecosystem>-upgrade/` follows the same
structure, validated in CI by [`scripts/validate_skills.py`](scripts/validate_skills.py):

```
skills/npm-upgrade/
├── SKILL.md                              # the workflow an agent follows
├── references/
│   ├── breaking-change-detection.md      # how to find & read changelogs before upgrading
│   └── lockfile-management.md            # npm/yarn/pnpm lockfile regen, safely
├── templates/
│   ├── migration-note.md                 # what changed and why
│   └── pr-description.md                 # ready-to-fill PR body
├── scripts/
│   ├── check_outdated.sh                 # detects your package manager, runs the right check
│   └── classify_updates.py               # patch/minor/major classification, stdlib only
└── test-fixtures/                        # a toy project pinned to old versions, runnable
```

## Design principles

- **Changelog before code.** Every major-version bump gets read before it
  gets applied — the skill treats "I upgraded it" and "I upgraded it and
  confirmed nothing broke" as different outcomes.
- **Batch safely, not aggressively.** Patches and minors upgrade together;
  every major version upgrades alone, so a test failure points at exactly
  one cause.
- **No invented facts.** These skills don't hardcode claims about any real
  package's breaking-change history — that goes stale the moment a new
  version ships. They teach the agent *how to find out*, every time.
- **Runnable, not just readable.** Every module ships a test fixture. If you
  can't verify a skill's claim yourself in under a minute, it doesn't belong
  here.

## Contributing

New ecosystem modules, harder test fixtures, and stricter validation are all
welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the module contract and
quality bar. Please read [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before
participating, and see [SECURITY.md](SECURITY.md) to report a security
concern privately.

## License

[MIT](LICENSE) © GenOS Team
