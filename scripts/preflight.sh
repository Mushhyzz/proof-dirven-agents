#!/usr/bin/env bash
# Preflight: is the environment fit for an agent to start a card?
#
# A red preflight means "environment blocked", not "card failed": do not spend
# an agent attempt, fix the environment (or wait) and run it again.
#
# Usage: scripts/preflight.sh [config]   (default config: scripts/preflight.conf)
# Exit:  0 ready, 1 blocked (the reason is printed).
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$ROOT" ]; then
  echo "preflight: BLOCKED - not inside a git repository" >&2
  exit 1
fi
cd "$ROOT"
CONF="${1:-scripts/preflight.conf}"

conf() { # conf KEY DEFAULT : read KEY=VALUE from the config without executing it
  local value=""
  if [ -f "$CONF" ]; then
    value="$(grep -E "^[[:space:]]*$1=" "$CONF" | tail -n 1 | sed -E "s/^[[:space:]]*$1=//")" || true
  fi
  printf '%s' "${value:-$2}"
}

REQUIRED_TOOLS="$(conf REQUIRED_TOOLS "git")"
MIN_FREE_MB="$(conf MIN_FREE_MB 1024)"
REQUIRE_CLEAN="$(conf REQUIRE_CLEAN warn)"
BASE_TEST_CMD="$(conf BASE_TEST_CMD "")"

status=0
ok() { printf '  ok    %s\n' "$1"; }
warn() { printf '  warn  %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; status=1; }

echo "preflight: $ROOT"

# 1. STOP file: a human asked every agent to stop. Never removed by a script.
if [ -e STOP ]; then
  bad "STOP file present: no agent work until a human removes it"
else
  ok "no STOP file"
fi

# 2. Working tree
if [ -z "$(git status --porcelain)" ]; then
  ok "working tree clean"
else
  case "$REQUIRE_CLEAN" in
    yes) bad "working tree has uncommitted changes (git status)" ;;
    no) ;;
    *) warn "working tree has uncommitted changes" ;;
  esac
fi

# 3. Disk space
free_kb="$(df -Pk . | awk 'NR==2 {print $4}')"
free_mb=$((free_kb / 1024))
if [ "$free_mb" -ge "$MIN_FREE_MB" ]; then
  ok "disk: ${free_mb} MB free (minimum ${MIN_FREE_MB})"
else
  bad "disk: ${free_mb} MB free, below ${MIN_FREE_MB} MB"
fi

# 4. Required tools
read -r -a tools <<<"$REQUIRED_TOOLS"
for tool in "${tools[@]}"; do
  if command -v "$tool" >/dev/null 2>&1; then
    ok "tool: $tool"
  else
    bad "tool missing: $tool"
  fi
done

# 5. Base tests green (only if everything above passed: no point otherwise)
if [ -n "$BASE_TEST_CMD" ] && [ "$status" -eq 0 ]; then
  log="$(mktemp)"
  if bash -c "$BASE_TEST_CMD" >"$log" 2>&1; then
    ok "base tests green: $BASE_TEST_CMD"
  else
    bad "base tests red: $BASE_TEST_CMD (last lines below)"
    tail -n 20 "$log" | sed 's/^/        /'
  fi
  rm -f "$log"
fi

if [ "$status" -eq 0 ]; then
  echo "preflight: READY"
else
  echo "preflight: BLOCKED (environment problem, not a card failure)"
fi
exit "$status"
