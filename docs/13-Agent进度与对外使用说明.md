# Agent 进度与对外使用说明

## 一、当前结论

仓库 `https://github.com/KNUCLEUS/jlc_eda_ai` 定位为 **从仿真到实物的硬件全流程 Agent**，覆盖需求 → 网页原理图讲解 → 按需仿真 → 嘉立创 EDA 原理图 → PCB → 实物。当前处于示例网表与 `.eprj3` 工程解析、图结构、规则解释与拒答、统一 CLI、静态网页讲解模板可运行阶段；Agent 规则库 v1.3.13 已沉淀嘉立创原理图写回、PCB 自研布局布线、通用工程原则、Proteus 单片机仿真规则（AT89C51 隐藏电源、模拟上拉、位选下拉与整周期验收）、图面布局与跨阶段移交规则和交通灯控制板max 实物验证案例；RAG/模型生成与交互 Web 联动未实现。

已验证状态：

- `py -3 tests/run_tests.py`：3/3 PASS，拒答 1/1（Python 3.8.10 与 3.13.16 均通过）
- `py -3 tests/test_eprj3.py`：12 项 OK
- `py -3 tests/test_explain.py`：3 项 OK
- 测试真实执行 `src/parser -> src/graph -> src/explain`，并覆盖 `.eprj3` 夹具与引脚名/自动网络名场景。
- 嘉立创 EDA 实测：数字钟原理图/PCB DRC 0；自动售卖机原理图 v8 与 PCB 自研布局布线（DRC 0，待界面人工验收）；交通灯控制板max 实物上电验证成功。
- Proteus 实测：交通灯控制板 40 器件仿真经 A3 居中布局重排并用真实 PDS 8.17 SP2 运行整周期复核（32 帧/30 秒四相位，状态栏 `ANIMATING`，无报错框）；调试图归档在 `_dbg/debug_images`，根目录无散落截图。

## 二、已经完成的内容

### 1. 项目文档与验收框架

- 立项申报书与目标验收表：明确全流程定位和三项量化目标；
- 技术方案、评审要点对照已区分“当前已实现”与“后续规划”；
- 演示脚本、复现说明、工作日志已按当前实际能力更新。

### 2. 解析层 `src/parser`

- `.net` 文本网表解析：元件、类型、参数、引脚网络；
- `.eprj3` 工程只读解析：`.esch2` 记录流、组件/引脚/网络、电源符号与网络标签、同名网络跨页合并；
- 同 Designator 多部件聚合为一个器件，保留 `units[]` 与每单元引脚信息；
- 提取 `value`（优先 `Value/Name/Comment/Part Value`，回退 `DeviceName`）与 `footprint` 字段；
- 支持引脚或导线端点落在导线中段的 T 接，交叉导线中点不误连；
- 器件类型识别修正 `CN*` 连接器、`SW*` 开关等前缀顺序。

### 3. 图结构 `src/graph`

- 已实现 component、net 节点与边，节点 ID 使用 `comp:<ref>`、`net:<net>` 前缀；
- 识别 VCC/GND/+5V/+3V3/VDD/VSS/AGND/DGND 等电源网络；
- 支持按网络查元件、按位号查器件、查找两网络之间的电阻。

### 4. 解释层 `src/explain`

- 基于 `pin_details[].name` 与连接关系解释，不再依赖固定网络名；
- 覆盖同相放大器和 74HC138 驱动 LED 两个示例拓扑；
- 74HC138 支持低电平灌电流和高电平拉电流两种 LED 接法，并给出对应点亮条件；
- 关键供电/反馈/输出回路缺失时拒答；
- 规划中：RAG 检索 `data/datasheets`、模型生成、置信度输出。

### 5. CLI 与网页模板

- 统一 CLI：`py -3 -m src.cli parse|explain <工程或网表>`，支持 `--out` 输出 JSON；
- `templates/gate-template.html`：默认只显示电路图和右侧解释；未配置 `CIRCUIT.sim` 时，仿真框、波形窗、`analysis.wave` 和 `analysis.simWatch` 全部隐藏；
- 配置 `CIRCUIT.sim` 后加载本地 `lib/circuitjs/` 仿真与真实采样波形；
- 当前不做交互式 Web 图元联动与 Web API。

### 6. 嘉立创 EDA 实测记录

数字钟录屏工程已完成原理图与 PCB 复核，记录在 `docs/10-工作日志.md`：

- 原理图：43 个器件、67 个 VCC/GND 符号、9 个 NC、88 个网络，原理图 DRC 0；
- PCB：30 个器件、324 个焊盘、88 个网络、697 段走线、18 个过孔、1 块底层 GND 覆铜，DRC 0；
- 板框约 99.06 × 99.06 mm；
- 尚未完成安装孔、装饰丝印、实物打样、程序兼容和上电实测，且后续不再继续实物验证。

自动售卖机 PCB 最终在线回读：88.90×77.47 mm、32 封装、273 段走线、35 个过孔、双面 GND 填充 108/95 区、在线 DRC 0；尚待用户在嘉立创界面人工验收。

交通灯控制板max（最初版 CLI / Agent 制作）：原理图 38 器件 / 50 网络 / 0 `$1N`，0 error + 1 条 `ATTRMATCHCODE` warning；PCB 38 封装、124.46×58.80 mm、513 段走线、38 个过孔、DRC 0；用户确认实物上电验证成功，照片见 `demo/traffic-light-max/`，说明见 `docs/16-交通灯控制板max实物案例.md`。这是唯一实物验证案例，后续不再继续打样。

## 三、当前限制

- 解释层只覆盖两个示例拓扑，其他电路会拒答或需要新增规则；
- `.eprj3` 尚未解析 `.epcb2`（PCB）、图页图形坐标与 BOM 表格；
- 图结构尚未实现任意支路 BFS 与模块聚类；
- 没有接入 RAG/模型，没有交互 Web 联动；
- 演示视频仓库内文件/平台链接尚未补充（提交硬缺口；脚本见 `docs/04-演示脚本.md`）；
- 目标验收表 A1/A2 量化统计与 A4 A/B 测试待补。

## 四、别人现在可以怎样使用

```powershell
git clone https://github.com/KNUCLEUS/jlc_eda_ai.git
cd jlc_eda_ai

py -3 tests\run_tests.py
py -3 tests\test_eprj3.py
py -3 tests\test_explain.py

py -3 -m src.cli parse "工程目录或 .net"
py -3 -m src.cli explain examples\netlists\non-inverting-amp.net
```

网页模板直接用浏览器打开 `templates/gate-template.html`；仿真后端见 `sim_backend/README.md`、`docs/11`、`docs/12`。
