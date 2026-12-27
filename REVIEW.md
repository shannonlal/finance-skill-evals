# Review instructions

## What Important means here

A wrong number, or a user being misled about a number:

- A missing or failed value that becomes zero, blank or a guess
- Data filed after the as-of date being used
- The wrong period, unit or scale, such as thousands read as millions
- A figure with no filing behind it
- A definition changed in code but not in the skill's instructions, or the reverse
- A skill that needs a file outside its own plugin folder
- The answer key, past results or an expected figure reaching a test run
- A key, email address, employer or client name in the repo

## Always check

- New behaviour has a test, and its expected value does not come from the code
- No test was weakened, skipped or deleted to make the change pass
- Changes to a released skill update the version in both plugin.json files

## Do not report

- Style, formatting, function size or file size. check.sh covers them
- Anything in experiments/original/ or evals/*/runs/

Report at most five Nits.
