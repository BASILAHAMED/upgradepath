# Test Fixture: Outdated npm Project

A tiny, deliberately out-of-date npm project for exercising the
`npm-upgrade` skill's scripts against real package data without needing to
find or wait for an actually-outdated real-world repo.

Pinned versions (all intentionally stale, real packages, real old version
numbers):

| Package | Pinned (old) version | Notes |
|---|---|---|
| `lodash` | 4.17.15 | long-lived utility library, many patch releases since |
| `express` | 4.17.1 | web framework; also has an available major (5.x) |
| `chalk` | 4.1.0 | terminal styling; major 5.x is ESM-only |
| `axios` | 0.21.1 | HTTP client; pre-1.0 versioning, now stable 1.x |
| `mkdirp` | 0.5.1 | legacy pre-1.0 utility, long since superseded by core `fs.mkdir` |
| `eslint` (dev) | 7.32.0 | linter; major 8.x and 9.x both released since |

## How to Use This Fixture

This directory contains `outdated-package.json` and
`outdated-package-lock.json` instead of the live `package.json` /
`package-lock.json` names, so it's never accidentally picked up as the real
project manifest by tooling run from the repo root.

To actually exercise the skill's scripts against it:

```bash
# From this directory:
cp outdated-package.json package.json
cp outdated-package-lock.json package-lock.json

# See the package-manager auto-detection + outdated report:
bash ../../scripts/check_outdated.sh .

# See the classification report (requires real network access to npm
# registry for npm itself to compute "latest" — classify_updates.py only
# needs the JSON, it does not hit the network):
npm outdated --json | python3 ../../scripts/classify_updates.py

# Or, without running npm at all, classify a canned sample directly:
python3 - <<'PY' | python3 ../../scripts/classify_updates.py
import json
print(json.dumps({
    "lodash":  {"current": "4.17.15", "wanted": "4.17.21", "latest": "4.17.21"},
    "express": {"current": "4.17.1",  "wanted": "4.21.2",  "latest": "5.1.0"},
    "chalk":   {"current": "4.1.0",   "wanted": "4.1.2",   "latest": "5.3.0"},
    "axios":   {"current": "0.21.1",  "wanted": "0.21.4",  "latest": "1.7.7"},
    "mkdirp":  {"current": "0.5.1",   "wanted": "0.5.6",   "latest": "3.0.1"},
    "eslint":  {"current": "7.32.0",  "wanted": "7.32.0",  "latest": "9.13.0"}
}))
PY

# Clean up afterwards so this directory stays a fixture, not a live project:
rm -f package.json package-lock.json
```

Verified output as of this writing (actual registry data will keep moving
forward, so treat exact version numbers as illustrative): `lodash` classifies
as a `minor` bump (safe to batch); `express`, `chalk`, `eslint`, `axios`, and
`mkdirp` all classify as `major` bumps, each flagged with the "review
changelog before upgrading" warning. `axios` and `mkdirp` get an additional
"currently pre-1.0.0" flag since both are pinned below `1.0.0` — per
`references/breaking-change-detection.md` section 2, treat any movement in a
pre-1.0 package with major-bump caution regardless of the numeric
classification.
