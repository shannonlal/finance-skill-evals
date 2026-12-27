#!/bin/sh
# Runs before each commit, when Claude tries to finish, and on every pull request.
# Exit code 2 blocks the commit and sends Claude back to work.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 2
max_lines=200
failed=0
fail() { echo "$1" >&2; failed=1; }

py=python3
[ -x .venv/bin/python ] && py=.venv/bin/python

# 0. Branch rules, on your machine only. Outside contributors can name theirs freely.
branch=$(git branch --show-current 2>/dev/null)
if [ -z "$CI" ] && [ "$branch" = main ]; then
  if git rev-parse -q --verify origin/main >/dev/null; then
    [ -z "$PRE_COMMIT" ] || fail "Do not commit to main. Start a branch: git switch -c type/short-name"
    [ "$(git rev-list --count origin/main..HEAD)" -eq 0 ] ||
      fail "There are commits on main that did not go through a pull request. Move them to a branch."
  fi
elif [ -z "$CI" ] && [ -n "$branch" ]; then
  echo "$branch" | grep -Eq '^(feat|fix|refactor|docs|eval|chore)/[a-z0-9]+(-[a-z0-9]+)*$' ||
    fail "Rename the branch to type/short-name. Types: feat, fix, refactor, docs, eval, chore."
fi

# 1. The originals must stay exactly as they were published.
hashes=experiments/original/HASHES
if [ -f "$hashes" ]; then
  while read -r want file; do
    [ "$(git hash-object "$file" 2>/dev/null)" = "$want" ] ||
      fail "$file was changed or removed. Restore it with: git checkout -- $file"
  done < "$hashes"
elif [ -d experiments/original ]; then
  fail "$hashes is missing"
fi

# 2. Python: style, function size, then file size.
code=$(find plugins evals tests -name '*.py' -not -path 'evals/*/runs/*' 2>/dev/null)
if [ -n "$code" ]; then
  if "$py" -c 'import ruff, pytest' 2>/dev/null; then
    "$py" -m ruff check . >&2 || fail "ruff check failed"
    "$py" -m ruff format --check . >&2 || fail "Run: $py -m ruff format ."
  else
    fail "Tools missing. Run: $py -m pip install -r requirements-dev.txt"
  fi
  while read -r file; do
    lines=$(wc -l < "$file")
    [ "$lines" -le "$max_lines" ] ||
      fail "$file has $lines lines. The limit is $max_lines. Split it by job."
  done <<EOF
$code
EOF
fi

# 3. Each skill's tests, one skill at a time so same-named files never clash.
# A fresh cache folder, so a very recent edit is never missed.
cache=$(mktemp -d)
for dir in tests/*/; do
  [ -n "$(find "$dir" -name 'test_*.py' 2>/dev/null)" ] || continue
  PYTHONPYCACHEPREFIX="$cache" "$py" -m pytest -q "$dir" >&2 || fail "Tests failed in $dir"
done
rm -rf "$cache"

[ "$failed" -eq 0 ] || exit 2
exit 0
