# Agent 知识库变更记录

## 1.3.5 — 2026-12-28

- 嘉立创原理图规则新增“二维紧凑化（列压缩后仍空旷的通用处理）”：按 `#` 基名把 `#L/#P` 拆分的符号做刚性组，footprint 取成员并集；`compact_columns` 粗压后由 `compact_2d` 交替做垂直/水平分离约束（DAG 最长路、约束连通分量保中心均值平移、5 单位网格吸附、取整重叠 gap+5 重试）；默认平衡参数 `compact-gap=60, compact-iters=4`。
- 自动售卖机 v8 最终写回：41 个非 sheet 单元 / 43 个单网导线组 / 43 个标签 / 43 网络，bbox 1795×780（v6 2455×1249，面积 −53.6%），总长 42,440，431 段，8,488 单位边，249 交叉，152/152 连通、0 失败/0 非法接触/0 body/0 pin intrusion；在线单位边 8,488 与 plan 逐网 0 diff，43 个标签 0 重叠、最小器件净空 25.5、异网导线穿越 8，Protel2 网表 43 网/148 成员 0 diff、0 `$1N`，DRC 0 error + 保持原类型与原受影响引脚的 3 条 warning。
- 更新 `docs/布局布线算法研究.md`（v8 算法/参数扫描/指标/复现）、`AGENTS.md`、项目经验总结、写回规则与经验，`choose_labels.py` 输入统一为 `audit/net_attrs_raw.json`；记录 `layout_route_plan_v6.json` / `v7_dense.json` / `v8.json` 与 `apply_payload_v8.json` 备份。

## 1.3.4 — 2026-12-28

- 嘉立创原理图规则补充“紧凑化布局与端口就近吸附”：用完整 footprint 分列压缩列间空白（`--compact-gap`），网络端子按 hots pin 就近吸附（`--port-gap`），不靠缩小 scale/xscale；记录先移器件→再写导线→最后刷新验收的顺序约束、`getState_Line()` 返回 4 数字线段列表的在线单位边对账法、PNG 导出与 plan 的 Y 反向映射校准。
- 自动售卖机 v6 最终写回：scale 1.4 + compact-gap 50 + port-gap 100，bbox 2455×1249（v5 3275×1400，宽 −25.0%），总长 52,600，382 段，185 交叉，0 body/pin intrusion；43 个单网导线组 / 43 个标签 / 43 网，在线 10,520 单位边与 plan 逐网一致，网表 148 成员 0 diff、0 `$1N`，DRC 0 error + 3 条原 warning。

## 1.3.3 — 2026-12-28

- 修正嘉立创原理图网络标签规则：`SCH_SourcePrimitiveWire.add` 的 `line` 支持折线数组，把同一网络的全部分支写入同一个导线组、只写一次 `net`，使每网只生成 1 个真实标签；不再用删除重复标签或把多个标签叠到同一锚点的做法，解决拖动导线时冒出同名标签、标签看似来自别根导线的问题。
- 更新自动售卖机最终写回记录：在线工程从 175 个导线组改为 43 个单网导线组（每网 1 个导线组、1 个标签、1 个锚点），几何 389 合并段/65,635 长不变，网表 0 diff、0 `$1N`、DRC 0 error + 3 原 warning；同步写回规则、复盘与预览。

## 1.3.2 — 2026-12-27

- 嘉立创原理图布线障碍规则补充：所有引脚的 body edge→pin tip 完整引脚线必须加入 blocked（仅保留 tip→escape 15 单位走廊），并输出 `pin_intrusions`/`pin_intrusion_pairs` 校验；修正 S7/S8/S9 开关外框后完成 v4 写回（175 导线组、43 网、389 合并段、0 body/pin intrusion、网表 0 diff、DRC 0 error + 3 原 warning）。

## 1.3.1 — 2026-12-27

- 补充嘉立创原理图网络标签减量规则：`removeNetLabel` 删除同网重复标签会导致导线组浮空 `$1N` 并新增 `SHOWFLOATING`；保留全部标签属性、把同网标签重合到唯一锚点可将每条网络收为 1 个可见标签且不影响网表/DRC。

## 1.3.0 — 2026-12-27

- 新增 `easyeda/rules/cli-schematic-writeback-and-refresh.md`：嘉立创 CLI 导线组逐组写 `net`、Source 写入后保存重开刷新画布绑定、网络标签用 `updateNetLabel` 重排。
- 新增 `easyeda/experience/vending-machine-schematic-writeback-2026-12-27.md`：自动售卖机真实外框方案写回与标签重排复盘。

## 1.2.0 — 2026-12-26

- 将原仅存于压缩包的 `agents/` 正式落盘；根 `AGENTS.md` 收敛为导航与硬约束，旧长篇规则归档到 `_archive/`。
- 新增自动售卖机 2026-12-25 经验复盘：真实导线批量生成与逐引脚对账、38/37/32 逻辑单元与封装口径、板框坐标实测、J1 孤件重排、自动布线 `partial` 陷阱、双面 GND 实心铺铜和填充回读、0.01 微短线修复。
- 主线补充：PCB 默认 ≤100×100mm；正反面 GND 铜区直接与板框同界；不得把未填充 Pour 边框或 `completed` 状态当最终完成。
- 修正未入仓的 `sim_backend/multisimforge/msedit.py` 导入路径为模块相对路径，随本次仓库更新收录。
- 新增项目级经验总览 `docs/14-项目经验总结.md`，同时保留原 1.1.0 的 Multisim 成功样例不变。

## 1.1.0 — 2026-12-25

- **纠正优先级：`jlccli` / 嘉立创 EDA 原理图与 PCB 是项目主线交付；CircuitJS、Multisim、Proteus 全部只是辅助仿真验证。**
- 根 `AGENTS.md`、`agents/README.md`、根 README、`easyeda/AGENT.md` 与 `multisim/AGENT.md` 同步声明主线优先；Multisim 的详细复盘不等于主线。
- 新增 `agents/easyeda/AGENT.md`：主线的读取、jlccli 原生写入、回读网表/DRC、仿真如何只作约束与证据。
- 这是定位/路由的文档变更，不改变已验证 `.ms14` 黄金样例的字节或它的 L3 结论；辅助脚本仍可独立使用。

## 1.0.0 — 2026-12-25

首个可复用版本，来自自动售卖机 Multisim `.ms14` 的完整重建复盘。

- 按软件建立 `multisim` / `easyeda` / `proteus` / `circuitjs` 目录；跨软件规则移到 `shared`。
- 固化读前写后、证据分级 L0–L3、原件不可变、失败入历史、学习闭环。
- 公开成功路径：`MultisimForge builder.wire_all + router.route_all(CROSS_COST=600)`，而不是裸 `msedit.add_wire`。
- 记录对象关系不变量：引脚锚点、网络节点、连接件、T 接点 owner/member、每网一个网络文字对象、导线 GUID/NetModifier。
- 收入可运行脚本：整板关系重建、关系审计、结构检查、仿真时间设置、交付 manifest。
- 收入回归样例：`重建_07_层关系重建.ms14`（161 线 / 58 T / 181 交叉，`problems=0, nets=43`，用户原生验收通过）。
