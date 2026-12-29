"""Replay the recorded trials and compare each with what the verifier said at the time.

Runs every deliverable in results/trials/ through tools/eval_energy.py (the task's own tests,
outside Docker) and compares the outcome of each of the 55 tests (passed, failed or error), the
planner runs that gave no plan, and the reward with the trial's own record. A change to the
verifier, the hidden days or the reference model that would re-score a trial shows up here.
MANIFEST.sha256 says which files belong to the 14 trials; a missing, extra or changed one is an
error. Exits with status 1 if anything differs.

Usage: python tools/check_trials.py [-j N] [<trial> ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval_energy import ROOT, evaluate

TRIALS = ROOT / "results" / "trials"
N_TRIALS = 14
TEST = re.compile(r"^(PASSED|FAILED|ERROR) \S*test_plans\.py::(\w+\[\w+\])", re.M)
RUN = re.compile(r"^([\w.]+): tool (?:exited (-?\d+)|(timed out))", re.M)


def manifest() -> list[str]:
    """Check results/trials/ against its manifest and return the trials it lists."""
    lines = (TRIALS / "MANIFEST.sha256").read_text().splitlines()
    listed = {name: digest for digest, name in (line.split("  ", 1) for line in lines)}
    present = {str(p.relative_to(TRIALS)): p for p in TRIALS.rglob("*")
               if p.is_file() and "__pycache__" not in p.parts and p != TRIALS / "MANIFEST.sha256"}
    wrong = sorted(set(listed) ^ set(present))
    wrong += [n for n in sorted(set(listed) & set(present))
              if hashlib.sha256(present[n].read_bytes()).hexdigest() != listed[n]]
    if wrong:
        sys.exit("results/trials/ does not match MANIFEST.sha256:\n  " + "\n  ".join(wrong))
    trials = sorted({name.split("/")[0] for name in listed})
    if len(trials) != N_TRIALS:
        sys.exit(f"expected {N_TRIALS} trials in results/trials/, found {len(trials)}")
    return trials


def recorded(trial: str) -> dict:
    log = (TRIALS / trial / "verifier" / "test-stdout.txt").read_text()
    result = {name: outcome.lower() for outcome, name in TEST.findall(log)}
    result |= {f"run {name}": "timed out" if late else f"exit {code}"
               for name, code, late in RUN.findall(log) if late or code != "0"}
    result["reward"] = float((TRIALS / trial / "verifier" / "reward.txt").read_text())
    if result["reward"] != json.loads((TRIALS / trial / "trial.json").read_text())["reward"]:
        sys.exit(f"{trial}: trial.json and reward.txt disagree")
    return result


def replayed(trial: str) -> dict:
    r = evaluate(TRIALS / trial / "app", quiet=True)
    result = dict(r["status"])
    result |= {f"run {name}": error.split(":")[0] for name, error in r["errors"].items()}
    result["reward"] = 0.0 if r["failed"] else 1.0
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", "--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("trials", nargs="*")
    args = ap.parse_args()
    known = manifest()
    trials = args.trials or known
    if unknown := set(trials) - set(known):
        sys.exit(f"not in MANIFEST.sha256: {', '.join(sorted(unknown))}")
    differ = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for trial, now in zip(trials, pool.map(replayed, trials)):
            then = recorded(trial)
            changed = [f"{k}: {then.get(k)} -> {now.get(k)}" for k in sorted(then.keys() | now.keys())
                       if then.get(k) != now.get(k)]
            differ += bool(changed)
            missed = sum(v in ("failed", "error") for v in now.values())
            print(f"{trial:26s} {f'{missed:2d} of 55 failed' if missed else 'passed'}"
                  f"  {'DIFFERS: ' + '; '.join(changed) if changed else 'as recorded'}", flush=True)
    print(f"{len(trials) - differ} of {len(trials)} as recorded")
    sys.exit(1 if differ else 0)


if __name__ == "__main__":
    main()
