"""Check that a one-trial Harbor job ran the verifier in full and gave the expected reward.

A reward of 0 alone does not show that an answer was graded: tests/test.sh also writes 0 when
pytest cannot start. This requires exactly one trial, no Harbor exception, a result for all 55
tests and a reward that agrees with them. Exits with status 1 otherwise. Standard library only.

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
    exception = json.loads((trial / "result.json").read_text()).get("exception_info")
    if exception:
        sys.exit(f"Harbor recorded an exception: {exception}")
    summary = json.loads((trial / "verifier" / "ctrf.json").read_text())["results"]["summary"]
    reward = float((trial / "verifier" / "reward.txt").read_text())
    print(f"{trial.name}: reward {reward:g}, {summary['passed']} passed, {summary['failed']} failed")
    if summary["tests"] != N_RESULTS or summary["passed"] + summary["failed"] != N_RESULTS:
        sys.exit(f"expected {N_RESULTS} test results, got {summary}")
    if (reward == 1) != (summary["failed"] == 0):
        sys.exit("the reward does not agree with the test results")
    if reward != expected:
        sys.exit(f"expected reward {expected:g}")


if __name__ == "__main__":
    main()
