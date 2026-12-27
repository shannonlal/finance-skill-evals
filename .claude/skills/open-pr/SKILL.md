---
name: open-pr
description: Check, review and open a pull request for the current branch.
disable-model-invocation: true
metadata:
  internal: true
---

1. Confirm the branch is not main and has one purpose. If it has more, stop
   and suggest how to split it.
2. Run /simplify, then .claude/hooks/check.sh. Fix any failure.
3. Run /code-review. Fix what is real and list what you did not fix, and why.
4. Show the owner a short summary and any changed figures. Wait for an OK.
5. Push, then open the pull request using .github/pull_request_template.md.
6. Run gh pr checks --watch and report the result.
7. Stop. Never merge without the owner's OK for this pull request.
