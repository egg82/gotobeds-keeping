#!/usr/bin/env bash
# Every structural gate in docs/engineering/writing-code.md's "Structural gates" table, plus CI's pyright, in one
# command; exits 1 if any fails. The Python gates are app/tests/gates/, so a gate added there runs here without editing
# this file.
#
#   PATH=<venv>/bin:$PATH app/tools/gates.sh      # from anywhere; needs app/requirements-dev.txt and `npm ci` in app/client
set -uo pipefail

APP=$(cd "$(dirname "$0")/.." && pwd)
cd "$APP" || exit 1

failed=()
step() {
  local name=$1
  shift
  echo "== $name"
  "$@" || failed+=("$name")
}

step "python gates" python -m pytest -q -rs tests/gates
step "pyright" pyright
step "client typecheck" bash -c 'cd client && npm run typecheck --silent'
step "client (tests and function-size gate)" bash -c 'cd client && npm test --silent'

if [ ${#failed[@]} -gt 0 ]; then
  echo "GATES FAILED: ${failed[*]}" >&2
  exit 1
fi
echo "all gates passed"
