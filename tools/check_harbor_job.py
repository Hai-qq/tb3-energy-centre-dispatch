"""Check that a one-trial Harbor job ran the verifier in full and gave the expected reward.

A reward of 0 alone does not show that an answer was graded: tests/test.sh also writes 0 when
pytest cannot start. This requires exactly one trial, no Harbor exception, a result for all 55
tests, and the same reward in Harbor's record, the verifier's file and those results. Exits with status 1 otherwise. Standard library only.

Usage: python tools/check_harbor_job.py <job-dir> <expected-reward>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

N_RESULTS = 55


def main() -> None:
    job, expected = Path(sys.argv[1]), float(sys.argv[2])
    trials = sorted(job.glob("*__*"))
    if len(trials) != 1:
        sys.exit(f"expected one trial in {job}, found {len(trials)}")
    trial = trials[0]
    result = json.loads((trial / "result.json").read_text())
    if result.get("exception_info"):
        sys.exit(f"Harbor recorded an exception: {result['exception_info']}")
    report = json.loads((trial / "verifier" / "ctrf.json").read_text())["results"]
    outcomes = [test["status"] for test in report["tests"]]
    passed, failed = outcomes.count("passed"), outcomes.count("failed")
    reward = float((trial / "verifier" / "reward.txt").read_text())
    recorded = result["verifier_result"]["rewards"]["reward"]
    print(f"{trial.name}: reward {reward:g}, {passed} passed, {failed} failed")
    summary = report["summary"]
    if (passed + failed != N_RESULTS or len(outcomes) != N_RESULTS
            or [summary[k] for k in ("tests", "passed", "failed")] != [N_RESULTS, passed, failed]):
        sys.exit(f"expected {N_RESULTS} test results, got {len(outcomes)} and the summary {summary}")
    if not recorded == reward == (failed == 0):
        sys.exit(f"the rewards and results disagree: Harbor {recorded}, reward.txt {reward}, {failed} failed")
    if reward != expected:
        sys.exit(f"expected reward {expected:g}")


if __name__ == "__main__":
    main()
