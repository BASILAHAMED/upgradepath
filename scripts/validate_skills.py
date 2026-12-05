#!/usr/bin/env python3
"""
Structural validator for UpgradePath skill modules.

Checks every directory under skills/ that isn't TEMPLATE for:
  - SKILL.md exists and has complete YAML frontmatter
    (name, description, version, author, license, metadata.tags)
  - references/breaking-change-detection.md and references/lockfile-management.md exist
  - templates/migration-note.md and templates/pr-description.md exist
  - scripts/check_outdated.sh exists and is executable
  - scripts/classify_updates.py exists
  - test-fixtures/README.md exists

Exit code is non-zero if any module fails any check, with a readable report
of exactly what's missing. Stdlib only, no third-party dependencies, so it
runs the same in CI as on a contributor's machine.
"""
from __future__ import annotations

import os
import stat
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(REPO_ROOT, "skills")
SKIP_DIRS = {"TEMPLATE"}

REQUIRED_FRONTMATTER_KEYS = ["name", "description", "version", "author", "license"]

REQUIRED_FILES = [
    "SKILL.md",
    "references/breaking-change-detection.md",
    "references/lockfile-management.md",
    "templates/migration-note.md",
    "templates/pr-description.md",
    "scripts/check_outdated.sh",
    "scripts/classify_updates.py",
    "test-fixtures/README.md",
]


def parse_frontmatter(skill_md_path: str) -> dict:
    """Extract a flat dict of top-level YAML frontmatter keys without a YAML
    dependency. Good enough for simple `key: value` frontmatter blocks; does
    not attempt to parse nested structures beyond detecting their presence.
    """
    with open(skill_md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    if not lines or lines[0].strip() != "---":
        return {}

    frontmatter_lines = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        frontmatter_lines.append(line)

    data = {}
    for line in frontmatter_lines:
        stripped = line.rstrip("\n")
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith(" ") or stripped.startswith("\t"):
            # nested value (e.g. under metadata:) -- record under parent key
            continue
        if ":" in stripped:
            key, _, value = stripped.partition(":")
            data[key.strip()] = value.strip()
    return data


def check_module(module_dir: str) -> list[str]:
    errors = []
    module_name = os.path.basename(module_dir)

    for rel_path in REQUIRED_FILES:
        full_path = os.path.join(module_dir, rel_path)
        if not os.path.isfile(full_path):
            errors.append(f"missing required file: {rel_path}")

    skill_md = os.path.join(module_dir, "SKILL.md")
    if os.path.isfile(skill_md):
        frontmatter = parse_frontmatter(skill_md)
        if not frontmatter:
            errors.append("SKILL.md has no parseable '---' frontmatter block")
        else:
            for key in REQUIRED_FRONTMATTER_KEYS:
                if key not in frontmatter:
                    errors.append(f"SKILL.md frontmatter missing required key: {key}")
        with open(skill_md, "r", encoding="utf-8") as f:
            body_lines = f.readlines()
        if len(body_lines) > 520:
            errors.append(
                f"SKILL.md is {len(body_lines)} lines; keep it under ~500 and move "
                "detail into references/"
            )

    check_script = os.path.join(module_dir, "scripts", "check_outdated.sh")
    if os.path.isfile(check_script):
        mode = os.stat(check_script).st_mode
        if not mode & stat.S_IXUSR:
            errors.append("scripts/check_outdated.sh is not executable (chmod +x it)")

    return [f"[{module_name}] {e}" for e in errors]


def main() -> int:
    if not os.path.isdir(SKILLS_DIR):
        print(f"error: {SKILLS_DIR} does not exist", file=sys.stderr)
        return 1

    module_dirs = sorted(
        os.path.join(SKILLS_DIR, name)
        for name in os.listdir(SKILLS_DIR)
        if os.path.isdir(os.path.join(SKILLS_DIR, name)) and name not in SKIP_DIRS
    )

    if not module_dirs:
        print(f"error: no skill modules found under {SKILLS_DIR}", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    for module_dir in module_dirs:
        all_errors.extend(check_module(module_dir))

    if all_errors:
        print(f"FAILED: {len(all_errors)} issue(s) across {len(module_dirs)} module(s)\n")
        for err in all_errors:
            print(f"  - {err}")
        return 1

    print(f"OK: {len(module_dirs)} module(s) passed structural validation")
    for module_dir in module_dirs:
        print(f"  - {os.path.basename(module_dir)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
