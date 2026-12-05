#!/usr/bin/env python3
"""classify_updates.py — classify outdated Python packages as patch/minor/major.

Consumes the JSON shape produced by `pip list --outdated --format=json`:

    [{"name": "requests", "version": "2.28.0", "latest_version": "2.32.3",
      "latest_filetype": "wheel"}, ...]

Implements a minimal, dependency-free PEP 440 release-segment comparator
(no `packaging` library) — good enough to classify the common case of
comparing two release versions. It does not implement the full PEP 440
grammar (local version identifiers, epoch edge cases beyond basic support).

Usage:
    pip list --outdated --format=json | python3 classify_updates.py
    python3 classify_updates.py outdated.json
"""

from __future__ import annotations

import json
import re
import sys
from typing import Optional


_VERSION_RE = re.compile(
    r"""
    ^\s*
    (?:(?P<epoch>[0-9]+)!)?                      # epoch, e.g. "1!"
    (?P<release>[0-9]+(?:\.[0-9]+)*)             # release segment, e.g. "2.31.0"
    (?:
        [-_.]?(?P<pre_label>a|b|c|rc|alpha|beta|pre|preview)
        [-_.]?(?P<pre_num>[0-9]*)
    )?
    (?:[-_.]?post(?:[-_.]?(?P<post_num>[0-9]*)))?
    (?:[-_.]?dev(?:[-_.]?(?P<dev_num>[0-9]*)))?
    \s*$
    """,
    re.VERBOSE | re.IGNORECASE,
)

_PRE_LABEL_RANK = {
    "a": 0, "alpha": 0,
    "b": 1, "beta": 1,
    "c": 2, "rc": 2, "pre": 2, "preview": 2,
}


class ParsedVersion:
    """Minimal PEP-440-aware parsed version for comparison and bump classification."""

    def __init__(self, raw: str):
        self.raw = raw
        match = _VERSION_RE.match(raw.strip())
        if not match:
            # Fall back to treating the whole string as a single opaque release
            # segment component so comparison degrades gracefully instead of
            # crashing on unusual/local version strings.
            self.epoch = 0
            self.release = (0,)
            self.pre: Optional[tuple] = None
            self.post: Optional[int] = None
            self.dev: Optional[int] = None
            self._opaque = raw.strip()
            return

        self._opaque = None
        self.epoch = int(match.group("epoch") or 0)
        self.release = tuple(int(p) for p in match.group("release").split("."))

        pre_label = match.group("pre_label")
        if pre_label:
            rank = _PRE_LABEL_RANK.get(pre_label.lower(), 0)
            pre_num = match.group("pre_num")
            self.pre = (rank, int(pre_num) if pre_num else 0)
        else:
            self.pre = None

        post_num = match.group("post_num")
        # The group only exists if "post" literally matched; distinguish
        # "no post segment" from "post with no number" (defaults to 0).
        self.post = None
        if "post" in raw.lower():
            self.post = int(post_num) if post_num else 0

        dev_num = match.group("dev_num")
        self.dev = None
        if "dev" in raw.lower():
            self.dev = int(dev_num) if dev_num else 0

    def sort_key(self):
        # Pad release tuples to equal length for comparison (2.3 vs 2.3.1).
        release = self.release
        # Pre-releases sort below the final release; absence of pre/dev
        # sorts as "infinitely after" any pre-release of the same release.
        pre_key = self.pre if self.pre is not None else (99, 0)
        post_key = self.post if self.post is not None else -1
        dev_key = self.dev if self.dev is not None else 99999999
        return (self.epoch, release, pre_key, post_key, dev_key)

    def __repr__(self):
        return f"ParsedVersion({self.raw!r})"


def _pad(a: tuple, b: tuple):
    """Zero-pad two release tuples to equal length for positional comparison."""
    length = max(len(a), len(b))
    return a + (0,) * (length - len(a)), b + (0,) * (length - len(b))


def classify_bump(old_raw: str, new_raw: str) -> str:
    """Classify the version bump from old_raw to new_raw.

    Returns one of: "major", "minor", "patch", "pre/post/dev-only", "downgrade", "unchanged".

    Classification is based on the first index where the zero-padded release
    segments differ: index 0 -> major, index 1 -> minor, index 2+ -> patch.
    If the release segments are identical, the difference is only in
    epoch/pre/post/dev metadata.
    """
    old = ParsedVersion(old_raw)
    new = ParsedVersion(new_raw)

    if new.sort_key() < old.sort_key():
        return "downgrade"
    if new.sort_key() == old.sort_key():
        return "unchanged"

    if new.epoch != old.epoch:
        return "major"

    old_release, new_release = _pad(old.release, new.release)
    if old_release == new_release:
        return "pre/post/dev-only"

    for i in range(len(old_release)):
        if old_release[i] != new_release[i]:
            if i == 0:
                return "major"
            if i == 1:
                return "minor"
            return "patch"
    return "patch"


def is_pre_1_0(version_raw: str) -> bool:
    v = ParsedVersion(version_raw)
    return len(v.release) > 0 and v.release[0] == 0


def load_entries(source) -> list:
    text = source.read()
    if not text.strip():
        return []
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("expected a JSON list of {name, version, latest_version} objects")
    return data


def main(argv: list) -> int:
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0

    if len(argv) > 1:
        try:
            with open(argv[1], "r", encoding="utf-8") as f:
                entries = load_entries(f)
        except FileNotFoundError:
            print(f"error: file not found: {argv[1]}", file=sys.stderr)
            return 1
    else:
        if sys.stdin.isatty():
            print(
                "error: no input file given and stdin is a terminal.\n"
                "usage: pip list --outdated --format=json | python3 classify_updates.py\n"
                "       python3 classify_updates.py outdated.json",
                file=sys.stderr,
            )
            return 1
        entries = load_entries(sys.stdin)

    if not entries:
        print("No outdated packages found (empty input).")
        return 0

    buckets = {"major": [], "minor": [], "patch": [], "other": []}

    for entry in entries:
        name = entry.get("name", "<unknown>")
        current = entry.get("version", "0")
        latest = entry.get("latest_version") or entry.get("latest", "0")

        bump = classify_bump(current, latest)
        pre_1_0_flag = is_pre_1_0(current)

        record = {
            "name": name,
            "current": current,
            "latest": latest,
            "bump": bump,
            "pre_1_0": pre_1_0_flag,
        }

        if bump == "major":
            buckets["major"].append(record)
        elif bump == "minor":
            buckets["minor"].append(record)
        elif bump == "patch":
            buckets["patch"].append(record)
        else:
            buckets["other"].append(record)

    total = sum(len(v) for v in buckets.values())
    print(f"Classified {total} outdated package(s)\n")

    def print_bucket(title: str, records: list, flag_review: bool = False):
        if not records:
            return
        print(f"## {title} ({len(records)})")
        for r in sorted(records, key=lambda x: x["name"].lower()):
            marker = ""
            if flag_review:
                marker = "  [REVIEW CHANGELOG BEFORE UPGRADING]"
            elif r["bump"] == "minor" and r["pre_1_0"]:
                marker = "  [pre-1.0 minor bump — treat as breaking, review changelog]"
            print(f"  {r['name']:<30} {r['current']:<15} -> {r['latest']:<15}{marker}")
        print()

    print_bucket("MAJOR bumps", buckets["major"], flag_review=True)
    print_bucket("MINOR bumps", buckets["minor"])
    print_bucket("PATCH bumps", buckets["patch"])
    print_bucket("Other (pre/post/dev-only, downgrades, unchanged)", buckets["other"])

    major_count = len(buckets["major"])
    pre_1_0_minor_count = sum(1 for r in buckets["minor"] if r["pre_1_0"])
    if major_count or pre_1_0_minor_count:
        print(
            f"=> {major_count} major bump(s) and {pre_1_0_minor_count} pre-1.0 minor bump(s) "
            "need changelog review before upgrading. See references/breaking-change-detection.md."
        )
    else:
        print("=> No major or pre-1.0 minor bumps detected; patch/minor upgrades are lower risk "
              "but should still run the test suite after upgrading.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
