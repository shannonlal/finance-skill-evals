#!/bin/sh
# Runs when Claude tries to finish. Exit code 2 sends it back to work.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 2

# The original skill must stay exactly as Anthropic published it.
f=experiments/original/comps-analysis/SKILL.md
if [ -f "$f" ] && [ "$(git hash-object "$f")" != "8eea74c4f9c91e449657ca51d8e2c7f106f601dd" ]; then
  echo "$f was changed. Restore it with: git checkout -- $f" >&2
  exit 2
fi

# Run the tests, once there are some.
if ls tests/test_*.py >/dev/null 2>&1; then
  # A fresh cache folder, so a very recent edit is never missed.
  cache=$(mktemp -d)
  PYTHONPYCACHEPREFIX="$cache" python3 -m unittest discover -s tests >&2
  result=$?
  rm -rf "$cache"
  [ "$result" -eq 0 ] || exit 2
fi
exit 0
