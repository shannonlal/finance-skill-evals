# finance-skill-evals

A public finance skill moved to free public data, then evaluated for accuracy and
repeatability. Installs in Claude Code and Codex.

## Commands
- Run all tests: python3 -m unittest discover -s tests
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
