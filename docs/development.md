# How the task changed

In a [v2 pilot](https://github.com/Hai-qq/tb3-energy-centre-dispatch/blob/15fc800a5c48e8e348db0ce0337ec7facb629b9f/results/v2-pilots.md),
an agent reported 14 passing regression tests and an independent check of minimum cost.
Its plan for the visible day cost £5,325.35. The verifier found 573 kW of excess heat
in the worst half-hour. The cheapest feasible plan cost £6,250.30.

The agent had checked the optimum of a plant that could throw heat away.
This plant had no such outlet. That difference became the basis of the task.

## Why the earlier tasks were dropped

The first pilots asked for electricity bids. With a fixed portfolio, both models could
enumerate which bids might clear and check whether the plant could deliver them.
A later version required a program for eight hidden days. GPT-6.1 Sol built its own
checker. Even after the market lost its exclusive bid groups and two assets had to
share a grid connection, it encoded feasible schedules as linked orders.

Requiring an exact optimum also proved tractable. A rolling redispatch task asked the
agent to revise a schedule as new information arrived. GPT matched the optimum at all
48 hidden cutoffs in 16.5 minutes. In a ledger repair task, each of nine faults violated
a sentence in the rules. Comparing the service against the rules found all nine.
Snapshots of a planner for restoring power after faults also passed the hidden days.

Those pilots suggested a different diagnostic question. Given a program that runs and
a complete description of the equipment, would an agent notice an impossible assumption
shared by its optimizer and its own checks?

## What changed after each observation

In the hospital, a gas engine supplies electricity and high-temperature (HT) heat.
An absorption chiller uses that heat to make chilled water. Its condenser water header
is the cooling water pipe it shares with the electric chillers. Each engine also has a
separate low-temperature (LT) radiator to discard heat from its air cooler.

| Version | Observation and response | What happened |
|---|---|---|
| v1 | Start with omitted fields and unit errors. | GPT compared fields with code, repaired the planner and checked it with a whole-day optimizer in 12 minutes. |
| v2 | Replace obvious omissions with plausible equations that misroute heat, undercount tower loads or ignore generator reactive power. | All three GPT pilots let HT heat disappear and passed 41/45. Both Opus pilots traced its destinations and passed 45/45. |
| v3 | Pilots differed on outages. Add off-boundary maintenance, a radiator outage and loss of the heat exchanger serving the buildings. | Two Opus runs missed only the radiator. The shared LT circuit left open whether the other radiator could take over. Withdraw v3. |
| v4 | Give each engine its own radiator circuit, name tower cells and the solar array, and state that output holds for 30 minutes. | Opus followed the separate circuits and passed. A radiator alone gave inconsistent results across runs. |
| v5 | Add a second decision. Variable-speed fans can hold the shared header at 22 °C to run the absorption chiller. | All six failed. Two Opus tools missed just one radiator outage each. |
| v6 | Exercise radiators on three days, introduce a local weekday error and gas boosters, and remove the bug checklist. | Opus traced dependencies through the gas and heat networks and passed. |
| v7 | Remove the gas network that prompted that search. Keep the three radiator days and the weekday error. | The sole Opus run ignored all three radiator outages. A review also found missing conventions and tests. |
| v8 | State that connections are complete. Specify table interpolation, demand boundaries, dates and runtime. Test totals, grid flags and repeatability. | All six standard trials failed. A subsequent review found that a tool could write a plan and then crash or hang. |
| v8.1 | Reject those runs, validate generated inputs and pin base images. Replay the six saved answers. | The same tests still failed. An outside reviewer then ran Opus three times on v8.1 and got two passes. |
| v9–v12 | Try more heat paths, explicit tower controls and a larger grid connection that hides the cost of a bad decision. | An Opus answer passed each version, including v12 on replay. |
| v13–v15 | Add operating and tariff conventions, remove radiator duty points, then schedule maintenance on parts. | Opus solved v13. Three Opus runs failed v15, while one of two GPT runs passed it. |
| v16–v18 | Return to v8.1's visible files. Test part outages, short and overlapping events and negative net reactive power. Correct the verifier. | One of two Opus answers to v16 was right, failing only on a verifier ambiguity that v16.1 fixed. All six standard trials failed on each of v17 and v18, though that answer still passed both. |
| v19 | Remove engine IDs from radiator names so the circuit determines ownership. | Two of 14 trials passed. Both traced radiators through their circuits. |

## What hardening taught us

After the outside review, adding equipment made the problem larger. It sometimes gave the
agent a better way to check itself. In v9 a heat exchanger sent one engine's LT heat to
the cooling towers. The passing tool wrote a balance for every circuit and tested cooler
days of its own. A day that appeared impossible led it to change the water temperature.

In v10 one electric chiller used outdoor air and the absorption chiller could handle only
the first stage of cooling. In v11 the agent had to choose a water temperature from 21 to
28 °C in half-degree steps and price fan power. Opus enumerated the choices and passed
v11 in 43 minutes. In v12 the grid could carry the whole site. Keeping the chiller off
in cool weather now produced an expensive feasible plan. The passing run priced both
options. Its verifier image build hung, so the saved tool was scored in Harbor on replay.

Part outages gave a more specific test. If the only path for an engine's LT heat ends
at a radiator under maintenance, the engine must stop. Calling the radiator `LT radiator 1`
leaves that connection in the data while removing the shortcut of matching an engine ID.
Two [readers given only the relevant inputs](../results/checks/fairness-precheck/README.md)
agreed on the mapping. The `parts_by_name_prefix` mutant fails on h2, h3 and h4.

### Why v20 through v23 were rejected

Each round gave fresh Opus implementers only the candidate's visible files.
Every proposed change had an implementer who handled the new rule. In v23 all three
blind attempts found the best candidate's mechanism. The task stayed at v19.
The [hardening notes](https://github.com/Hai-qq/tb3-energy-centre-dispatch/blob/15fc800a5c48e8e348db0ce0337ec7facb629b9f/HARDENING.md)
record the alternatives. The [results](results.md#stopping-rule) give both passes and
the rule that ended collection after a batch of six failures.

## The verifier needed debugging too

- In the bidding pilot, a start-cost constraint rejected schedules with two or more starts.
  An agent's apparently undeliverable orders exposed the mistake.
- Before v8, the oracle could report a false grid warning and still pass. Its flag used
  0.01 kVA while the linear grid approximation could overshoot by nearly 0.05 kVA.
  The check and oracle now use a 0.5 kVA allowance.
- v8.1 made process success part of the contract. Two mutants write a correct plan and
  then exit with an error or hang. The fresh-day generator also needed a cap after it
  forecast 280.6 kW from a 280 kW solar inverter.
- A v16 answer counted the absorption chiller's auxiliary power as heat at the towers.
  The cost comparison penalized that defensible reading. v16.1 reserved capacity for it
  in the cost model. v17 allowed either reading of a partial solar outage.
- An audit of v17 found two valid part names that raised `KeyError`, double counting of
  overlapping solar outages and rejection of warmer shared water. v18 fixed all three
  and stopped tiny solver residuals from switching the chiller mode.
- The audit also corrected a claim about cost agreement. The old oracle omitted auxiliary
  heat at the towers and beat the stricter bound by £5.81 and £14.88 on two days.
  Aligning its convention with the whole-day mixed-integer linear program (MILP) brought
  the recomputed cost difference below £0.0003 on all five days.

## What I would tell someone writing one

Start with a wrong answer you can explain in the units of the job. The 573 kW surplus
says more about the model than “four tests failed”. Keep that answer and make the
[verifier](../tasks/energy-centre-dispatch/tests/test_plans.py) expose the discrepancy.

Draw the connections before deciding what to hide. If a second radiator could plausibly
carry the heat, split the circuits or accept both readings. Ask someone who has seen
only the visible files to trace an outage.

Write an [oracle](../tasks/energy-centre-dispatch/solution/app/) that solves the problem
differently from the cost model. Check what both count before comparing totals.
Then [inject one error at a time](../tools/energy_mutants.py), including errors that occur
after the answer is written.

Keep the successes. Decide when to stop before running a batch, and publish the earlier
rounds with the last one. A single all-failing batch proved easy to overinterpret here.
