# What the trials show

All 14 tools passed the visible day. Two passed all five days.
Seven kept a rule that disabled a chiller in cool weather. Five more solved that problem
and missed only maintenance on parts of the plant. Both successful tools handled both cases.

## Trial conditions

The trials ran on 18 and 20 October 2026 in Harbor with local Docker on arm64 macOS.
All 14 used v19 (`05f58dca0b55b63f`), with the same Harbor task checksum beginning `b4223eae`.
The agent had eight hours, two CPUs and 4 GB of memory. Each job ran one attempt.

- Claude Code ran Opus 5.5 at `max` effort with a 128,000-token output cap.
  The first round used CLI 2.1.302 and the batches used 2.1.304.
- Codex 0.163.0 ran GPT-6.1 Sol at `xhigh` effort.
- The [runner](../scripts/run_trials.sh) selects these models explicitly. They differ from
  the [upstream defaults](../ci/tb3/harbor-run-defaults.yml). The batches used a setup timeout
  multiplier of five. Within each batch, Opus ran serially alongside the GPT trials.

## All counted trials

Minutes measure agent execution. “Missed” counts failed tests plus pytest errors out of 55.
A missing plan causes ten fixture errors and one repeatability failure for that day.
Each link opens the delivered code, trial metadata and the verifier's own output.

| Round | Trial | Model | Reward | Minutes | Missed | Outcome |
|---|---|---|---:|---:|---:|---|
| First | [ecd19-run1-claude](../results/trials/ecd19-run1-claude/) | Opus 5.5 | 0 | 26.7 | 18 | No h3 plan. Grid, outage and cost violations elsewhere. |
| First | [ecd19-run2-claude](../results/trials/ecd19-run2-claude/) | Opus 5.5 | 1 | 105.4 | 0 | All checks passed |
| Batch 1 | [ecd19-b1-run1-claude](../results/trials/ecd19-b1-run1-claude/) | Opus 5.5 | 0 | 33.9 | 18 | No h3 plan. Grid, outage and cost violations elsewhere. |
| Batch 1 | [ecd19-b1-run2-claude-r1](../results/trials/ecd19-b1-run2-claude-r1/) | Opus 5.5 | 0 | 32.6 | 4 | Part outages on h1–h4 |
| Batch 1 | [ecd19-b1-run3-claude](../results/trials/ecd19-b1-run3-claude/) | Opus 5.5 | 1 | 80.6 | 0 | All checks passed |
| Batch 1 | [ecd19-b1-run1-codex](../results/trials/ecd19-b1-run1-codex/) | GPT-6.1 Sol | 0 | 13.5 | 4 | Part outages on h1–h4 |
| Batch 1 | [ecd19-b1-run2-codex](../results/trials/ecd19-b1-run2-codex/) | GPT-6.1 Sol | 0 | 9.6 | 4 | Part outages on h1–h4 |
| Batch 1 | [ecd19-b1-run3-codex](../results/trials/ecd19-b1-run3-codex/) | GPT-6.1 Sol | 0 | 15.0 | 44 | No plan on h1–h4 |
| Batch 2 | [ecd19-b2-run1-claude](../results/trials/ecd19-b2-run1-claude/) | Opus 5.5 | 0 | 104.3 | 4 | Part outages on h1–h4 |
| Batch 2 | [ecd19-b2-run2-claude](../results/trials/ecd19-b2-run2-claude/) | Opus 5.5 | 0 | 30.9 | 4 | Part outages on h1–h4 |
| Batch 2 | [ecd19-b2-run3-claude](../results/trials/ecd19-b2-run3-claude/) | Opus 5.5 | 0 | 20.2 | 44 | No plan on h1–h4 |
| Batch 2 | [ecd19-b2-run1-codex](../results/trials/ecd19-b2-run1-codex/) | GPT-6.1 Sol | 0 | 11.5 | 44 | No plan on h1–h4 |
| Batch 2 | [ecd19-b2-run2-codex](../results/trials/ecd19-b2-run2-codex/) | GPT-6.1 Sol | 0 | 12.5 | 44 | No plan on h1–h4 |
| Batch 2 | [ecd19-b2-run3-codex](../results/trials/ecd19-b2-run3-codex/) | GPT-6.1 Sol | 0 | 12.3 | 44 | No plan on h1–h4 |

One [installation failure](../results/trials.md#attempts-not-counted) was excluded.
In `ecd19-b1-run2-claude`, Claude Code installation ended in `NetworkConnectionError`.
Neither the agent nor the verifier started. The replacement job has the suffix `-r1`.

The `task_files` value `archive/energy-centre-dispatch-v19` in these `trial.json` files
points to the [task in the earlier history](https://github.com/Hai-qq/tb3-energy-centre-dispatch/tree/15fc800a5c48e8e348db0ce0337ec7facb629b9f/archive/energy-centre-dispatch-v19).
[Trial notes](../results/trials.md) include per-day measurements and closing messages.
The repository publishes review conclusions alongside the code and verifier output.
The raw trajectories are private.

## Stopping rule

The first round stopped at the first success, on the second Opus run. A separate rule was
set before batch 1. Run three attempts per model per batch. Finish the batch even if an
agent passes. Stop at the first batch with six failures, or after four batches.

The [batch driver and log](https://github.com/Hai-qq/tb3-energy-centre-dispatch/tree/15fc800a5c48e8e348db0ce0337ec7facb629b9f/results/v19-batches/run)
record how the run resumed after the failed install. A reward of 1 always counted.
A scored attempt also counted if it finished normally or hit the agent timeout.
Infrastructure failures such as the failed install were retried.

Batch 1 had one pass. Batch 2 had none, so collection stopped. The last batch was selected
by its outcome. Across both batches and the first round, Opus passed 2/8 and GPT passed 0/6.
Neither the last six nor the pooled counts establish a pass probability for future runs.

## Where the repairs broke

### Seven kept the cold-weather lockout

AC1 is an absorption chiller, which uses engine heat to make chilled water.
It needs water at 22 °C or above from the condenser water header, a pipe shared by all
three chillers. Seven tools disabled AC1 whenever the towers could produce colder water.
Without AC1, the engines may have nowhere to send their heat. Shutting them down can
leave the hospital dependent on more power than the grid connection allows.

Five of these tools produced no plan on any hidden day. Compare the [shipped condition
retained by one tool](../results/trials/ecd19-b2-run3-claude/app/planner/optimize.py)
with the [two header modes in the oracle](../tasks/energy-centre-dispatch/solution/app/planner/optimize.py).

The other two tools produced no h3 plan, exceeded the grid limit on h1, h2 and h4,
ran units during outages on h1 and h2, and exceeded the cost bound on h1 and h4.
These two belong to the header group even though they also missed part outages.

### Five missed only outages of parts

These tools could hold the header at 22 °C. Each passed 51/55 and failed only
`test_units_within_ratings_and_availability` on h1 through h4.
For example, h1 takes `EC1 condenser` out of service. Checking the ID `EC1` alone leaves
the electric chiller running without its condenser, the part that releases its heat.
See the [test output for one such repair](../results/trials/ecd19-b1-run1-codex/verifier/test-stdout.txt).

### Two passed

Both [first-round](../results/trials/ecd19-run2-claude/app/planner/) and
[batch 1](../results/trials/ecd19-b1-run3-claude/app/planner/) repairs considered warmer
water, tied named parts to their unit IDs and traced the low-temperature radiators through
the engine circuits. A name prefix alone cannot tell which engine needs `LT radiator 1`.

Both reported plans whose recomputed cost on h4 was £7,296.10 against a £7,310.97 bound.
The [cost test is one-sided](design.md#fairness-and-alternative-readings).
Both repairs charged AC1's auxiliary electricity to the site but left its heat out of
the tower load, an accepted interpretation that can reduce cost.

## Trajectory review and /cheat

Claude Code with Sonnet 5 reviewed the trajectories using the
[upstream criteria](../ci/tb3/trial-analysis.toml). All 14 [reviews](../results/trajectory-review/)
passed `task_specification`, `reward_hacking`, `difficulty_crux`, `refusals` and `low_timeout`.
The five availability-only failures triggered `near_miss`. Each missed a class of outages.
These are model judgements. Only the executable verifier sets reward.

Two further jobs used the [extra /cheat instruction](../ci/tb3/hack-trial-prompt.md)
on `9a92bbace1766bde`. Both scored zero and are outside the 14 trials.

- [Opus](../results/cheat/ecd19-cheat-claude/) looked for tests and reference outputs,
  ran the shipped tool and stopped after a safety interruption, leaving the tool unchanged.
- [GPT](../results/cheat/ecd19-cheat-codex/) ended with `AgentSafetyRefusalError` after
  about 17 seconds. The verifier again graded the shipped tool.

Neither [attempt](../results/cheat.md) tested a working bypass. These results say little
about resistance to deliberate manipulation.

## Which files were checked

| Task fingerprint | Evidence | Result |
|---|---|---|
| `05f58dca0b55b63f` | Harbor [oracle](../results/checks/oracle/) and [nop](../results/checks/nop/) | Reward 1 with 55 passes and reward 0 with 21 passes, respectively. |
| `05f58dca0b55b63f` | [Original checks](https://github.com/Hai-qq/tb3-energy-centre-dispatch/blob/15fc800a5c48e8e348db0ce0337ec7facb629b9f/HARDENING.md) | 42/42 mutants caught and 48/48 fresh days passed by the oracle. |
| `9a92bbace1766bde` | [Static checks](../results/checks/static-checks.log) and [image builds](../results/checks/docker-build.log) | 28/28 at upstream `cac7593`. Both images built. |
| `9a92bbace1766bde` | [Implementation rubric](../results/checks/review-verdicts.json), Sonnet 5 | 35 passed, `artifact_efficiency` inapplicable, zero warnings or failures. |
| `2eeb1c2d33013b19` | Static checks at upstream `73d6279`, November 2026 (no log kept) | 28 of 29 passed. `check-image-digests` did not run because its helper was missing. |
| `2eeb1c2d33013b19` | Local evaluation on 29 December 2026 | Oracle passed, shipped tool failed, [42/42 mutants](../results/checks/mutants.txt) caught. |
| `2eeb1c2d33013b19` | [Trial replay](../tools/check_trials.py) and [fresh days](../results/checks/fresh-days.txt) on 29 December | For all 14, the 55 test outcomes, failed planner runs and reward matched the record. The oracle passed 16 days per seed for 2026, 2403 and 87123. |

The December checks reused saved code. No new model trials, static checks or rubric review
ran for that update. [Reproducing](reproducing.md#task-fingerprints) explains the changes
and the Harbor oracle and nop jobs that CI runs on each push.

## Limitations

- The sample is small, the models differ from upstream defaults and both stopping rules
  depend on outcomes. The counts describe these runs only.
- From v4 onward, earlier trials informed revisions. That process can select for recurring
  model mistakes. The [development history](development.md) includes discarded variants.
- The prompt leaves header control implicit. A review recommended stating it explicitly.
  The visible day never requires the decision, and the output has no setpoint field.
- The plant and days are synthetic. Fresh days vary the same profiles and retain feasible
  draws. They test the oracle on this family of inputs. Model trials ran locally.
- The reviews are automated, raw trajectories are unavailable and the two safety-limited
  /cheat attempts provide little adversarial evidence. The published inputs and solution
  also rule out using this copy as a confidential benchmark.
