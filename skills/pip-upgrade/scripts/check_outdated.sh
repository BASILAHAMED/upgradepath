#!/usr/bin/env bash
# check_outdated.sh — detect the Python dependency manager in use and run
# the matching "what's outdated" command, printing a clean summary.
#
# Usage: ./check_outdated.sh [project-dir]
#   project-dir defaults to the current directory.
#
# Handles missing files and missing tools gracefully: it never aborts the
# whole run just because one check isn't applicable or one CLI is absent.

set -uo pipefail

PROJECT_DIR="${1:-.}"

if [[ ! -d "$PROJECT_DIR" ]]; then
    echo "error: directory not found: $PROJECT_DIR" >&2
    exit 1
fi

cd "$PROJECT_DIR" || exit 1

echo "== pip-upgrade: dependency manager detection =="
echo "project dir: $(pwd)"
echo

HAS_PYPROJECT=0
HAS_POETRY_SECTION=0
HAS_PDM_SECTION=0
HAS_REQ_IN=0
HAS_REQ_TXT=0

[[ -f "pyproject.toml" ]] && HAS_PYPROJECT=1
[[ -f "requirements.in" ]] && HAS_REQ_IN=1
[[ -f "requirements.txt" ]] && HAS_REQ_TXT=1

if [[ "$HAS_PYPROJECT" -eq 1 ]]; then
    if grep -q '^\[tool\.poetry\]' pyproject.toml 2>/dev/null; then
        HAS_POETRY_SECTION=1
    fi
    if grep -q '^\[tool\.pdm\]' pyproject.toml 2>/dev/null; then
        HAS_PDM_SECTION=1
    fi
fi

detect_manager() {
    if [[ "$HAS_POETRY_SECTION" -eq 1 ]]; then
        echo "poetry"
    elif [[ "$HAS_PDM_SECTION" -eq 1 ]]; then
        echo "pdm"
    elif [[ "$HAS_REQ_IN" -eq 1 ]]; then
        echo "pip-tools"
    elif [[ "$HAS_REQ_TXT" -eq 1 ]]; then
        echo "pip"
    else
        echo "unknown"
    fi
}

MANAGER="$(detect_manager)"
echo "detected manager: $MANAGER"
echo

case "$MANAGER" in
    poetry)
        echo "-- pyproject.toml has [tool.poetry] --"
        if command -v poetry >/dev/null 2>&1; then
            echo "running: poetry show --outdated"
            if ! poetry show --outdated; then
                echo "warning: 'poetry show --outdated' failed (lock out of date? run 'poetry lock' first)" >&2
            fi
        else
            echo "warning: 'poetry' CLI not found on PATH; install with 'pipx install poetry' or see https://python-poetry.org/docs/#installation" >&2
        fi
        ;;

    pdm)
        echo "-- pyproject.toml has [tool.pdm] --"
        if command -v pdm >/dev/null 2>&1; then
            echo "running: pdm update --dry-run --unconstrained"
            if ! pdm update --dry-run --unconstrained; then
                echo "warning: 'pdm update --dry-run' failed" >&2
            fi
        else
            echo "warning: 'pdm' CLI not found on PATH; install with 'pipx install pdm' or see https://pdm-project.org/" >&2
        fi
        ;;

    pip-tools)
        echo "-- requirements.in found (pip-tools project) --"
        echo "source file:   requirements.in"
        [[ "$HAS_REQ_TXT" -eq 1 ]] && echo "compiled file: requirements.txt"
        if command -v pip >/dev/null 2>&1; then
            echo "running: pip list --outdated --format=json"
            if ! pip list --outdated --format=json; then
                echo "warning: 'pip list --outdated' failed" >&2
            fi
        else
            echo "warning: 'pip' not found on PATH" >&2
        fi
        if ! command -v pip-compile >/dev/null 2>&1; then
            echo "note: 'pip-compile' not found; install with 'pip install pip-tools' to recompile after upgrading" >&2
        fi
        ;;

    pip)
        echo "-- requirements.txt found, no requirements.in (plain pip project) --"
        if command -v pip >/dev/null 2>&1; then
            echo "running: pip list --outdated --format=json"
            if ! pip list --outdated --format=json; then
                echo "warning: 'pip list --outdated' failed" >&2
            fi
        else
            echo "warning: 'pip' not found on PATH" >&2
        fi
        ;;

    unknown)
        echo "no requirements.txt, requirements.in, or pyproject.toml found."
        echo "nothing to check — is this a Python project with managed dependencies?"
        exit 0
        ;;
esac

echo
echo "== done =="
