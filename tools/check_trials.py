"""Replay the recorded trials and compare each with what the verifier said at the time.

Runs every deliverable in results/trials/ through tools/eval_energy.py (the task's own tests,
outside Docker) and checks that exactly the tests that failed in the trial fail now. A change
to the verifier, the hidden days or the reference model that would re-score a trial shows up
here. Exits with status 1 if any trial differs.

Usage: python tools/check_trials.py [-j N] [<trial> ...]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval_energy import ROOT, evaluate

TRIALS = ROOT / "results" / "trials"
FAILED = re.compile(r"^(?:FAILED|ERROR) \S*test_plans\.py::(\w+)\[(\w+)\]", re.M)


def recorded(trial: str) -> set[tuple[str, str]]:
    return set(FAILED.findall((TRIALS / trial / "verifier" / "test-stdout.txt").read_text()))


def replayed(trial: str) -> set[tuple[str, str]]:
    failed = evaluate(TRIALS / trial / "app", quiet=True)["failed"]
    return {(test, day) for test, days in failed.items() for day in days}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", "--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("trials", nargs="*")
    args = ap.parse_args()
    trials = args.trials or sorted(p.parent.name for p in TRIALS.glob("*/trial.json"))
    differ = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for trial, now in zip(trials, pool.map(replayed, trials)):
            then = recorded(trial)
            same = now == then
            differ += not same
            print(f"{trial:26s} {'passed' if not now else f'{len(now):2d} of 55 failed'}"
                  f"  {'as recorded' if same else f'DIFFERS: {sorted(now ^ then)}'}", flush=True)
    sys.exit(1 if differ else 0)


if __name__ == "__main__":
    main()
