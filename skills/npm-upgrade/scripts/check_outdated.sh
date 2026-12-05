#!/usr/bin/env bash
#
# check_outdated.sh — detect the Node.js package manager in use (npm, yarn,
# or pnpm) by inspecting lockfiles and the package.json "packageManager"
# field, then run that manager's outdated-dependency report.
#
# Usage:
#   ./check_outdated.sh [path-to-project]
#
# If no path is given, the current directory is used. Exits non-zero only on
# a hard failure (missing package.json, missing manager binary); a non-empty
# "outdated" result is not treated as an error.

set -uo pipefail

PROJECT_DIR="${1:-.}"

if [[ ! -d "$PROJECT_DIR" ]]; then
  echo "Error: directory not found: $PROJECT_DIR" >&2
  exit 1
fi

cd "$PROJECT_DIR" || exit 1

if [[ ! -f "package.json" ]]; then
  echo "Error: no package.json found in $(pwd) — not a Node.js project." >&2
  exit 1
fi

detect_manager_from_field() {
  # Reads the "packageManager" field (e.g. "pnpm@9.1.0") without requiring
  # jq or node to be installed — a tolerant grep/sed is sufficient here.
  local field
  field=$(grep -o '"packageManager"[[:space:]]*:[[:space:]]*"[^"]*"' package.json 2>/dev/null | head -1)
  if [[ -z "$field" ]]; then
    return 1
  fi
  if [[ "$field" == *pnpm* ]]; then
    echo "pnpm"
  elif [[ "$field" == *yarn* ]]; then
    echo "yarn"
  elif [[ "$field" == *npm* ]]; then
    echo "npm"
  else
    return 1
  fi
}

detect_manager_from_lockfile() {
  if [[ -f "pnpm-lock.yaml" ]]; then
    echo "pnpm"
  elif [[ -f "yarn.lock" ]]; then
    echo "yarn"
  elif [[ -f "package-lock.json" || -f "npm-shrinkwrap.json" ]]; then
    echo "npm"
  else
    return 1
  fi
}

MANAGER=""
if MANAGER=$(detect_manager_from_field); then
  :
elif MANAGER=$(detect_manager_from_lockfile); then
  :
else
  echo "Warning: no packageManager field and no lockfile found." >&2
  echo "Defaulting to npm. Run 'npm install' (or the equivalent for your" >&2
  echo "intended manager) first to generate a lockfile." >&2
  MANAGER="npm"
fi

echo "=== Detected package manager: $MANAGER ==="
echo "=== Project: $(pwd) ==="
echo

if ! command -v "$MANAGER" >/dev/null 2>&1; then
  echo "Error: '$MANAGER' binary not found on PATH. Install it and re-run." >&2
  exit 1
fi

case "$MANAGER" in
  npm)
    echo "--- npm outdated (table) ---"
    npm outdated || true
    echo
    echo "--- npm outdated --json (for scripts/classify_updates.py) ---"
    npm outdated --json || true
    ;;
  yarn)
    # yarn classic (v1) supports --json; yarn berry (v2+) has a different
    # "yarn outdated" (plugin-based, plain table, no built-in --json).
    YARN_VERSION=$(yarn --version 2>/dev/null || echo "unknown")
    echo "--- yarn version: $YARN_VERSION ---"
    if [[ "$YARN_VERSION" == 1.* ]]; then
      echo "--- yarn outdated --json ---"
      yarn outdated --json || true
    else
      echo "--- yarn outdated (berry; no stable built-in --json output) ---"
      yarn outdated || true
      echo
      echo "Note: yarn berry's outdated output is not stable JSON by" >&2
      echo "default. Pipe 'npm outdated --json' style data through" >&2
      echo "classify_updates.py only when using npm or yarn classic, or" >&2
      echo "install the 'yarn-plugin-outdated' plugin for structured output." >&2
    fi
    ;;
  pnpm)
    echo "--- pnpm outdated (table) ---"
    pnpm outdated || true
    echo
    echo "--- pnpm outdated --format json ---"
    pnpm outdated --format json || true
    ;;
esac

echo
echo "=== Done. A non-zero 'outdated' exit status above is normal — it" 
echo "    means outdated packages were found, not that the command failed. ==="
