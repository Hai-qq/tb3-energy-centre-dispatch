# energy-centre-dispatch: a worked example of an RL environment for coding agents

A coding agent repairs a hospital's day-ahead energy planner. This repository contains
the whole task, from the prompt and runnable environment to a hidden-test verifier and
a reference solution. It also includes the code real agents delivered and the scores
they earned. You can rerun the tests and see exactly where a repair fell short.

[![CI](https://github.com/Hai-qq/tb3-energy-centre-dispatch/actions/workflows/ci.yml/badge.svg)](https://github.com/Hai-qq/tb3-energy-centre-dispatch/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[简体中文](README.zh-CN.md)

> [!NOTE]
> This independent example follows the Terminal-Bench 3 format. It is unofficial and has
> never been submitted to or included in Terminal-Bench. The solution and hidden days are
> public, so you can study the task, adapt it or test a training pipeline. It is unsuitable
> for confidential evaluation. The task files retain their canary strings. Please keep
> them out of training corpora.

## The task in one minute

Each evening the hospital needs a plan for tomorrow's electricity, heat and cooling.
The rewritten tool runs, but it forecasts less gas than the meters show and starts
the engines too often. The agent gets [that report](tasks/energy-centre-dispatch/instruction.md),
the Python planner and one day's equipment, tariff, weather, maintenance and demand data.

The agent must repair `dispatch.py` and `planner/`. Each run must write a deterministic
`plan.json` with 48 half-hour periods and daily totals in the existing format.
The tool has two minutes per day and may use only Python 3.13, NumPy and SciPy.

The verifier runs the repaired code on its own copies of the inputs. It checks whether
the equipment can deliver the plan, recomputes the bill and compares it with a whole-day
cost bound. All tests must pass to earn 1.

| Parameter | Value |
|---|---|
| Category | Operations / Energy |
| Agent timeout | 8 h |
| Expert time estimate | 4 h |
| Resources | 2 CPUs, 4 GB RAM |
| Reward | 0 or 1 |
| Tests | 55 (11 per day) |
| Executions | 5 days × 2 runs each, including 4 hidden days |

## Anatomy

| RL environment component | Files | What to look for |
|---|---|---|
| Prompt | [instruction.md](tasks/energy-centre-dispatch/instruction.md) | Give symptoms and an output contract. Leave diagnosis to the agent. |
| Environment | [environment/](tasks/energy-centre-dispatch/environment/) | Ship a working program with plausible modelling errors and enough data to find them. |
| Hidden inputs | [tests/days/](tasks/energy-centre-dispatch/tests/days/) | Keep the equipment fixed and change the conditions that make constraints matter. |
| Verifier | [reference.py](tasks/energy-centre-dispatch/tests/reference.py), [test_plans.py](tasks/energy-centre-dispatch/tests/test_plans.py) | Recompute flows independently and price the day with a mixed-integer linear program (MILP). |
| Reward and isolation | [test.sh](tasks/energy-centre-dispatch/tests/test.sh), [task.toml](tasks/energy-centre-dispatch/task.toml) | Transfer only the code and let pytest determine the reward in a separate image. |
| Oracle solution | [solution/app/](tasks/energy-centre-dispatch/solution/app/) | Solve half-hours with linear programs and link them by dynamic programming. |
| Mutants | [energy_mutants.py](tools/energy_mutants.py) | Put one bug back into a correct repair and see which test catches it. |
| Fresh days | [fresh_days.py](tools/fresh_days.py) | Check the oracle on random feasible days that played no part in building the task. |
| Recorded trials | [answers](results/trials/), [trial notes](results/trials.md) | Compare each agent's closing message with its code and test output. |

## Why it is hard

**Can the operator change the water temperature?** An absorption chiller uses engine heat
to make chilled water. In cool weather, the operator can hold the condenser water header,
the pipe shared by all chillers, at 22 °C to keep it running. The electric chillers then
use more power for the same cooling.

**What stops when a part goes offline?** Each engine has just one radiator for its
low-temperature heat. When `LT radiator 1` goes offline, the agent has to follow the
connections to see that GE1 must stop too.

[The design notes](docs/design.md) work through a midnight example and explain the grading tolerances.

## Results at a glance

| Run or check | Result |
|---|---|
| Opus 5.5 (Claude Code, max effort) | 2/8 passed |
| GPT-6.1 Sol (Codex, xhigh) | 0/6 passed |
| Harbor oracle (reference solution) | Reward 1 |
| Harbor nop (unchanged tool) | Reward 0 |
| Mutants | 42/42 caught |
| Fresh days | 48/48 passed by the oracle |

After an initial two trials, batches of three runs per model continued until all six
failed in one batch, which happened in batch 2. [All 14 trials and the stopping rule](docs/results.md)
are included so you can interpret the counts.

## Quick start

Run from the repository root. The local evaluator executes the supplied code directly
on your machine, **without a sandbox**. Use Harbor for untrusted answers.

### A. Run locally without Docker

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/eval_energy.py tasks/energy-centre-dispatch/solution/app
python tools/eval_energy.py tasks/energy-centre-dispatch/environment
```

The reference solution prints `all tests pass` and exits with code 0.
The shipped planner prints `FAIL` lines grouped by test and exits with code 1.
Code 2 means the tests did not run in full, so there is no grade.

### B. Run the oracle in Harbor

With Docker running and `uv` installed, use the same Harbor version as CI.

```sh
uv tool install --python 3.13 "harbor==$(cat ci/tb3/harbor-version)"
harbor run -p tasks/energy-centre-dispatch --agent oracle --env docker --yes -o jobs --job-name oracle
python tools/check_harbor_job.py jobs/oracle 1
```

Expect `reward 1, 55 passed, 0 failed`. [Reproducing the checks](docs/reproducing.md) also covers nop and real model trials.

### C. Grade your own repair

Replace `<app-dir>` with a trusted directory containing `dispatch.py` and `planner/`.

```sh
python tools/eval_energy.py <app-dir>
```

For an untrusted answer, use the [Harbor replay script](scripts/replay_deliverable.sh).

## Make your own

Paths under [the task](tasks/energy-centre-dispatch/) are relative to its directory. `tools/` is at the repository root.

1. Replace the symptoms in `instruction.md`. Keep the input boundaries and output contract explicit.
2. Change `environment/data/plant.json` and `tools/build_energy_days.py` together. Give every hidden outage a visible source.
3. Write `tests/reference.py` independently of `solution/app/`. Compare costs under the same assumptions.
4. Keep the two runs in `tests/test.sh`. Reject a crash even if the tool wrote a correct file first.
5. Adapt `tools/energy_mutants.py` to inject plausible partial repairs, then vary the days in `tools/fresh_days.py`.
6. Save passing and failing answers with `tools/export_trials.py` and replay them when the verifier changes.

[Development notes](docs/development.md) explain which changes made the task clearer and which were discarded.

## Repository layout

| Path | Contents |
|---|---|
| [tasks/energy-centre-dispatch/](tasks/energy-centre-dispatch/) | The self-contained task and the author's technical overview |
| [docs/](docs/) | Design, trial analysis, reproduction and development lessons |
| [tools/](tools/) and [scripts/](scripts/) | Data generation, evaluation, Harbor runs and review helpers |
| [results/](results/) | Saved answers, verifier logs and review conclusions |
| [ci/tb3/](ci/tb3/) and [CI workflow](.github/workflows/ci.yml) | Upstream review files and this repository's automated checks |

## Limitations

- Few trials and outcome-dependent stopping make the counts unsuitable for ranking models.
- Earlier trials shaped later versions. The prompt leaves the 22 °C control implicit.
- The data are synthetic. Fresh days vary the same plant and demand profiles.
- Raw trajectories are private. The two `/cheat` runs provide little evidence about adversarial use.

See [limitations and evidence](docs/results.md#limitations) for details.

## Development history

[Commit 15fc800](https://github.com/Hai-qq/tb3-energy-centre-dispatch/tree/15fc800a5c48e8e348db0ce0337ec7facb629b9f), the last before this layout,
preserves the full development record from v1 through the v23 candidates, including individual trial records.

## Authorship and AI use

The task's design and the decisions in it were, for the most part, made by the author, Qing Gao.
Claude Code and Codex assisted throughout, with the documentation as well as the code, and also
served as the agents under test.

## Data

The hospital plant, tariffs and days are synthetic. [The generator](tools/build_energy_days.py)
models equipment typical of a UK hospital energy centre.

## License

[Apache-2.0](LICENSE). The [upstream files in `ci/tb3/`](ci/tb3/SOURCE.md) were copied
unchanged from Terminal-Bench under the same license.

## Citation

```bibtex
@misc{gao2026energy,
  author = {Gao, Qing},
  title  = {energy-centre-dispatch: A worked example of an {RL} environment for coding agents},
  year   = {2026},
  url    = {https://github.com/Hai-qq/tb3-energy-centre-dispatch}
}
```
