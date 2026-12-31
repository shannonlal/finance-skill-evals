# finance-skill-evals

A public finance skill moved to free public data, then evaluated for accuracy and
repeatability. Installs in Claude Code and Codex.

## Commands
- Set up: python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt && .venv/bin/python -m pre_commit install
- Test one skill: .venv/bin/python -m pytest tests/comps-open-data
- Fix style: .venv/bin/python -m ruff check --fix . && .venv/bin/python -m ruff format .
- Check everything: .claude/hooks/check.sh
- Check the plugin files: claude plugin validate .
- SEC requests need SEC_USER_AGENT set to "Name email". See .env.example

## Rules
- experiments/original/ is the unmodified baseline. Never edit it.
- A missing value is an error. Never substitute zero or an estimate.
- Filter SEC facts by `filed`, not `end`, for the as-of date.
- The SEC script returns reported figures only. It never calculates EBITDA or EV.
- Known issues in v0.1 stay until v0.2. Do not fix them early.
- Never copy evals/ or any expected figure into a run folder, a skill folder or
  a prompt.
- Do not change scoring rules or tolerances after the full runs start.
- Never delete or silently re-run a failed run.
- No secrets, employer information or client names in the repo.

## Python
- Python 3.11+. Shipped scripts use the standard library only. pytest and ruff are
  for development.
- Limits: 200 lines a file, 25 statements, 8 branches and 5 arguments a function,
  100 characters a line. When a limit bites, split by job. Do not raise a limit or
  silence a rule without asking.
- One job per file. Functions that calculate take data in and return a value. They
  do not download, print, or read files or environment variables.
- Type hints on public functions. A one-line docstring where the name is not enough.
  Comments say why, not what.
- Raise clear errors that name the company, figure and dates. Never catch an error
  and return zero, None or a guess:
  `raise LookupError(f"{ticker} {figure}: nothing for {start} to {end} filed by {asof}")`
- Build only what is needed now. No base classes, plug-in systems or unused settings.

## Tests
- pytest, in tests/<skill>/unit/test_<module>.py. Run one file while you work and
  check.sh before you finish.
- Work in this order: write the test, run it, see it fail for the right reason, write
  the least code that passes, then tidy. Do this for new behaviour and every bug.
- Work out expected values by hand or from a filing, never from the code's output.
  Show the sum in a comment. Name the filing for a real figure.
- Use made-up numbers small enough to check in your head. Real SEC data goes in
  tests/<skill>/unit/data/, trimmed to the tags needed.
- Test the failures as well as the normal case: missing period, stale tag, filing
  after the as-of date, restated figure, wrong duration.
- One behaviour per test, named for what should happen. Use parametrize for the same
  check on several inputs.
- Test results, not internals. Mock only the call to SEC. No network: conftest.py
  blocks it.
- Never weaken, skip or delete a test to make it pass. If it is wrong, say so.
- Commit tests together with the code that makes them pass. Never skip the commit
  check with --no-verify or -n. If it fails, fix the cause.

```python
def test_ltm_is_year_plus_this_half_minus_last_half():
    assert ltm(FACTS, "2026-06-30", asof="2026-09-30") == 115  # 100 + 60 - 45


def test_a_missing_half_year_is_an_error_not_a_zero():
    with pytest.raises(LookupError, match="2026-06-30"):
        ltm([YEAR], "2026-06-30", asof="2026-09-30")
```

## Branches, commits and pull requests
- Never commit to main. Start from an up-to-date main, on a branch named
  type/short-name. Types: feat, fix, refactor, docs, eval, chore.
- One change per commit, with its tests. Keep tidy-ups separate.
- First line: an instruction, about 60 characters or less, starting with the skill's
  name if it affects one skill. Body: why, and the source for any changed figure.
- One purpose per pull request, under about 300 changed lines. Split it if it grows.
- Before a pull request, run check.sh and /code-review. Fill in the template.
- Never merge without the owner's OK for that pull request. Squash and merge.
- Everything on GitHub is public: no private plans, employer details or emails.
