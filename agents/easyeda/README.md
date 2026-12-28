# 嘉立创 EDA / `jlccli` 主线 Agent 入口

> **项目主线交付物：`jlccli` 原理图 + PCB。** 本软件目录是最高优先级主线；仿真只是辅助验证。
> 正式操作规程先读 [`AGENT.md`](AGENT.md)，再按本文件的资料/经验索引执行。

> 先读 `../shared/AGENT.md` 与证据等级。EasyEDA 与 Multisim 的对象模型不同，**不得把 Multisim 的 writer 经验直接套到 `.eprj3/.epcb2` XML**。

## 权威资料（本仓库已有）

- 工作流程与约束：`docs/08-工作流程与约束.md`
- 数据模型与映射：`docs/09-数据模型与映射算法.md`
- 工作日志/实测：`docs/10-工作日志.md`
- 面向 Agent 的进度与对外边界：`docs/13-Agent进度与对外使用说明.md`
- CLI 工具：EasyEDA Pro `lceda-pro` / `easyeda-cli`（以本机安装和官方命令帮助为准）
- 只读解析层：`src/parser`（`.eprj3`）、`src/graph`、`src/explain`、`src/cli.py`

## 读（先读后写）

1. 复制原工程到新版本；记录输入 hash/工具版本。
2. 先只读查询项目/页面/元件/网络；本仓库解析器可对 `.eprj3` 做只读 Components/Ports/Nets/T接点/标签解析。
3. 保留多子部件同 Designator聚合、同名网络跨页合并、T接与十字不误连；先输出网络表供核对。
4. 不把截图/画布视觉当唯一数据源；读结构化 CLI/工程源回来再对账。

## 写（原生 CLI 优先）

1. 仅通过 EasyEDA Pro 官方 CLI/受支持 API 改工程；不用手写 zip/XML 替换内部对象。
2. 顺序：先布局 → 后接线 → 每组 VCC/GND 就近 → 每区域同网络总线/网络标签；不要先乱画再指望 DRC。
3. 保存后用**新会话/新读取**回读网表；逐引脚比对目标；再导出/查看。
4. 跑 DRC/ERC 并记录；0 DRC 不等于所有功能正确，L3 仍是用户/实际工具验收。
5. 任何导出产物/原始工程分开，别把中间损坏版本命名成最终版。

## 已有实测经验（来自本项目 `docs/10` / `docs/13` / 根 README）

- 六位数字钟：原理图 43 器件、88 网络、DRC 0；PCB 30 器件、324 焊盘、88 网络、697走线、18过孔、1块底层GND覆铜，DRC 0，板框约99.06×99.06mm。
- 多子部件可能报 `INCONPARTATTR`；VCC 标识若落在合并共线段中点可能导致网络孤立；自动布线后 0.01 微短线会产生 No Connection；GND 加粗与 DRC 间距可能冲突。这些是回归用例素材，不要无证据重复踩。
- 自动售卖机原理图：v8 二维紧凑化后 41 个非 sheet 单元、43 个单网导线组、43 个标签、43 网络，bbox 1795×780（v6 2455×1249），总长 42,440，8,488 单位边，249 交叉，152/152 连通、0 入侵；在线单位边/网表/标签与 plan 对齐，DRC 0 error + 3 条原 warning。PCB 仍未按 v8 同步重排。
- Agent 当前边界：CLI 半自动 + 人工验收，非全流程一键自动化；不把它说成“任意工程一键画完”。

## 规则与经验文件

- 原理图 CLI 写回、刷新、标签、引脚障碍与二维紧凑规则：`rules/cli-schematic-writeback-and-refresh.md`
- 自动售卖机原理图写回复盘（v4 引脚障碍 → v5 单网单标签 → v6 列压缩 → v8 二维紧凑）：`experience/vending-machine-schematic-writeback-2026-12-27.md`
- 更早的 PCB/Multisim 辅助复盘：`experience/vending-machine-2026-12-25.md`

## 脚本放哪

EasyEDA 的专用操作脚本/适配器如新增，放在本目录 `scripts/`，并在文件顶部写清命令、输入输出、依赖版本和失败回退。共用脚本放 `../shared/scripts/`，不要复制到本目录。
