#!/usr/bin/env bash
# Verify: the scripted proof that a change is ready for review.
#
#   1. changed files stay inside .claude/scope.txt (when it exists)
#   2. no obvious secret in added lines
#   3. the checks listed in scripts/verify.conf, in order; a line starting with
#      [profile] runs only when that profile is enabled (see profiles/README.md)
#   4. git diff --stat, for the reviewer
#
# Stops at the first failure and prints the evidence. The script, not the
# agent, says PASS. Usage: scripts/verify.sh [--base <ref>] [--profiles a,b]
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
CONF="scripts/verify.conf"
SCOPE=".claude/scope.txt"

BASE=""
PROFILES_ARG=""
while [ $# -gt 0 ]; do
  case "$1" in
    --base) BASE="${2:?--base needs a ref}"; shift 2 ;;
    --profiles) PROFILES_ARG="${2:?--profiles needs a comma list, or none}"; shift 2 ;;
    *) echo "verify: unknown argument $1" >&2; exit 2 ;;
  esac
done
if [ -z "$BASE" ]; then
  for ref in origin/main main; do
    if git rev-parse --verify --quiet "$ref" >/dev/null && [ "$(git rev-parse "$ref")" != "$(git rev-parse HEAD)" ]; then
      BASE="$(git merge-base "$ref" HEAD)"
      break
    fi
  done
fi
# Fall back to HEAD (verifies uncommitted work) or, before the first commit, the empty tree.
if [ -z "$BASE" ]; then
  if git rev-parse --verify --quiet HEAD >/dev/null; then
    BASE="HEAD"
  else
    BASE="$(git hash-object -t tree /dev/null)"
  fi
fi

fail() {
  echo "VERIFY: FAIL at $1"
  exit 1
}

echo "verify: base $BASE"

changed="$( { git diff --name-only "$BASE"; git ls-files --others --exclude-standard; } | sort -u)"

# 1. Scope
if [ -f "$SCOPE" ]; then
  out_of_scope=""
  while IFS= read -r file; do
    [ -z "$file" ] && continue
    allowed=no
    while IFS= read -r pat; do
      pat="${pat%%#*}"
      pat="$(printf '%s' "$pat" | tr -d '[:space:]')"
      [ -z "$pat" ] && continue
      if [[ "$pat" == */ ]]; then
        [[ "$file" == "$pat"* ]] && allowed=yes
      else
        # shellcheck disable=SC2053 # the pattern is intentionally a glob
        [[ "$file" == $pat ]] && allowed=yes
      fi
    done <"$SCOPE"
    [ "$allowed" = no ] && out_of_scope+="  $file"$'\n'
  done <<<"$changed"
  if [ -n "$out_of_scope" ]; then
    echo "files outside $SCOPE:"
    printf '%s' "$out_of_scope"
    fail scope
  fi
  echo "  ok    scope ($SCOPE)"
else
  echo "  skip  scope (no $SCOPE)"
fi

# 2. Secrets in added lines (a cheap net; gitleaks is the real scan)
SECRET_RE='AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36}|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{32,}|(api[_-]?key|secret|passw(or)?d|token)[A-Za-z_]*[[:space:]]*[:=][[:space:]]*["'"'"'][^"'"'"'[:space:]]{12,}["'"'"']'
added="$(git diff "$BASE" -U0 --no-color | LC_ALL=C tr -d '\000' | LC_ALL=C grep -aE '^\+[^+]' || true)"
while IFS= read -r file; do
  # untracked text files count as entirely added; binary files are skipped
  if [ -f "$file" ] && [ "$(file -b --mime-encoding "$file")" != binary ] && [ -n "$(git ls-files --others --exclude-standard -- "$file")" ]; then
    added+=$'\n'"$(LC_ALL=C sed 's/^/+/' "$file")"
  fi
done <<<"$changed"
hits="$(printf '%s\n' "$added" | LC_ALL=C grep -nE "$SECRET_RE" | grep -v 'verify:allow-secret' || true)"
if [ -n "$hits" ]; then
  echo "possible secrets in added lines (mark a false positive with 'verify:allow-secret'):"
  printf '%s\n' "$hits" | cut -c1-160 | head -n 10
  fail secrets
fi
echo "  ok    no secret pattern in added lines"

# 3. Configured checks. Active profiles: --profiles, else $PROFILES, else the
# PROFILES= line of the conf file. The core checks (no [profile] prefix) always run.
PROFILES_ACTIVE="${PROFILES_ARG:-${PROFILES:-}}"
if [ -z "$PROFILES_ACTIVE" ] && [ -f "$CONF" ]; then
  PROFILES_ACTIVE="$(sed -n 's/^PROFILES=//p' "$CONF" | tail -n 1 | tr -d '[:space:]')"
fi
PROFILES_ACTIVE=",$(printf '%s' "$PROFILES_ACTIVE" | tr -d '[:space:]'),"
if [ -f "$CONF" ]; then
  log="$(mktemp)"
  trap 'rm -f "$log"' EXIT
  while IFS= read -r line; do
    case "$line" in ''|'#'*|PROFILES=*) continue ;; esac
    profile=""
    if [[ "$line" =~ ^\[([A-Za-z0-9_-]+)\][[:space:]]*(.*)$ ]]; then
      profile="${BASH_REMATCH[1]}"
      line="${BASH_REMATCH[2]}"
      if [[ "$PROFILES_ACTIVE" != *",$profile,"* ]]; then
        echo "  skip  $(printf '%s' "${line%%|*}" | tr -d '[:space:]') (profile $profile not enabled)"
        continue
      fi
    fi
    label="$(printf '%s' "${line%%|*}" | tr -d '[:space:]')"
    cmd="${line#*|}"
    if bash -c "$cmd" >"$log" 2>&1; then
      echo "  ok    $label"
    else
      echo "  FAIL  $label:$cmd"
      tail -n 30 "$log" | sed 's/^/        /'
      fail "$label"
    fi
  done <"$CONF"
fi

# 4. What changed, for the reviewer
echo "diff --stat against $BASE:"
git diff --stat "$BASE" | tail -n 25
untracked="$(git ls-files --others --exclude-standard | wc -l | tr -d ' ')"
[ "$untracked" -gt 0 ] && echo " (plus $untracked untracked file(s))"

echo "VERIFY: PASS"
