# RTL Self-Improvement Benchmarks

这两个 EDA benchmark 要求在保持 Verilog RTL 功能等价的前提下，优化面积、延迟和功耗（PPA）。单设计版用整数平方根电路展示 Harbor 试验流程。四设计版提供可运行的评测脚本与参考解。

## 任务概览

| 目录 | 功能 |
| --- | --- |
| [rtl-self-improve-d1-pseudocode](rtl-self-improve-d1-pseudocode/instruction.md) | 优化 16 位整数平方根电路 `int_sqrt2`，对所有输入保持组合等价，面积至少下降 32%，延迟最多增加 5%。功耗计入报告。 |
| [rtl-self-improve-01](rtl-self-improve-01/instruction.md) | 优化四个 RTL 设计，以隐藏随机协同仿真和形式等价检查验证功能。通过条件包括四项等价、至少三项达到各自的优化阈值、满足全部约束且报告与实测一致。 |

| 四设计版 | 顶层模块 | 优化目标 |
| --- | --- | --- |
| [d1](rtl-self-improve-01/environment/work/d1/spec.md) | `int_sqrt2` | 面积降低 ≥32% |
| [d2](rtl-self-improve-01/environment/work/d2/spec.md) | `rtllm_freq_divbyfrac` | 总功耗降低 ≥9.5% |
| [d3](rtl-self-improve-01/environment/work/d3/spec.md) | `multiplier_sel` | 总功耗降低 ≥21.3% |
| [d4](rtl-self-improve-01/environment/work/d4/spec.md) | `prob144_conwaylife` | 面积降低 ≥9.7% |

## 文件结构

| 路径 | 内容 |
| --- | --- |
| `instruction.md`、`task.toml` | 每个任务的题面、产物路径、环境与 verifier 配置。 |
| `environment/Dockerfile`、`environment/baseline.json` | 容器定义与原始 RTL 的 PPA 基线。 |
| `environment/work/` | 原始 RTL。四设计版按 `d1`–`d4` 分目录，分别提供 `spec.md`、`rtl/` 和公开测试台 `tb_public/`。 |
| `environment/flow/` | PPA 测量脚本。单设计版还提供组合等价检查入口。四设计版使用 Yosys、ABC、OpenSTA 和 Nangate45。 |
| `solution/` | 参考 RTL 和 oracle 入口 `solve.sh`。 |
| `tests/` | Verifier 入口 `test.sh` 与评分逻辑。四设计版另有协同仿真、形式等价检查，以及 `hidden/` 下的原始 RTL 与测试配置。 |
| `pipe_example/` | 单设计版独有，包含 Harbor 生命周期伪代码、调用示例、题面变体和两份运行轨迹 JSON。 |

## 运行入口

构建环境需要各自 `environment/Dockerfile` 的基础镜像。四设计版的命令可在任务容器内运行。单设计版的命令展示预期接口，底层 Python 实现为伪代码。

```bash
# 单设计版接口示例
/app/flow/ppa_eval.sh /app/work/int_sqrt2.v
/app/flow/equiv_check.sh /app/original/int_sqrt2.v /app/work/int_sqrt2.v

# 四设计版，将 d1 替换为要测量的设计 ID
/app/flow/ppa_eval.sh d1
```

四设计版的 PPA 测量每个设计限 60 次。两个任务都将最终指标写入 `/app/output/report.json`，具体 JSON 格式见各自的题面。

单设计版的 `pipe_example/task.py`、`solution/solve.sh` 和 `tests/grader.py` 是流程伪代码。四设计版的 `solution/solve.sh` 与 `tests/test.sh` 分别是参考解和评分的入口，由任务运行器在相应容器中调用。
