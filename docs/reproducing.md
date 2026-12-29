# Reproducing the checks

Run the commands from the repository root in a POSIX shell. The local route needs Python
3.13. The [requirements](../requirements.txt) pin NumPy 2.3.4, SciPy 1.17.0 and pytest 9.1.1.
The planner itself uses only Python, NumPy and SciPy.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
task=tasks/energy-centre-dispatch
```

## Local checks

Local evaluation executes the supplied Python code directly with your permissions.
This includes trial replay, analysis, report generation and fresh-day checks.
Use Harbor for untrusted code.

| Command | What to expect |
|---|---|
| `python tools/eval_energy.py "$task/solution/app"` | Run the oracle twice per day and grade its plans. Expect `all tests pass` and exit 0. |
| `python tools/eval_energy.py "$task/environment"` | Grade the shipped tool. Expect failures grouped by test and day, and exit 1. Exit 2 means the tests did not run in full. |
| `python tools/energy_mutants.py -j 4` | Inject each fault into a separate copy of the oracle. Expect `42 of 42 caught`. The per-run limit here is 20 seconds to catch hangs. |
| `python tools/check_trials.py -j 4` | Check the saved files against their manifest, then compare all 55 test outcomes, failed planner runs and the reward with each trial's record. Expect `14 of 14 as recorded`. |
| `python tools/build_energy_days.py` | Rewrite the five days and the visible copy in place. Run on a clean task tree and check that `git status --porcelain -- tasks` prints nothing. |

[`fresh_days.py`](../tools/fresh_days.py) varies profiles, dates, outages and midnight states.
It retains draws that pass input checks and admit a reference MILP plan. Use new output
directories for each run to keep the generated days and manifests separate.

```sh
for seed in 2026 2403 87123; do
  python tools/fresh_days.py --days 16 --seed "$seed" \
    --output "tools/out/fresh-$seed" "$task/solution/app"
done
```

Expect [`0/16 days failed`](../results/checks/fresh-days.txt) three times.
The two runs per day use the task's own test functions.

## Harbor and Docker

With Docker running and `uv` available, install the [pinned Harbor](../ci/tb3/harbor-version)
(`0.23.1.dev202609170426`). Both images use Python 3.13 slim Bookworm pinned by digest.
The verifier also installs `pytest-json-ctrf==0.5.2` to write structured results.

```sh
uv tool install --python 3.13 "harbor==$(cat ci/tb3/harbor-version)"
harbor run -p "$task" --agent oracle --env docker --yes -o jobs --job-name oracle
harbor run -p "$task" --agent nop --env docker --yes -o jobs --job-name nop
python tools/check_harbor_job.py jobs/oracle 1
python tools/check_harbor_job.py jobs/nop 0
```

The oracle installs [the solution](../tasks/energy-centre-dispatch/solution/solve.sh) and
should score 1. The nop agent leaves the shipped tool in place and should score 0.
Use a fresh job name for each repeat. To grade one saved answer, the following script needs
`rsync`. It stages a task copy and uses the oracle agent to install that answer.

```sh
scripts/replay_deliverable.sh "$task" results/trials/ecd19-run2-claude/app replay-pass
```

## New model trials

These optional runs consume your own subscription quota and may incur charges.
Claude Code needs your OAuth token in `~/.claude-oauth-token`. For Codex, sign in with
`codex login` first. Keep credentials and raw job logs private. Model access and CLI
versions may differ from the [recorded setup](results.md#trial-conditions).

```sh
scripts/run_trials.sh claude run 1 sample-opus --agent-setup-timeout-multiplier 5
scripts/run_trials.sh codex run 1 sample-sol --agent-setup-timeout-multiplier 5
```

Each command starts one job. The wrapper selects Opus 5.5 at `max` or GPT-6.1 Sol at
`xhigh`. The `cheat` mode appends the [extra prompt](../ci/tb3/hack-trial-prompt.md)
and forces one attempt. For a detached run, `scripts/run_detached.sh energy-centre-dispatch codex run sample-bg`
writes progress to `jobs/logs/sample-bg.log`.

## Inspect and review a local job

The examples use the single-attempt `sample-sol` job above. They need the full Harbor
directory under `jobs/`. Public exports omit the raw trajectories. Use new staging paths
because both staging tools replace their output directories.

| Command | Purpose |
|---|---|
| `python tools/trial_log.py jobs/sample-sol/*__* --messages-only --last 5` | Print the last five agent messages. |
| `python tools/analyze_ecd_trials.py sample-sol` | Rerun the answer locally and measure heat imbalance, tower and grid excesses, and cost gaps. |
| `python tools/write_trial_results.py jobs/sample.md "Sample trial" sample-sol` | Write a Markdown report with measurements and the closing message. |
| `python tools/export_trials.py jobs/export "$task" sample-sol` | Export the answer, verifier output and metadata with a SHA-256 manifest. Use one attempt per job because the destination is keyed by job name. |
| `python ci/tb3/instruction_word_counts.py "$task/instruction.md"` | Count the prompt under the upstream rubric. Expect 411 words. |
| `python tools/stage_review.py jobs/rubric-preview` | Prepare the implementation review task without starting the reviewer. |
| `python tools/stage_analysis.py jobs/analysis-preview "$task" sample-sol` | Prepare a trajectory review task for the local trial. |

The next two commands stage their own copies and run Claude Code with Sonnet 5.
The first checks the implementation rubric. The second saves trajectory verdicts under
`jobs/reviews/`. The local rubric review uses Docker's default network settings.

```sh
scripts/run_review.sh sample-rubric
scripts/run_analysis.sh sample-analysis "$task" jobs/reviews sample-sol
```

The upstream static checks run from a Terminal-Bench checkout. This uses the
[recorded revision](../ci/tb3/SOURCE.md):

```sh
python -m pip install pyyaml
git clone https://github.com/harbor-framework/terminal-bench ../terminal-bench
git -C ../terminal-bench checkout cac7593809b74b94cdada9b512eb85b12380aa89
scripts/run_static_checks.sh ../terminal-bench
```

The script needs PyYAML, Git, curl, shasum and Docker with linux/amd64 support. It downloads and
checks the pinned helper, then runs the upstream check step in a container.

## What CI repeats

On pushes and pull requests, [CI](../.github/workflows/ci.yml) regenerates the data and
checks that `tasks/` is unchanged, grades the oracle and shipped tool locally, runs the mutants and replays
the 14 answers. Separate Docker jobs check that all 55 tests ran and that Harbor gave rewards of 1 and 0.
Fresh days, upstream static checks, model trials and model reviews run separately.

## Task fingerprints

[`task_hash`](../tools/export_trials.py) covers every file in the current task except
`README.md`. It also skips `__pycache__` and the historical in-task `build_energy_days.py`.
Sort relative paths by encoded bytes. For each file append its SHA-256 hex digest, two
spaces, `./`, the relative path and a newline. Hash the resulting bytes with SHA-256 and
take the first 16 hex digits. Harbor's `harbor_task_checksum` is a separate identifier.

```sh
python -c 'from pathlib import Path; from tools.export_trials import task_hash; print(task_hash(Path("tasks/energy-centre-dispatch")))'
```

| Fingerprint | Change and use |
|---|---|
| `05f58dca0b55b63f` | [v19 as trialled](https://github.com/Hai-qq/tb3-energy-centre-dispatch/tree/15fc800a5c48e8e348db0ce0337ec7facb629b9f/archive/energy-centre-dispatch-v19), all 14 counted trials. |
| `9a92bbace1766bde` | Added `metadata.difficulty_explanation` to `task.toml`. The agent cannot see it and grading ignores it. Static checks, rubric review and /cheat used this version. |
| `2eeb1c2d33013b19` | Both images now install the same pinned packages with hash checks from [agent](../tasks/energy-centre-dispatch/environment/deps/uv.lock) and [verifier](../tasks/energy-centre-dispatch/tests/uv.lock) lockfiles. |

The instruction, visible data and planner, verifier logic, test days and oracle are identical
across all three. The [December replays](results.md#which-files-were-checked) use the last one.
