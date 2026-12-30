# EDA Agent 知识库：按软件分门别类

> 本目录是“会做事的规则 + 可复现脚本 + 失败/成功证据”，不是软件说明书摘抄。
> 通用规则只写一份，放在 `shared/`；各软件只写自己的对象模型和专用写入方式。
> 当前版本 **1.3.14**：嘉立创 PCB 自研布线规则补充真实跑道形 OVAL 焊盘、A* 源格异网禁布过滤、多引脚总线逃逸顺序调度和电源接口朝外平行板框；Proteus 图面布局与跨阶段移交规则 `proteus/rules/layout-and-cross-stage-handoff.md`、AT89C51 多路复用数码管规则 `proteus/rules/at89c51-traffic-sim.md` 继续有效；共用工程算法与规则沉淀原则 `shared/rules/general-engineering-principles.md` 补充“自动生成结果只是初稿”；嘉立创 EDA CLI 主线已补齐自研布局布线、双面 GND 铺铜、几何与 DRC 验收经验。完整项目复盘见 [`easyeda/experience/traffic-light-rebuild-2026-12-30.md`](easyeda/experience/traffic-light-rebuild-2026-12-30.md)、[`easyeda/experience/vending-machine-2026-12-25.md`](easyeda/experience/vending-machine-2026-12-25.md) 和仓库 `docs/14-项目经验总结.md`。

## 项目主线：`jlccli` 原理图 → PCB

**主线交付物永远是 `jlccli` / 嘉立创 EDA 完成的原理图和 PCB。** CircuitJS、NI Multisim、Proteus 都是辅助仿真验证：用于参数/逻辑/时序的旁证、问题复现和定位，不是主线交付的替代品。遇到项目级任务，先做主线；只有任务明确落到某个辅助仿真文件或某个仿真问题时，才进入对应后端。本目录中 Multisim 的篇幅最多，是因为它刚经历了一轮完整的失败/成功复盘，**不是因为它变成了主线**。

## 30 秒路由

| 用户要做的事 | 先读 | 用什么 |
|---|---|---|
| **画/改嘉立创 EDA 原理图、PCB、`.eprj3/.epcb2` 主线任务** | [`easyeda/AGENT.md`](easyeda/AGENT.md) + [`README.md`](easyeda/README.md) | **`jlccli` / `lceda-pro`、仓库 `docs/08`–`docs/10`、`src/` 解析器** |
| 修一份 `.ms14`：引号、网络、导线、T 接点、撤销崩溃 | [`multisim/AGENT.md`](multisim/AGENT.md) | `multisim/scripts/`，尤其是 `rebuild_vending_machine.py`、`audit_multisim.py` |
| Multisim 模拟时间/交互仿真设置 | [`multisim/rules/04-validation-release.md`](multisim/rules/04-validation-release.md) | `set_simulation_time.py` |
| 判断一份 Multisim 文件到底能不能交 | [`shared/rules/evidence-and-acceptance.md`](shared/rules/evidence-and-acceptance.md) + Multisim 验证规则 | `verify_multisim.py` + `audit_multisim.py` + 用户原生操作 |
| Proteus 辅助仿真（含 AT89C51 单片机） | [`proteus/README.md`](proteus/README.md) + [`proteus/rules/at89c51-traffic-sim.md`](proteus/rules/at89c51-traffic-sim.md) + [`proteus/rules/layout-and-cross-stage-handoff.md`](proteus/rules/layout-and-cross-stage-handoff.md) | 仓库内 `sim_backend/proteus`、`docs/12` |
| CircuitJS 网页讲解/辅助仿真 | [`circuitjs/README.md`](circuitjs/README.md) | `templates/gate-template.html`、`lib/circuitjs/` |
| 想新增一条经验或一个脚本 | [`shared/rules/learning-loop.md`](shared/rules/learning-loop.md) | [`shared/templates/lesson-template.md`](shared/templates/lesson-template.md) |
| 自研算法/后处理/规则沉淀的通用原则 | [`shared/rules/general-engineering-principles.md`](shared/rules/general-engineering-principles.md) | 先按原则归纳机制，再落到具体软件规则与经验证据 |

## 目录

```text
agents/
├─ VERSION / CHANGELOG.md
├─ README.md                       ← 你在这里
├─ shared/                         ← 所有软件共用，不重复造轮子
│  ├─ AGENT.md                     ← 总操作规程（身份、状态机、权限）
│  ├─ rules/reading-writing-contract.md
│  ├─ rules/evidence-and-acceptance.md
│  ├─ rules/learning-loop.md
│  ├─ rules/general-engineering-principles.md
│  ├─ templates/                   ← 新规则/新教训的固定格式
│  └─ scripts/artifact_manifest.py ← 给交付物做哈希清单
├─ easyeda/README.md               ← 主线：嘉立创 EDA / jlccli 原理图与 PCB
├─ multisim/                       ← 辅助仿真专项：有最完整真实正反例
│  ├─ AGENT.md
│  ├─ rules/                       ← 对象模型、读写、布线、验收
│  ├─ experience/                  ← 自动售卖机复盘、失败账本、成功配方
│  ├─ scripts/                     ← 可直接运行的 Python
│  ├─ examples/vending-machine/    ← 成功样例、基线、路由报告、验收数据
│  └─ tests/test_golden_vending.py
├─ proteus/README.md               ← 辅助仿真：Proteus 入口
│  └─ rules/                       ← 电气/模型规则 + 图面布局与跨阶段移交规则
└─ circuitjs/README.md             ← 辅助仿真：CircuitJS 入口
```

## 最重要的六条（完整版在 shared）

1. **原件是证据，不是草稿。** 先在只读副本上解析并记 hash；新文件另起名称，失败文件只进历史，不回写成功版。
2. **几何正确 ≠ 原生对象正确。** 看起来连到引脚的折线，可能只是裸 `CIITLinkComp`；引脚连接件、锚点、节点、导线、T 接点都要形成双向闭环。
3. **静态检查通过 ≠ 可撤销。** `problems=0` 只说明检查器能重建连通图；L3 必须由真实软件里的移动/撤销/仿真给出证据。
4. **失败要留下信息。** 记录版本、症状、静态数据、根因假设、排除方法和下一次具体改动；不要在同一坏方案上换皮。
5. **经验要能变成检查。** 新教训必须落到一条规则、一个脚本/回归断言或一个明确的用户验收步骤，否则只是故事。
6. **规则写机制，证据留项目。** 算法与后处理问题按 `general-engineering-principles.md` 归纳为可迁移原则；具体坐标、参数和单次结果放经验文件。

## 证据等级一眼懂

| 等级 | 名称 | 典型证据 | 能宣称什么 |
|---|---|---|---|
| L0 | 解析 | XML 可解码、对象计数、引脚坐标 | 文件读得到了，结构概况 |
| L1 | 结构检查 | `check_file().problems == []` | 连通图与自检规则通过，**不等于原生可撤销** |
| L2 | 关系审计 | 锚点/连接件/节点/T 接点/文字/导线双向一致；目标网络成员与参考一致 | 语义对象关系完整 |
| L3 | 原生验收 | 用户实际打开、拖一个器件、`Ctrl+Z`、`F5`/仿真 | 可以称为“可用”；没有这一步不得冒称 |

级别不是替代关系：L0→L3 是**累加**的。最终交付应同时报告各级证据和保留的 warning。

## 辅助仿真的可复现黄金样例（不是项目主线交付）

`multisim/examples/vending-machine/重建_07_层关系重建.ms14`

- 45 个零件，43 个网络；146 个接线引脚、6 个故意 NC。
- 161 根导线、146 个引脚锚点、58 个 T 接点 owner / 176 个 member、43 个网络文字对象。
- `problems=0`；`warnings=1`（不同网络十字交叉 181 处，无导线重叠短路、无穿元件告警）。
- 用户已实际打开确认“终于可以了”。**凡修改脚本或复用该方法，必须重新用原生软件验收，不能借这次结论给自己背书。**

## Agent 的工作口号

> 先读模型，再碰文件；语义重建，不做补画；每层可查，证据分级；失败入账，规则升级。
