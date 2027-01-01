"""Ask a real AI the questions in this folder. This costs money."""

import runpy
import sys
from pathlib import Path

from inspect_ai import eval as run_eval

MODEL = "anthropic/claude-haiku-5-5"
RUNS = 5

failed = False
for path in sorted(Path(__file__).parent.glob("step*.py")):
    check = runpy.run_path(str(path))["check"]
    log = run_eval(str(path), model=MODEL, epochs=RUNS, display="none")[0]
    try:
        assert log.status == "success", f"did not finish: {log.error}"
        check(log)
        print(f"PASS {path.stem}")
    except AssertionError as problem:
        print(f"FAIL {path.stem}: {problem}")
        failed = True

sys.exit(1 if failed else 0)
