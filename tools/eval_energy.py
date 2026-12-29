"""Run a dispatch tool on every verifier day and run the task's tests on its plans.

Usage: python tools/eval_energy.py <app_root> [--quiet]
<app_root> holds dispatch.py and planner/ (e.g. tasks/energy-centre-dispatch/solution/app).
Runs the tool twice on each day, as the verifier does: a run that exits with an error or
takes longer than ECD_RUN_TIMEOUT seconds (150, as in the verifier) gives no plan, only the
reason. Prints one line per test with the days it failed on. Exits with status 0 if every run
and test passed, 1 if any failed, and 2 if the answer could not be graded: no dispatch.py, a day
the reference model cannot read, a bad ECD_RUN_TIMEOUT, or tests that did not all run.
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK = Path(os.environ.get("ECD_TASK", ROOT / "tasks" / "energy-centre-dispatch")).resolve()
sys.path.insert(0, str(TASK / "tests"))
from reference import Day  # noqa: E402

DAYS = ["visible", "h1", "h2", "h3", "h4"]
# The tests in test_plans.py. Each runs once per day, 55 in all.
TESTS = ["test_plan_covers_the_day", "test_units_within_ratings_and_availability", "test_electricity_balance",
         "test_heat_balance", "test_cooling_balance", "test_cooling_towers", "test_connection_limits",
         "test_reported_gas_and_cost", "test_reported_import_export_and_grid_flags",
         "test_same_plan_every_time", "test_least_cost"]


class GradingError(RuntimeError):
    """The tests did not run in full, so the result says nothing about the answer."""


def evaluate(app: Path, quiet: bool = False, timeout: float | None = None) -> dict:
    if not (app / "dispatch.py").is_file():
        raise GradingError(f"no dispatch.py in {app}")
    if timeout is None:
        timeout = float(os.environ.get("ECD_RUN_TIMEOUT", "150"))
    if not (math.isfinite(timeout) and timeout > 0):
        raise GradingError(f"the time limit must be a positive number of seconds, not {timeout}")
    for d in DAYS:
        try:
            Day(TASK / "tests" / "days" / d)
        except Exception as exc:
            raise GradingError(f"the reference model cannot read day {d}: {exc!r}") from exc
    with tempfile.TemporaryDirectory() as tmp:
        plans = Path(tmp) / "plans"
        plans.mkdir()
        errors = {}
        for d in DAYS:
            for name in [d, f"{d}.rerun"]:
                out = plans / f"{name}.json"
                try:
                    r = subprocess.run([sys.executable, str(app / "dispatch.py"), "--data",
                                        str(TASK / "tests" / "days" / d), "--output", str(out)],
                                       capture_output=True, text=True, timeout=timeout,
                                       start_new_session=True)
                    if r.returncode != 0:
                        last = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ""
                        errors[name] = f"exit {r.returncode}" + (f": {last}" if last else "")
                except subprocess.TimeoutExpired:
                    errors[name] = "timed out"
                if name in errors:
                    out.unlink(missing_ok=True)
                    (plans / f"{name}.error").write_text(errors[name] + "\n")
        report = Path(tmp) / "report.xml"
        env = dict(os.environ, PLANS_DIR=str(plans))
        run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}",
                              str(TASK / "tests" / "test_plans.py")], cwd=TASK / "tests", env=env,
                             capture_output=True, text=True)
        if run.returncode not in (0, 1) or not report.is_file():
            raise GradingError(f"pytest exited with status {run.returncode}:\n{run.stdout[-2000:]}{run.stderr[-2000:]}")
        cases = list(ET.parse(report).getroot().iter("testcase"))
    status = {}  # "test_heat_balance[h1]": "passed", "failed" or "error"
    failed: dict[str, list[str]] = {}
    for t in cases:
        name = t.get("name")
        status[name] = next((s for tag, s in [("error", "error"), ("failure", "failed"), ("skipped", "skipped")]
                             if t.find(tag) is not None), "passed")
        base, _, day = name.partition("[")
        if status[name] in ("failed", "error"):
            failed.setdefault(base, []).append(day.rstrip("]"))
    if (set(status) != {f"{t}[{d}]" for t in TESTS for d in DAYS} or len(cases) != len(status)
            or "skipped" in status.values() or bool(failed) != bool(run.returncode)):
        raise GradingError(f"expected {len(TESTS)} tests on each of {len(DAYS)} days, got {len(cases)} results:\n"
                           f"{run.stdout[-2000:]}")
    if not quiet:
        for d, e in errors.items():
            print(f"  planner failed on {d}: {e}")
        for base, days in sorted(failed.items()):
            print(f"  FAIL {base}: {','.join(days)}")
        if not failed:
            print("  all tests pass")
    return {"errors": errors, "failed": failed, "status": status}


if __name__ == "__main__":
    try:
        result = evaluate(Path(sys.argv[1]), quiet="--quiet" in sys.argv)
    except Exception:
        traceback.print_exc()
        sys.exit(2)
    sys.exit(1 if result["failed"] or result["errors"] else 0)
