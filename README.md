# 从仿真到实物的硬件全流程 Agent

> 参赛话题：**#嘉立创EDA AI生态热身赛**

目标是把 **需求 → 网页原理图讲解 → 电路仿真 → 嘉立创 EDA 原理图 → PCB → 实物** 的硬件开发流程，沉淀成一套可复用的 AI Agent 工作流。

当前仓库可运行的部分：示例网表解析、`.eprj3` 工程只读解析、图结构、规则解释与拒答、统一 CLI，以及网页原理图讲解模板；后续补 RAG/模型生成、`.epcb2` 数据解析与更多拓扑。交互式 Web 联动当前不做，仿真后端与嘉立创原理图/PCB 按文档流程单独取用。

## 流程：四步，每一步都能单独取用

```
需求 → ① 网页原理图讲解 → ② 电路仿真 → ③ 嘉立创EDA 原理图 → ④ PCB
```

| 步骤 | 单独能做什么 | 入口 |
|---|---|---|
| ① 网页原理图讲解 | 直接打开模板看分区/器件/芯片/逻辑结构/真值表；改 `CIRCUIT` 数据即可讲解自己的电路（不需要仿真也可看） | `templates/gate-template.html` |
| ② 仿真（三选一） | 只想跑仿真：CircuitJS 网页 / Multisim（`sim_backend/multisimforge`）/ Proteus（`sim_backend/proteus`），按需选一个 | `sim_backend/`、`docs/11`、`docs/12` |
| ③ 嘉立创EDA 原理图 | 用 `easyeda-cli` 按工作流绘制/复核原理图 | `docs/08`、`docs/09` |
| ④ PCB | 原理图 → PCB、DRC、覆铜（数字钟录屏实测：DRC 0） | `docs/10` |
| 支撑：解析与解释 | 解析：`py -3 -m src.cli parse "工程或网表"`；解释：`py -3 -m src.cli explain "工程或网表"` | `src/cli.py` |

> **不用跑完整链路**：每一步都可以单独拿出来用；整条链路只是把它们串起来。

## 当前状态

- [x] 比赛项目框架（目录、文档、验收表、测试骨架）
- [x] 示例网表解析器（元件、类型、参数、引脚网络）
- [x] 图元—引脚—网络图结构与电源网络识别
- [x] 规则解释与无依据拒答（覆盖同相放大器、74HC138 驱动 LED 两个示例）
- [x] 3 个可运行测试用例（真实走解析 → 建图 → 解释）
- [x] 网页原理图讲解模板 `templates/gate-template.html`（静态电路图 + 分区/器件/芯片/结构解释，默认不显示仿真）
- [x] 三套仿真后端资料入仓：CircuitJS 网页仿真、Multisim、Proteus
- [x] GitHub 仓库、自动上传脚本与 CI
- [x] `.eprj3` 工程解析（只读：组件/引脚/网络、跨页合并、多部件聚合、`value/footprint`、T 接、电源/网络标签）
- [x] 边界确认：交互 Web 联动不做，按需求只保留静态讲解模板 + 仿真区
- [ ] 全流程一键自动化（当前为 CLI 半自动流程，已录屏跑通仿真 → 原理图 → PCB）
- [x] 演示视频已录制（覆盖仿真→原理图→PCB 全流程，待补社交平台链接）

## 对嘉立创 EDA CLI 的贡献

- 用嘉立创 EDA 专业版 `lceda-pro` CLI 从空白工程跑通六位数字钟：原理图 43 个器件、88 个网络、DRC 0；PCB 30 个器件、324 个焊盘、88 个网络、697 段走线、18 个过孔、1 块底层 GND 覆铜、DRC 0，板框 99.06 × 99.06 mm。
- 沉淀可复用的 CLI 操作规范：先读源数据 → 布局 → 接线 → 保存回读 → 网表逐引脚对账 → DRC；有头会话、默认网格、先布局后接线、同网络并总线、每区域一组 VCC/GND 就近连接。
- 记录真实工程中定位到的问题与处理方式：多子部件 `INCONPARTATTR`、VCC 标识落在合并共线段中点导致网络孤立、自动布线后 0.01 微短线导致 No Connection、GND 加粗与 DRC 间距冲突；可作为官方 CLI 的回归用例和使用文档素材。
- 把嘉立创 CLI 接入 Agent 执行层，与讲解网页、CircuitJS / Multisim / Proteus 仿真、解析与解释 CLI 串成可复现流程；当前为 CLI 半自动 + 人工验收，不是一键全自动。
- 完整说明见 [`参赛材料/官方项目汇报.md`](参赛材料/官方项目汇报.md)。

## 快速开始

```powershell
# 1. 环境自检
python --version

# 2. 运行测试（真实解析、建图与解释流程）
python tests/run_tests.py
python tests/test_eprj3.py
python tests/test_explain.py
```

预期输出：`run_tests.py` 3 个用例全部 `PASS`，拒答用例 `1/1`；`.eprj3` 与解释层单测全部 `OK`，退出码 0。

```powershell
# 解析 .eprj3 工程或 .net 网表，输出 JSON
python -m src.cli parse "工程目录或网表路径"

# 解析并解释
python -m src.cli explain examples\netlists\non-inverting-amp.net
```

网页原理图讲解页直接用浏览器打开 `templates/gate-template.html` 即可查看。

> Windows 上若 `python` 是 Microsoft Store 占位程序（报 exit 9009），把命令换成 `py -3`（如 `py -3 tests\run_tests.py`）。
> 仿真区使用仓库自带的本地 CircuitJS 资源 `lib/circuitjs/`，只有配置 `CIRCUIT.sim` 时才会加载，不需要联网；若浏览器限制本地文件，可在仓库根目录运行 `py -3 -m http.server 8000`，再访问 `http://localhost:8000/templates/gate-template.html`。

## 给别人用：先拉取，再使用

> 这是一个**持续更新**的仓库：第一次先 clone，之后每次使用前先 `git pull` 拉最新版。

```powershell
# 第一次：拉取
git clone https://github.com/KNUCLEUS/jlc_eda_ai.git
cd jlc_eda_ai

# 以后每次使用前：更新到最新
git pull

# 自检（3/3 PASS + 12 项 .eprj3 回归 + 3 项解释层单测）
py -3 tests\run_tests.py
py -3 tests\test_eprj3.py
py -3 tests\test_explain.py
```

拉下来之后，按需**单独使用任意一步**（不必跑完整链路）：

- 讲解 → 浏览器打开 `templates/gate-template.html`（默认静态讲解；配置 `CIRCUIT.sim` 后显示本地仿真区）；
- 仿真 → `sim_backend/` 三选一（CircuitJS / Multisim / Proteus）；
- 解析/解释 → `py -3 -m src.cli parse|explain "你的工程目录或网表"`；
- 原理图 / PCB → 按 `docs/08`~`docs/10` 的工作流。

没有第三方 Python 依赖（只用标准库）；Multisim/Proteus 后端是可选的，需要本机装有对应软件，见 `docs/11`、`docs/12`。

## 网页原理图讲解模板

`templates/gate-template.html` 是项目讨论阶段确定的静态讲解页模板，数据集中在页面内的 `CIRCUIT` 对象，覆盖标题、需求、区域划分、器件、端口、导线、分区解释、芯片说明、逻辑结构分析、真值表与引脚分配。

- 默认只渲染**电路图 + 右侧解释**，不显示仿真区、波形窗、`analysis.wave` 和 `analysis.simWatch`。
- 只有用户明确要求看仿真时，才在 `CIRCUIT` 中补充 `sim` 配置并接入 CircuitJS；没有 `sim` 字段时相关仿真界面全部隐藏。
- 模板与 CircuitJS 的配合方式及数据结构见 `docs/08-工作流程与约束.md`、`docs/09-数据模型与映射算法.md`。

## 目录结构

```
嘉立创/
├─ README.md                 # 本文件（中文说明，含比赛话题）
├─ LICENSE                   # LGPL-2.1
├─ docs/                     # 立项书、验收表、技术方案、演示脚本、复现说明、仿真后端手册
├─ sim_backend/              # 仿真后端：CircuitJS 网页端、multisimforge、proteus
├─ lib/circuitjs/            # 本地 CircuitJS 资源（模板仿真区用；第三方，见其 README）
├─ templates/                # 网页原理图讲解模板
├─ src/                      # 源码：parser / graph / explain / cli / web / api
├─ data/                     # 知识库：数模电芯片摘要（datasheets/）+ 课程框架（textbooks/）
├─ tests/                    # 3 个用例 + 人工标注 + .eprj3/解释层单测
├─ examples/                 # 示例网表
├─ submissions/              # 外部投稿实例（网页原理图 / 嘉立创原理图 / PCB，PR 审核收录）
├─ demo/                     # 演示视频、截图
├─ scripts/                  # setup / run / check 脚本
├─ agents/                   # 按软件分类的 EDA Agent：规则/经验/脚本/回归样例
├─ 参赛材料/                  # 提交清单、报名信息
└─ .github/                  # PR / Issue 模板
```

## 验收指标（详见 docs/02-目标验收表.md）

| 指标 | 目标 | 验证方式 |
|---|---|---|
| 核心模块与元件角色准确率 | ≥ 90% | 人工标注对照测试 |
| 无依据电路拒答率 | 100% | 残缺/超纲电路测试 |
| 新手任务完成率 | ≥ 80% | A/B 用户测试 |

## 项目边界

整体目标是 **从仿真到实物的全流程 Agent**：以网页原理图讲解为入口，按需接入 CircuitJS、Multisim 或 Proteus 仿真，再进入嘉立创 EDA 原理图、PCB 与实物复现。当前版本可对示例 `.net` 与 `.eprj3` 工程做只读解析、建图和规则解释，并提供静态网页讲解模板与统一 CLI；仿真默认不启用，用户明确要求时才接入。

## 文档

- [立项申报书](docs/01-立项申报书.md)
- [目标验收表](docs/02-目标验收表.md)
- [技术方案](docs/03-技术方案.md)
- [演示视频脚本](docs/04-演示脚本.md)
- [复现说明](docs/05-复现说明.md)
- [评审要点对照](docs/06-评审要点对照.md)
- [开发计划](docs/07-开发计划.md)
- [工作流程与约束](docs/08-工作流程与约束.md)
- [数据模型与映射算法](docs/09-数据模型与映射算法.md)
- [工作日志](docs/10-工作日志.md)
- [Multisim 仿真后端使用手册](docs/11-Multisim仿真后端使用手册.md)
- [Proteus 仿真后端使用手册](docs/12-Proteus仿真后端使用手册.md)
- [Agent 进度与对外使用说明](docs/13-Agent进度与对外使用说明.md)
- [仿真后端总览](sim_backend/README.md)

## 按软件分类的 EDA Agent 知识库（新）

> **主线不因新增资料而改变：`jlccli` / 嘉立创 EDA 的原理图和 PCB 是主交付物；CircuitJS、NI Multisim、Proteus 都是辅助仿真验证。** `agents/` 中 Multisim 文档较详细，只是因为它经历了完整的失败/成功专项复盘，不代表它是项目主线。

`agents/` 把本项目真实经验整理成可执行、可验收、可持续改进的 Agent：**共用规则只写一份，软件专用对象模型与写入方式各自分目录**。

- **总入口/主线优先级**：[`AGENTS.md`](AGENTS.md)、[`agents/README.md`](agents/README.md)
- **嘉立创 EDA / `jlccli` 主线**：[`agents/easyeda/AGENT.md`](agents/easyeda/AGENT.md)、[`README.md`](agents/easyeda/README.md)（原理图→PCB主线、原生写入、回读网表/DRC、既有实测经验）
- **NI Multisim 14（辅助仿真）**：[`agents/multisim/AGENT.md`](agents/multisim/AGENT.md)
  - 规则：[`rules/`](agents/multisim/rules/)：原生对象模型、完整读写契约、布线几何、验证发布
  - 经验：[`experience/case-study.md`](agents/multisim/experience/case-study.md)、[`failure-ledger.md`](agents/multisim/experience/failure-ledger.md)
  - 可运行脚本：[`scripts/`](agents/multisim/scripts/)（完整关系重建、L1 checker、L2 relationship audit、仿真时间设置）
  - 用户已确认可用的黄金样例（辅助仿真专项，不是项目主线）：[`重建_07_层关系重建.ms14`](agents/multisim/examples/vending-machine/重建_07_层关系重建.ms14)：146 引脚锚点、161 导线、58 个真 T 接点 owner、43 个新网络节点与网络文字；`problems=0,warnings=1(交叉181),nets=43`
- **Proteus（辅助仿真）**：[`agents/proteus/README.md`](agents/proteus/README.md)（独立仿真后端入口；不套用Multisim对象格式）
- **CircuitJS（网页讲解/辅助仿真）**：[`agents/circuitjs/README.md`](agents/circuitjs/README.md)（本地讲解/仿真边界）
- **跨软件共用规则**：[`agents/shared/AGENT.md`](agents/shared/AGENT.md)（读取前先留证、原件只读、副本写入、重读验收、L0–L3 证据分级、失败入账）

> Multisim 辅助线的专项结论：**几何上画了线、甚至 `problems=0`，不等于原生文件可拖动/可撤销。** 这不是给主线换轨的理由；主线仍用 `jlccli` 交付原理图/PCB，仿真只提供辅助证据。专项检查工具留在 `agents/multisim/scripts/`。

## 许可证

LGPL-2.1，见 [LICENSE](LICENSE)。
