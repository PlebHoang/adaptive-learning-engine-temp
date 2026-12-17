#!/usr/bin/env bash
# Clean-room one-command verification gate for learning-engine.
# Runs with isolated HOME so zero machine-local dotfiles or API keys are ever relied upon.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROFILE="${1:-$ROOT/examples/co583-or.json}"
CLEAN_HOME="$(mktemp -d /tmp/le_clean_home.XXXXXX)"
trap 'rm -rf "$CLEAN_HOME"' EXIT

echo "=== 1/3 Validating Embedded Engine Starter Profile ==="
HOME="$CLEAN_HOME" python3 "$ROOT/verify/verify_profile.py" --from-html "$ROOT/engine/index.html"

echo "=== 2/3 Auditing Target Profile (Schema + Math Truth + Psychometrics) ==="
HOME="$CLEAN_HOME" python3 "$ROOT/verify/verify_profile.py" "$PROFILE"

echo "=== 3/3 Running Playwright Desktop/Mobile + BBox Collision + WCAG Contrast + Hot-Reload ==="
# Preserve Playwright browser cache & user-installed Python site-packages while keeping HOME sterile
PW_CACHE="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
PY_BASE="${PYTHONUSERBASE:-$HOME/.local}"
HOME="$CLEAN_HOME" PYTHONUSERBASE="$PY_BASE" PLAYWRIGHT_BROWSERS_PATH="$PW_CACHE" python3 "$ROOT/verify/verify_app.py" "$PROFILE"

echo "=== ALL CLEAN-ROOM SELF-AUDIT GATES PASSED ==="
