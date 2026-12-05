---
name: <ecosystem>-upgrade
description: Use when a user asks to upgrade <ecosystem> dependencies, fix vulnerable packages, update a lockfile, or resolve breaking changes after a major version bump.
version: 0.1.0
author: GenOS Team
license: MIT
metadata:
  tags: [dependency-upgrade, <ecosystem>, migration]
---

# <Ecosystem> Dependency Upgrades

<!--
Copy this directory to skills/<ecosystem>-upgrade/ and fill in every section.
Keep this file under ~500 lines -- push depth into references/, not here.
See CONTRIBUTING.md for the full module contract and quality bar.
-->

## When to use this skill

<One paragraph: the concrete user requests that should trigger this skill.>

## Workflow

1. **Detect the package manager / manifest format.**
2. **Classify every outdated dependency** as patch / minor / major.
3. **For major bumps, read the changelog before touching code.** See
   `references/breaking-change-detection.md`.
4. **Upgrade in safe batches**, patches+minors together, majors one at a time.
5. **Run the test suite after each batch.**
6. **Regenerate the lockfile correctly.** See `references/lockfile-management.md`.
7. **Write a migration note** from `templates/migration-note.md`.
8. **Fill the PR description** from `templates/pr-description.md`.

## Common pitfalls

<Bulleted list of ecosystem-specific footguns.>

## Verifying this skill worked

<Short checklist an agent or reviewer can tick through.>
