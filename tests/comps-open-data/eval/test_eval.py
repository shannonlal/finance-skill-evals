import runpy
from pathlib import Path

import pytest
from inspect_ai import eval as run_eval

HERE = Path(__file__).parent
EVALS = sorted(p for p in HERE.glob("*.py") if not p.name.startswith("test_"))


@pytest.mark.parametrize("path", EVALS, ids=lambda p: p.stem)
def test_eval(path, tmp_path):
    check = runpy.run_path(str(path)).get("check")
    assert callable(check), f"{path.name} needs a check(log) function"

    logs = run_eval(str(path), log_dir=str(tmp_path), display="none")
    assert len(logs) == 1, f"{path.name} needs exactly one @task, found {len(logs)}"

    log = logs[0]
    assert log.status == "success", f"{path.name} did not finish: {log.error}"
    check(log)
