# finance-skill-evals

A public finance skill moved to free public data, then evaluated for accuracy and
repeatability. Installs in Claude Code and Codex.
Building v0.1: read notes/1-SETUP.md. Evaluating it: read
notes/2-EVALUATION.md. Both are local working notes and are not committed.

## Rules
- Never edit anything in experiments/original/. It is the unmodified baseline.
- Never copy evals/, notes/ or any expected figure into a run folder, a skill
  folder or a prompt.
- A missing value is an error. Never substitute zero or an estimate.
- Filter SEC facts by `filed`, not `end`, for the as-of date.
- The SEC script returns reported figures only. It never calculates EBITDA or EV.
- Known issues in v0.1 stay until v0.2. Do not fix them early.
- Do not change scoring rules or tolerances after the full runs start.
- Never delete or silently re-run a failed run.
- No secrets, employer information or client names in the repo.
- Ask before pushing, making the repo public, or starting paid runs.

## Working style
- Small steps, one commit each, with tests.
- Show numbers before interpretation.
- Explain finance terms on first use.
- Stop at each gate in the plan file you are working from.
