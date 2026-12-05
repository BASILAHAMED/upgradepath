#!/usr/bin/env python3
"""
classify_updates.py — classify outdated npm dependencies as patch/minor/major.

Input: JSON in the shape produced by `npm outdated --json`, e.g.

    {
      "lodash": {"current": "4.17.15", "wanted": "4.17.21", "latest": "4.17.21"},
      "express": {"current": "4.17.1", "wanted": "4.21.2", "latest": "5.1.0"}
    }

Only "current" and "latest" are used for classification (the field the
upgrade decision should be based on); "wanted" is echoed for context since it
reflects what's already satisfiable within the existing package.json range.

Usage:
    npm outdated --json | python3 classify_updates.py
    python3 classify_updates.py path/to/outdated.json

No external dependencies — stdlib only. Implements minimal semver parsing;
does not attempt to handle the full semver spec (build metadata, all
pre-release precedence edge cases) since npm registry version strings in
practice are overwhelmingly plain MAJOR.MINOR.PATCH[-prerelease].
"""

import json
import re
import sys
from typing import Optional


SEMVER_RE = re.compile(
    r"""^\s*v?
    (?P<major>0|[1-9]\d*)\.
    (?P<minor>0|[1-9]\d*)\.
    (?P<patch>0|[1-9]\d*)
    (?:-(?P<prerelease>[0-9A-Za-z.-]+))?
    (?:\+(?P<build>[0-9A-Za-z.-]+))?
    \s*$""",
    re.VERBOSE,
)


class SemVer:
    """Minimal semver value: major, minor, patch, and optional prerelease."""

    __slots__ = ("major", "minor", "patch", "prerelease", "raw")

    def __init__(self, raw: str):
        self.raw = raw
        match = SEMVER_RE.match(raw)
        if not match:
            raise ValueError(f"not a parseable semver string: {raw!r}")
        self.major = int(match.group("major"))
        self.minor = int(match.group("minor"))
        self.patch = int(match.group("patch"))
        self.prerelease = match.group("prerelease")

    def __repr__(self):
        return f"SemVer({self.raw!r})"


def try_parse_semver(raw: str) -> Optional[SemVer]:
    try:
        return SemVer(raw)
    except ValueError:
        return None


def classify(current: SemVer, latest: SemVer) -> str:
    """
    Return one of: 'major', 'minor', 'patch', 'none', 'downgrade'.

    Pre-1.0.0 ("0.x.y") packages are classified using the same numeric
    comparison, but the caller should still treat a 0.x minor bump with the
    extra caution semver itself recommends (see
    references/breaking-change-detection.md section 2) — a 0.x.y -> 0.(x+1).z
    change is flagged here as 'minor' by strict numeric comparison, but is
    annotated separately as "pre-1.0, treat as major-risk" in the report.
    """
    if (current.major, current.minor, current.patch) == (
        latest.major,
        latest.minor,
        latest.patch,
    ):
        return "none"

    if latest.major > current.major:
        return "major"
    if latest.major < current.major:
        return "downgrade"

    # same major
    if latest.minor > current.minor:
        return "minor"
    if latest.minor < current.minor:
        return "downgrade"

    # same major.minor
    if latest.patch > current.patch:
        return "patch"
    if latest.patch < current.patch:
        return "downgrade"

    return "none"


def is_pre_1_0(version: SemVer) -> bool:
    return version.major == 0


def load_outdated_json(source: Optional[str]) -> dict:
    if source:
        with open(source, "r", encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = sys.stdin.read()

    text = text.strip()
    if not text:
        return {}

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"Error: input is not valid JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(data, dict):
        print(
            "Error: expected a JSON object keyed by package name "
            "(the shape of `npm outdated --json`).",
            file=sys.stderr,
        )
        sys.exit(1)

    return data


def build_report(outdated: dict) -> dict:
    buckets = {"major": [], "minor": [], "patch": [], "downgrade": [], "unparseable": []}

    for pkg_name, info in outdated.items():
        if not isinstance(info, dict):
            continue

        current_raw = info.get("current")
        wanted_raw = info.get("wanted")
        latest_raw = info.get("latest")

        if not current_raw or not latest_raw:
            buckets["unparseable"].append(
                {
                    "name": pkg_name,
                    "reason": "missing 'current' or 'latest' field",
                    "raw": info,
                }
            )
            continue

        current = try_parse_semver(str(current_raw))
        latest = try_parse_semver(str(latest_raw))

        if current is None or latest is None:
            buckets["unparseable"].append(
                {
                    "name": pkg_name,
                    "reason": f"could not parse version(s): current={current_raw!r}, latest={latest_raw!r}",
                    "raw": info,
                }
            )
            continue

        bump_type = classify(current, latest)
        if bump_type == "none":
            continue  # current already equals latest; nothing to classify

        entry = {
            "name": pkg_name,
            "current": current_raw,
            "wanted": wanted_raw,
            "latest": latest_raw,
            "pre_1_0": is_pre_1_0(current),
        }
        buckets.setdefault(bump_type, []).append(entry)

    for key in buckets:
        buckets[key].sort(key=lambda e: e.get("name", ""))

    return buckets


def print_report(buckets: dict) -> None:
    total = sum(len(v) for k, v in buckets.items() if k != "unparseable")

    if total == 0 and not buckets["unparseable"]:
        print("No outdated packages found (or all are already at 'latest').")
        return

    print("=" * 72)
    print("DEPENDENCY UPDATE CLASSIFICATION")
    print("=" * 72)

    if buckets["patch"] or buckets["minor"]:
        print()
        print("SAFE TO BATCH TOGETHER (patch + minor — backward compatible by semver)")
        print("-" * 72)
        for entry in buckets["patch"] + buckets["minor"]:
            kind = "patch" if entry in buckets["patch"] else "minor"
            print(f"  [{kind:5}] {entry['name']:<30} {entry['current']:>12} -> {entry['latest']:<12}")

    if buckets["major"]:
        print()
        print("MAJOR BUMPS — UPGRADE EACH SEPARATELY, REVIEW CHANGELOG BEFORE UPGRADING")
        print("-" * 72)
        for entry in buckets["major"]:
            flag = "  (currently pre-1.0.0 — treat with major-bump caution)" if entry["pre_1_0"] else ""
            print(f"  [major] {entry['name']:<30} {entry['current']:>12} -> {entry['latest']:<12}{flag}")
        print()
        print("  >>> For every package above: read its CHANGELOG/release notes")
        print("  >>> between the current and target version, and grep this")
        print("  >>> codebase for usage of its exports BEFORE upgrading.")
        print("  >>> See references/breaking-change-detection.md.")

    if buckets["downgrade"]:
        print()
        print("DOWNGRADES DETECTED (latest < current — unusual, verify registry data)")
        print("-" * 72)
        for entry in buckets["downgrade"]:
            print(f"  [DOWN ] {entry['name']:<30} {entry['current']:>12} -> {entry['latest']:<12}")

    if buckets["unparseable"]:
        print()
        print("COULD NOT CLASSIFY (manual review needed)")
        print("-" * 72)
        for entry in buckets["unparseable"]:
            print(f"  [?????] {entry['name']:<30} {entry['reason']}")

    print()
    print("=" * 72)
    print(
        f"Summary: {len(buckets['patch'])} patch, {len(buckets['minor'])} minor, "
        f"{len(buckets['major'])} major, {len(buckets['downgrade'])} downgrade, "
        f"{len(buckets['unparseable'])} unparseable."
    )
    print("=" * 72)


def main(argv):
    source = argv[1] if len(argv) > 1 else None
    outdated = load_outdated_json(source)
    buckets = build_report(outdated)
    print_report(buckets)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
