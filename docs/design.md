# Designing the dispatch task

At midnight on one hidden day, the hospital needs more electricity than the grid can supply.
An engine can cover the shortfall, but even the smaller one produces more heat than the buildings need.
A repair that misses where the excess heat can go may declare the day impossible.

The [instruction](../tasks/energy-centre-dispatch/instruction.md) gives the agent two symptoms,
a running program and one day of data. It says the list of heat connections is complete.
That last detail makes it possible to reason from a missing pipe.

## Read the plant as a set of constraints

Two combined heat and power (CHP) sets, GE1 and GE2, burn gas to make electricity and heat.
Their high-temperature (HT) water drives AC1, an absorption chiller that uses heat to produce
chilled water, or transfers heat through a plate heat exchanger (PHE1) to the building loop.
Two boilers can also heat that loop, labelled `lthw` for low-temperature hot water.
The separate low-temperature (LT) circuits carry heat from each engine's intercooler,
which cools compressed air, to a dedicated radiator.

EC1 and EC2 use electric compressors to chill water. All three chillers reject heat through
a common condenser water header, the shared water pipe serving their heat rejection equipment.
Two cooling tower cells, CT1 and CT2, remove that heat. PV1 is a solar photovoltaic array.

The solid arrows follow heat in [`plant.json`](../tasks/energy-centre-dispatch/environment/data/plant.json),
including the heat carried away by condenser water. Dotted arrows show electricity and useful cooling.
Each chiller's named parts belong to the same machine. AC1's generator receives heat.

```mermaid
flowchart LR
    J1["GE1 jacket water and exhaust"] --> HT["engine_ht · 90/70 °C"]
    J2["GE2 jacket water and exhaust"] --> HT
    HT --> AG["AC1 generator"]
    HT --> PH["PHE1"]
    PH --> HW["lthw · 80/60 °C · 75 kW loss"]
    B1["B1"] --> HW
    B2["B2"] --> HW
    HW --> H["hospital buildings"]
    I1["GE1 intercooler"] --> L1["ge1_lt · 40/35 °C"] --> R1["LT radiator 1"]
    I2["GE2 intercooler"] --> L2["ge2_lt · 40/35 °C"] --> R2["LT radiator 2"]
    C1["EC1 condenser"] --> CW["condenser_water"]
    C2["EC2 condenser"] --> CW
    CA["AC1 absorber and condenser"] --> CW
    CW --> T1["CT1"]
    CW --> T2["CT2"]
    GE["GE1 and GE2 generators"] -.-> E["Site electricity"]
    PV["PV1"] -.-> E
    G["Grid"] -. import .-> E
    E -. export .-> G
    E -.-> D["Site demand and auxiliaries"]
    E -.-> EC["EC1 and EC2 compressors"]
    EC -.-> Q["Chilled water demand"]
    AG -. AC1 cooling .-> Q
```

### What a field implies

Read [the shipped planner](../tasks/energy-centre-dispatch/environment/planner/) alongside
[the data](../tasks/energy-centre-dispatch/environment/data/). A coefficient of performance
(COP) is cooling delivered per unit of electricity or driving heat.

| Plant fact | Evidence in the inputs | Shipped behaviour |
|---|---|---|
| Every kW of HT heat must reach AC1 or PHE1. | `heat_circuits.engine_ht.to` lists only these two outlets. | A lower bound on heat supply lets surplus heat disappear. |
| LT heat goes to a radiator. Losing it stops the engine. | `ge1_lt` and `ge2_lt` each have a single outlet. | Adds LT heat to useful heat and checks outages only by engine ID. |
| AC1 needs at least 22 °C on the same water supply as EC1 and EC2. | `condenser_water`, `cooling_water_in_min_c`, variable-speed fans and `cop_by_condenser_entering_c`. | Locks AC1 out whenever the coldest water is below 22 °C. |
| Towers reject cooling plus compressor power or driving heat. | Chiller COPs and `heat_rejection_kw_per_cell_by_wet_bulb_c`. | Counts cooling alone and always counts both cells. |
| Generators supply reactive power, which changes the grid capacity left for imports. | `generator.control` says overexcited at fixed power factor. `supply.json` limits import to 1,220 kVA. | Uses the site's entire reactive demand at the grid. |
| The engine fuel tables use net calorific value (CV). Billing uses gross CV. | `fuel_basis`, `billing_basis` and `gross_to_net_cv_ratio` in the plant and supply files. | Divides engine fuel by 1.108 instead of multiplying. Boiler efficiencies already use gross CV. |
| Local dates select the weekday or weekend tariff. | `import_rates_p_per_kwh.time_basis` in [`supply.json`](../tasks/energy-centre-dispatch/environment/data/supply.json). | Counts UTC days since the epoch and prices a summer Saturday as Friday. |

### A half-hour that needs the header

At 00:00 on h1, [site demand](../tasks/energy-centre-dispatch/tests/days/h1/demand.csv) is
1,247.5 kW before chillers and auxiliaries. [Solar output](../tasks/energy-centre-dispatch/tests/days/h1/weather.csv)
is zero. Even with zero reactive power, 1,220 kVA could supply at most 1,220 kW.
Yet GE2 at minimum output produces 590 kW of HT heat. The buildings and pipe losses can
take only 231.7 + 75 = 306.7 kW. GE1's minimum heat output is higher still.

AC1 can use the surplus. The wet-bulb temperature, a measure of evaporative cooling potential,
is 14.7 °C. The tower's approach is 4 K, the gap above wet bulb at its coldest operating point.
The minimum leaving temperature raises `14.7 + 4` to 21 °C. The shipped code stops there.
Variable-speed fans allow a higher setpoint. At 22 °C AC1 can run and the electric chillers
must use their COPs at 22 °C too. On the visible day the coldest water is already 22.4 °C.

### Other faults in the planner

- `data.py` selects weather by UTC date. Match each local timestamp to the same instant in UTC.
  Midnight on h1 corresponds to 23:00 UTC the previous day.
- `plant.py` draws one line through the endpoints of each engine curve. Fuel and HT output
  both need the middle point. Interpolate between adjacent points.
- `optimize.py` checks whether an outage covers the start of a period. The output is held for
  30 minutes, so an outage from 14:10 to 14:25 also rules out the 14:00 period.
- The same module picks the cheapest half-hour in isolation. Starting GE1 costs £38 and
  starting GE2 costs £27. Include these costs in the decision and bill, including transitions
  from `running_at_midnight`.

## What changes on the hidden days

The visible Tuesday has outages of GE1 and B2. The four other days keep the plant and tariffs
fixed. Their 23 outage entries use names present in the plant data. Each link opens the schedule.

| Day | What the schedule tests |
|---|---|
| [h1, Sat 8 Aug](../tasks/energy-centre-dispatch/tests/days/h1/status.json) | Both engines start the day running. CT2 goes out at 06:40, EC1's condenser at 07:10 and GE1 at 11:20. Count tower cells and apply the weekend tariff. |
| [h2, Wed 14 Jan](../tasks/energy-centre-dispatch/tests/days/h2/status.json) | Combine four GE2 outages with loss of its jacket water and exhaust recovery. GE1 loses its intercooler and later its radiator. B1 has a 15-minute outage. Net reactive power can be negative. |
| [h3, Mon 20 Apr](../tasks/energy-centre-dispatch/tests/days/h3/status.json) | Neither engine is running at midnight. AC1 loses its absorber and condenser, then its generator for ten minutes. Trace LT radiator 2 to GE2 and account for EC1 maintenance. |
| [h4, Wed 29 Jul](../tasks/energy-centre-dispatch/tests/days/h4/status.json) | GE1 is initially running with its radiator going out at midnight. Its intercooler follows. With PHE1 out, only AC1 can take HT heat. Handle both electric chiller outages and overlapping PV1 outages. |

## How a plan earns reward

[`test_plans.py`](../tasks/energy-centre-dispatch/tests/test_plans.py) applies 11 tests per day.
The first run supplies the plan for ten checks. The eleventh compares the parsed `date`,
`periods` and `summary` with a second run. Formatting differences are harmless.
One failed check or setup error anywhere makes the reward zero.

[`Day.true_flows`](../tasks/energy-centre-dispatch/tests/reference.py) reads the original data
and recomputes fuel, heat, electrical loads, reactive power, starts and cost from unit outputs.
The tests check the date and 48 ordered starts, ratings, outages, balances and reported figures.
For example, HT output minus AC1 driving heat must be nonnegative and must vanish when PHE1
is out. Add the boilers to that difference to get building heat plus the 75 kW loss.

`Day.least_cost` independently solves a whole-day mixed-integer linear program (MILP).
Binary variables select engine states, ordered curve segments and the shared header mode.
Starts link consecutive periods. The objective includes gas, maintenance, start costs and
imports less export revenue. SciPy's `milp` uses a relative gap target of `1e-9`.
The cost test compares recomputed cost with this bound, so understating a total cannot help.

The [oracle](../tasks/energy-centre-dispatch/solution/app/planner/optimize.py) instead enumerates
engine segments and header modes in half-hour linear programs. A dynamic program selects the
cheapest path through the four engine states. The verifier imports none of the oracle's code.

### Tolerances

The shipped writer rounds to three decimals. The checks allow rounding and numerical error
when combining outputs. The grid needs a further allowance for the linear approximation.
For reporting, the absolute terms cover small values and the relative terms scale with use.

| Check | Acceptance rule |
|---|---|
| Ratings and availability | 0.5 kW at either bound, including zero for unavailable units. Engines above 0.5 kW must be available and in their operating range. |
| AC1 mode | Above 0.01 kW of cooling, enforce the warmer minimum. This excludes solver noise without using the larger rating allowance to switch modes. |
| Electricity, heat and cooling | Absolute residual at most 1 kW each. PHE1 direction, PHE1 outage and tower capacity also allow 1 kW. |
| PV and grid | 0.5 kW on PV bounds, import/export nonnegativity and the 250 kW export limit. Apparent import may exceed 1,220 kVA by at most 0.5 kVA. |
| Grid flags | At or below 1,219.5 kVA the flag must be JSON `true`. Above 1,220.5 kVA it must not be `true`. Either passes in between. The daily flag must be a JSON boolean, true only if every half-hour's flag is `true`. |
| Half-hour gas | Maximum absolute error ≤ 0.5 kWh + 0.2% of the day's largest recomputed half-hour gas use. |
| Half-hour cost | Each absolute error ≤ £0.05 + 0.2% of the absolute recomputed cost for that period. |
| Daily reports | Use the larger of 0.1% and an absolute allowance of 1 kWh for gas, 0.5 kWh each for imports and exports, or £0.50 for cost. Starts must match exactly. |
| Least cost | Recomputed daily cost ≤ MILP cost + the larger of £0.50 and 0.02% of MILP cost. |

The grid test uses `hypot(import_kw, site_kvar - engine_kvar)`. The MILP uses 181 tangents
one degree apart, allowing under 0.05 kVA of excess at this radius. The oracle's recomputed
cost came within £0.0003 of the bound on all five days. [Fault injection](../results/checks/mutants.txt)
checks whether these margins let specific wrong models through.

## Fairness and alternative readings

The output has no water temperature field. The instruction also leaves two accounting choices
open. The cost bound uses a conservative convention for each. The feasibility checks allow
both readings, so a physically consistent plan can come in below the bound.

- **AC1 auxiliaries.** The MILP reserves tower capacity for their heat. The tower test omits
  that contribution. The electricity balance always includes their power.
- **Partial PV outage.** The MILP takes zero PV for the whole affected period. The test allows
  up to the forecast scaled by minutes in service, merging overlapping outages first.
- **Warmer water.** The MILP uses the coldest water for each mode. The verifier infers compressor
  power from the electric balance and limits it to the interval from that minimum temperature
  to the last COP table point (34 °C). The curves are continuous and monotone, so any total
  in that interval is attainable on one header. Zero electric cooling leaves no such flexibility.

Two [models given only the prompt, plant and a sample schedule](../results/checks/fairness-precheck/README.md)
linked each radiator to the same engine as the verifier.
The header control remains implicit. For engineering context, see the
[control sequence webinar, slide 31](https://broadusa.com/broad/wp-content/uploads/2021/06/2.-Control-Sequence-and-Interface-Webinar-2021.pdf)
on maintaining inlet temperature and [derate event reporting, slides 19–21](https://nerc.com/pa/RAPA/gads/GADSTraining/2025_Conventional_GADS_Training_Module_06_Derate_Event_Reporting.pdf)
on component outages affecting dependent plant.

## Isolation and reward handling

[`task.toml`](../tasks/energy-centre-dispatch/task.toml) selects a separate verifier image.
Harbor transfers only `/app/dispatch.py` and `/app/planner`.
[`tests/Dockerfile`](../tasks/energy-centre-dispatch/tests/Dockerfile) bakes in the tests,
reference model and inputs under `/tests` and removes group and other access.

[`test.sh`](../tasks/energy-centre-dispatch/tests/test.sh) sets the log directory to mode 700
and initializes reward to zero. Each run gets a fresh working directory and data copy.
The tool runs as `nobody` with no supplementary groups. The prompt gives it two minutes.
The harness allows 150 seconds for machine variation and discards output on timeout or error.
It kills remaining processes owned by that UID after each run and copies only a regular,
non-symlink plan to the private plan directory.

Finally pytest writes the CTRF report. The script removes any competing `reward.json`
in case the log mount ignored permissions, then writes `reward.txt` from pytest's exit status.
The [local evaluator](../tools/eval_energy.py) runs the same tests without this isolation.
