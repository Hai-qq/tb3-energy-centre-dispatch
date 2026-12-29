# energy-centre-dispatch：用一道完整的题看懂编程智能体的强化学习环境

医院明天怎么供电、供热、供冷，才能满足需求又最省钱？这道题让编程智能体（coding agent）
修好医院能源站的调度程序。仓库给出了一套完整的强化学习（RL）环境，从题面、运行环境、
带隐藏测试的判分器（verifier）到参考解，还保留了真实模型交出的代码和判分记录。
你可以重跑测试，看看一份看似修好的程序究竟错在哪儿。

[![CI](https://github.com/Hai-qq/tb3-energy-centre-dispatch/actions/workflows/ci.yml/badge.svg)](https://github.com/Hai-qq/tb3-energy-centre-dispatch/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[English](README.md)

> [!NOTE]
> 这道独立编写的范例题沿用 Terminal-Bench 3 的格式，非官方题目，从未向 Terminal-Bench
> 提交，也未被收录。参考解和隐藏日数据都已公开，适合用来学习、改题或测试训练管线，
> 不适合用作保密评测集。题目文件保留了防污染标记（canary 字符串），请勿将这些文件放入训练语料。

## 一分钟看懂这道题

值班工程师每天晚上要排好第二天的供能计划。调度程序重写后还能运行，但预测用气量比
燃气表读数低，发动机也启停得太频繁。智能体拿到的是[这份故障描述](tasks/energy-centre-dispatch/instruction.md)、
Python 程序，以及设备参数、能源价格和一天的天气、检修、需求数据。

智能体要修好 `dispatch.py` 和 `planner/`。程序每次运行都要按原格式写出 `plan.json`，
列出全天 48 个半小时的安排和汇总数据。输入相同，计划就要相同。每天的计划须在两分钟内算完，
只能用 Python 3.13、NumPy 和 SciPy。

判分器用自己保存的数据运行修好的程序，检查设备能否按计划供能，重新计算账单，
再跟整日优化算出的成本上限比较。所有测试都通过，才能得到 1 分。

| 参数 | 取值 |
|---|---|
| 类别 | 运营／能源（Operations / Energy） |
| 智能体时限 | 8 小时 |
| 领域专家预计用时 | 4 小时 |
| 资源 | 2 个 CPU，4 GB 内存 |
| 奖励（reward） | 0 或 1 |
| 测试数 | 55 项，每天 11 项 |
| 运行次数 | 5 天 × 每天 2 次，其中 4 天对智能体隐藏 |

## 拆开看这套环境

| 部件 | 仓库文件 | 值得看什么 |
|---|---|---|
| 题面（prompt） | [instruction.md](tasks/energy-centre-dispatch/instruction.md) | 交代故障现象和交付要求，让智能体自己诊断。 |
| 运行环境（environment） | [environment/](tasks/energy-centre-dispatch/environment/) | 程序能跑，模型里的错误看似合理，数据又足以让人发现问题。 |
| 隐藏输入（hidden inputs） | [tests/days/](tasks/energy-centre-dispatch/tests/days/) | 保持设备不变，改变工况，让平时碰不到的约束起作用。 |
| 判分器 | [reference.py](tasks/energy-centre-dispatch/tests/reference.py)、[test_plans.py](tasks/energy-centre-dispatch/tests/test_plans.py) | 用独立模型重算能量流，再用整日混合整数线性规划（MILP）算出成本基准。 |
| 奖励与隔离 | [test.sh](tasks/energy-centre-dispatch/tests/test.sh)、[task.toml](tasks/energy-centre-dispatch/task.toml) | 只把交付代码带进独立的判分镜像，由 pytest 的结果决定奖励。 |
| 参考解（oracle） | [solution/app/](tasks/energy-centre-dispatch/solution/app/) | 用线性规划算每个半小时的出力，用动态规划决定全天怎么启停。 |
| 错误变体（mutants） | [energy_mutants.py](tools/energy_mutants.py) | 每次给参考解加回一个错误，看哪项测试能抓住它。 |
| 新测试日（fresh days） | [fresh_days.py](tools/fresh_days.py) | 随机抽取出题时没用过的可行工况，检验参考解。 |
| 试跑记录（recorded trials） | [答卷](results/trials/)、[逐次记录](results/trials.md) | 对照智能体的收尾消息、交付代码和实际判分。 |

## 难在哪儿

**冷却水温能不能调？** 吸收式制冷机（absorption chiller）用发动机余热制冷。
天气凉时，可以把各台制冷机共用的冷凝器冷却水母管（condenser water header）水温维持在
22 °C，让吸收式制冷机继续运行。水温升高后，电制冷机要多耗电才能提供同样的冷量。

**一个部件检修，哪些机组得跟着停？** 每台发动机的低温余热只有一台散热器可以排走。
检修单上只写了 `LT radiator 1`，要顺着回路查下去，才能知道 GE1 也得停机。

[设计说明](docs/design.md)用午夜的一个半小时算例解释了这些判断，也列出了判分容差。

## 结果一览

| 试跑或检查 | 结果 |
|---|---|
| Opus 5.5（Claude Code，推理强度 max） | 通过 2/8 次 |
| GPT-6.1 Sol（Codex，推理强度 xhigh） | 通过 0/6 次 |
| Harbor oracle（安装参考解） | 奖励 1 |
| Harbor nop（保留出厂程序） | 奖励 0 |
| 错误变体 | 抓到 42/42 个 |
| 新测试日 | 参考解通过 48/48 天 |

最初两次试跑后，改为每批两个模型各跑三次，直到有一批六次全败才停。第二批触发了这个条件。
[试跑结果](docs/results.md)列出了全部 14 次记录和停止规则。

## 快速上手

以下命令都在仓库根目录运行。**本地判分没有沙箱**，会用你的权限直接执行被测代码。
来路不可信的答卷请用 Harbor 判分。

### A．不用 Docker，在本机判分

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/eval_energy.py tasks/energy-centre-dispatch/solution/app
python tools/eval_energy.py tasks/energy-centre-dispatch/environment
```

第一条判分命令跑参考解，预期打印 `all tests pass`，退出码为 0。
第二条跑出厂程序，预期打印若干行 `FAIL`，按测试列出没过的日期，退出码为 1。
退出码 2 表示测试没有完整跑完，这次不算判过分。

### B．用 Harbor 跑参考解

先启动 Docker，确保 `uv` 可用。下面的命令会安装与 CI 相同版本的 Harbor。

```sh
uv tool install --python 3.13 "harbor==$(cat ci/tb3/harbor-version)"
harbor run -p tasks/energy-centre-dispatch --agent oracle --env docker --yes -o jobs --job-name oracle
python tools/check_harbor_job.py jobs/oracle 1
```

预期打印 `reward 1, 55 passed, 0 failed`。[复现说明](docs/reproducing.md)还介绍了怎么跑 nop 和真实模型。

### C．给自己的答卷判分

把 `<app-dir>` 换成你信任的答卷目录，目录下应有 `dispatch.py` 和 `planner/`。

```sh
python tools/eval_energy.py <app-dir>
```

不可信的答卷请用 [Harbor 重判脚本](scripts/replay_deliverable.sh)。

## 用它做模板出一道新题

下面的 `tools/` 位于仓库根目录，其余路径都从[题目目录](tasks/energy-centre-dispatch/)算起。

1. 换掉 `instruction.md` 里的故障描述，写清哪些输入可信、输出必须满足什么要求。
2. 同步修改 `environment/data/plant.json` 和 `tools/build_energy_days.py`，确保每条隐藏检修记录都能在可见数据里找到依据。
3. 让 `tests/reference.py` 和 `solution/app/` 各自实现求解逻辑，比较成本前先对齐计算口径。
4. 保留 `tests/test.sh` 里的两次运行检查。即便已经写出正确文件，随后崩溃也要判失败。
5. 在 `tools/energy_mutants.py` 里加入只修对一部分的常见答法，再用 `tools/fresh_days.py` 换工况试验。
6. 用 `tools/export_trials.py` 保存成功和失败的答卷。判分器改动后，用原答卷重判。

[开发回顾](docs/development.md)记录了哪些改动让题意更清楚，哪些尝试最终被舍弃。

## 仓库结构

| 路径 | 内容 |
|---|---|
| [tasks/energy-centre-dispatch/](tasks/energy-centre-dispatch/) | 完整题目和作者写的技术说明 |
| [docs/](docs/) | 设计、试跑分析、复现方法和开发经验 |
| [tools/](tools/) 和 [scripts/](scripts/) | 数据生成、判分、Harbor 试跑和审查工具 |
| [results/](results/) | 答卷、判分日志和审查结论 |
| [ci/tb3/](ci/tb3/) 和 [CI 工作流](.github/workflows/ci.yml) | 上游审查文件和本仓库的自动检查 |

## 局限

- 试跑次数少，何时停止又取决于结果，不宜据此给模型排名。
- 后续版本参考了早期试跑的表现。题面没有明说水温可以维持在 22 °C。
- 数据是合成的，新测试日沿用同一座能源站和相同的基础负荷曲线。
- 原始轨迹未公开。两次 `/cheat` 试跑能提供的对抗性证据很有限。

详见[局限与证据](docs/results.md#limitations)。

## 开发历史

改成现在这个结构之前的最后一次提交 [15fc800](https://github.com/Hai-qq/tb3-energy-centre-dispatch/tree/15fc800a5c48e8e348db0ce0337ec7facb629b9f)
保留了从 v1 到 v23 候选版本的完整开发过程和逐次试跑记录。

## 作者与 AI 使用说明

题目的设计和其中的取舍，大部分由作者 Qing Gao 本人完成。Claude Code 和 Codex 全程辅助，
代码和文档都有参与，同时也是试跑中接受评测的智能体。

## 数据

医院能源站、能源价格和每日数据均为合成数据。[生成脚本](tools/build_energy_days.py)
采用了英国医院能源站常见的设备参数。

## 许可证

本仓库采用 [Apache-2.0](LICENSE) 许可证。[`ci/tb3/` 中的上游文件](ci/tb3/SOURCE.md)
从 Terminal-Bench 原样复制，沿用相同的许可证。

## 引用

```bibtex
@misc{gao2026energy,
  author = {Gao, Qing},
  title  = {energy-centre-dispatch: A worked example of an {RL} environment for coding agents},
  year   = {2026},
  url    = {https://github.com/Hai-qq/tb3-energy-centre-dispatch}
}
```
