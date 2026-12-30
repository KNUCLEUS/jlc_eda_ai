# Agent 知识库变更记录

## 1.3.14 — 2026-12-30

- 修正并泛化嘉立创 PCB 自研布线规则 `easyeda/rules/pcb-self-layout-routing.md`：OVAL 焊盘必须按真实跑道形（stadium）距离建模，不能按外接矩形 OBB；A* 多格焊盘的候选接入点也必须经过异网 `cell_free` 过滤；同排/同侧多引脚总线按几何逃逸出口顺序调度；对外电源接口放板边、朝外且前端面与板框平行。
- 新增交通灯录屏重建复盘 `easyeda/experience/traffic-light-rebuild-2026-12-30.md`：记录原理图画布同网仅首条折线传 `net`、T 点自动合并；PCB 同步 `importChanges(force=true)`；3900×3800mil 板框与同范围双面 GND 铺铜；OVAL/源格/SEG6→SEG0 三项布线器修正；最终 270 实际走线、20 过孔、双面铺铜 60/62 填充区、铺铜后 DRC 0。
- 同步更新项目经验总结、工作日志、README 与 AGENTS 当前状态，并说明录屏重建板 J1 仍为默认朝向、尚未界面人工验收；`shared/scripts/artifact_manifest.py` 兼容 Python 3.8，替换 `Path.is_relative_to`。

## 1.3.13 — 2026-12-30

- 新增 Proteus 图面与跨阶段规则 `proteus/rules/layout-and-cross-stage-handoff.md`：按原生 PDS 图框中心换算页面坐标；位号/参数/属性与网络标签纳入布局包围盒；长标签沿引脚方向随长度外移，密引脚采用单调阶梯扇出，旋转器件用显式 `label_offsets` 外移文字；只改图面不改拓扑；仅仿真器件在进入主线前删除；与嘉立创原理图/PCB/实物保持同分区、同名网络与端口交接；调试图归档到工程子目录。
- 共用原则 `shared/rules/general-engineering-principles.md` 补充“自动生成结果只是初稿”，把图面可读性和跨阶段一致性纳入交付验收；`easyeda/rules/pcb-self-layout-routing.md` 新增第 9 条“自动布局和仿真阶段都要为跨阶段交付负责”。
- `proteus/README.md`、`agents/README.md`、`docs/12` 第 7/9/10 节、`docs/13`、`docs/14`、README、AGENTS 同步更新：交通灯 Proteus 工程已按 A3 居中重排，真实 PDS 运行并重采 32 帧覆盖 30 秒四相位；调试图在 `_dbg/debug_images`，工程根目录无散落截图；交通灯控制板max 仍为唯一实物上电案例。

## 1.3.12 — 2026-12-29

- 新增 Proteus 规则 `proteus/rules/at89c51-traffic-sim.md`：AT89C51 隐藏电源原语与外部 VCC/GND/EA 冲突导致 SPICE singular matrix；RESPACK-8 默认 DIGITAL 不提供模拟上拉，需 `MODTYPE=ANALOG`；7SEG-MPX2-CA 位选关断需 10K 下拉且标注仅仿真不参与 PCB；PDS 加载完成后再运行，以状态栏 `ANIMATING` 和按秒整周期抓帧验收。
- `proteus/README.md` 增加最小验证流程；`sim_backend/proteus/vendor/component_codec.py` 的 `configure_power` 写入 `SCRIPTS/PWRRAILS.DAT` 时同步把文件名登记进 `PROJECT.XML` 的 `SCRIPTS` 列表。
- 交通灯控制板 Proteus 仿真实测：40 器件（AT89C51、两片两位共阳数码管、6 路 LED、4 键），30 秒四相位循环逐秒抓帧通过，倒计时两位与 LED 相位正确。

## 1.3.11 — 2026-12-29

- 新增共用规则 `shared/rules/general-engineering-principles.md`：把自研布局/布线/后处理的经验收敛为通用原则——布局与真实对象建模决定上限；硬约束与软目标分开；顺序调度是算法一部分；后处理保持几何/拓扑不变量；原生 DRC/ERC 是最终裁判；回读量化验收；规则写机制、具体数据放经验。
- `shared/AGENT.md`、`AGENTS.md`、`easyeda/AGENT.md`、`项目经验总结.md` 接入该通用原则；`easyeda/rules/pcb-self-layout-routing.md` 去掉通用条款中的项目参数与坐标，把具体数字统一保留在文末实测；同步自动售卖机 PCB 当前状态与经验证据。
## 1.3.10 — 2026-12-29

- 嘉立创 PCB 规则新增“走线要直，不能阶梯式碎折线”与“自动泪滴与过孔间距”：八方向 A* 加入 `TURN_PENALTY=90`，用 `short VCC,RETURN,SEL2 ANY_SEL` 优先直线网络；SMD 焊盘内过孔改吸附真实中心，重接走线时禁止留下 2–3mil 微段造成 90°；粗电源线避免在过孔旁做 T 型汇合产生自动泪滴。
- 自动售卖机 PCB 重布后：270 计划轨变 273 线（顶层140/底层133；10mil 227/20mil 46）、35 过孔（8 个 SMD 焊盘内过孔中心偏差0）、双面 GND 填充108/95，DRC total 0；非45°线段0、2度转弯>45°0（最大45°）、三岔分支<45°0。

## 1.3.9 — 2026-12-29

- 嘉立创 PCB 规则新增“SMD 焊盘内换层过孔回到焊盘中心”：`snap_pad_vias.py` 吸附最近 10mil 网格点并用 45°/正交段接回原走线；记录吸附后间距冲突通过平移邻近异网平行段解决。
- 自动售卖机 PCB 重铺后：580 线（顶层317/底层263；10mil 474/20mil 106）、45 过孔（7 个焊盘内过孔中心偏差≤0.3mil）、双面 GND 填充105/95、DRC total 0、45°及分支夹角校验通过。

## 1.3.8 — 2026-12-29

- 嘉立创 PCB 规则新增“阻容行列对齐并给铺铜回流留通道”：按封装 bbox + ≥1.6mm 净空取行列间距（不只看焊盘中心距），后处理统一方向、删旧线/铺铜再重跑 45° 八方向 A*；记录默认布线顺序失败时将 `VCC,RETURN` 提前。
- 自动售卖机 PCB 重排后：575 线（顶层317/底层258；10mil 469/20mil 106）、45 过孔、双面同板框 GND 铺铜（顶层105/底层95 填充区），在线 DRC total 0，线段 0/45°、2 度转弯≤45°、三岔分支无<45°夹角。

## 1.3.7 — 2026-12-29

- 嘉立创 PCB 规则新增“禁止直角走线”：自研 A* 改为带来向状态的八方向扩展（只允许直行或±45°转向），对斜向步骤的两个侧邻格使用按 G/√2 加严的障碍表；失败网络按优先顺序重跑。
- 自动售卖机 PCB 在线重布后 485 线（顶层302/底层183；10mil372/20mil113）、27 过孔、双面同板框 GND 铺铜（顶层105/底层99 填充区），在线 DRC total 0；回读线段方向均 0/45°倍数、2 度连接点无 >45° 转弯。
# Agent 知识库变更记录

## 1.3.6 — 2026-12-29

- 新增嘉立创 PCB 自研布局布线规则 `easyeda/rules/pcb-self-layout-routing.md`：真实焊盘几何建模（含无网络焊盘障碍）、线宽/过孔感知的 10mil 网格双层 A*、双面同板框 GND 铺铜与孤岛 GND 过孔补强；记录 autoRoute JSON path 非真实铜皮等根因。
- 自动售卖机 PCB 在线自研布局布线首次达到 DRC total 0：88.90×77.47mm、32 封装、529 线（10mil 403/20mil 126）、31 过孔、2 个 GND Pour 源、顶层104/底层92 填充区；尚待用户界面人工验收。
# Agent 知识库变更记录

## 1.3.5 — 2026-12-28

- 嘉立创原理图规则新增“二维紧凑化（列压缩后仍空旷的通用处理）”：按 `#` 基名把 `#L/#P` 拆分的符号做刚性组，footprint 取成员并集；`compact_columns` 粗压后由 `compact_2d` 交替做垂直/水平分离约束（DAG 最长路、约束连通分量保中心均值平移、5 单位网格吸附、取整重叠 gap+5 重试）；默认平衡参数 `compact-gap=60, compact-iters=4`。
- 自动售卖机 v8 最终写回：41 个非 sheet 单元 / 43 个单网导线组 / 43 个标签 / 43 网络，bbox 1795×780（v6 2455×1249，面积 −53.6%），总长 42,440，431 段，8,488 单位边，249 交叉，152/152 连通、0 失败/0 非法接触/0 body/0 pin intrusion；在线单位边 8,488 与 plan 逐网 0 diff，43 个标签 0 重叠、最小器件净空 25.5、异网导线穿越 8，Protel2 网表 43 网/148 成员 0 diff、0 `$1N`，DRC 0 error + 保持原类型与原受影响引脚的 3 条 warning。
- 更新 `docs/布局布线算法研究.md`（v8 算法/参数扫描/指标/复现）、`AGENTS.md`、`项目经验总结.md`、写回规则与经验、`choose_labels.py` 输入统一为 `audit/net_attrs_raw.json`；记录 `layout_route_plan_v6.json` / `v7_dense.json` / `v8.json` 与 `apply_payload_v8.json` 备份。

## 1.3.4 — 2026-12-28

- 嘉立创原理图规则新增“紧凑化布局与端口就近吸附”：用完整 footprint 分列压缩列间空白（`--compact-gap`），网络端子按 hots pin 就近吸附（`--port-gap`），不再靠缩小 scale / xscale；记录先移器件→再写导线→最后刷新验收的顺序约束、`getState_Line()` 返回 4 数字线段列表的在线单位边对账法、PNG 导出与 plan 的 Y 反向映射校准。
- 自动售卖机 v6 最终写回：scale 1.4 + compact-gap 50 + port-gap 100，bbox 2455×1249（v5 3275×1400，宽 −25.0%），总长 52,600，382 段，185 交叉，0 body/pin intrusion；43 个单网导线组 / 43 个标签 / 43 网，在线 10,520 单位边与 plan 逐网一致，网表 148 成员 0 diff、0 `$1N`，DRC 0 error + 3 条原 warning。
- 新增 `jlc_模数电/projects/vending-machine/scripts/choose_labels.py`（标签重定位），同步 `docs/布局布线算法研究.md`、写回规则/经验、`AGENTS.md` 与 `项目经验总结.md`，预览和网表快照更新到 v6。

## 1.3.3 — 2026-12-28

- 修正嘉立创原理图网络标签规则：`SCH_SourcePrimitiveWire.add` 的 `line` 支持折线数组，把同一网络的全部分支写入同一个导线组、只写一次 `net`，使每网只生成 1 个真实标签；不再用删除重复标签或把多个标签叠到同一锚点的做法，解决拖动导线时冒出同名标签、标签看似来自别根导线的问题。
- 更新自动售卖机最终写回记录：在线工程从 175 个导线组改为 43 个单网导线组（每网 1 个导线组、1 个标签、1 个锚点），几何 389 合并段/65,635 长不变，网表 0 diff、0 `$1N`、DRC 0 error + 3 原 warning；同步 `docs/布局布线算法研究.md`、`audit/apply_payload_v5.json` 和预览。

## 1.3.2 — 2026-12-27

- 嘉立创原理图布线障碍规则补充：所有引脚的 body edge→pin tip 完整引脚线必须加入 blocked（仅保留 tip→escape 15 单位走廊），并输出 `pin_intrusions`/`pin_intrusion_pairs` 校验；修正 S7/S8/S9 开关外框后完成 v4 写回（175 导线组、43 网、389 合并段、0 body/pin intrusion、网表 0 diff、DRC 0 error + 3 原 warning）。
- 同步更新自动售卖机写回复盘与 `docs/布局布线算法研究.md` 的最终指标、预览和标签锚点记录。

## 1.3.1 — 2026-12-27

- 补充嘉立创原理图网络标签减量规则：`removeNetLabel` 删除同网重复标签会导致导线组浮空 `$1N` 并新增 `SHOWFLOATING`；保留全部标签属性、把同网标签重合到唯一锚点可将每条网络收为 1 个可见标签且不影响网表/DRC。

## 1.3.0 — 2026-12-27

- 新增 `easyeda/rules/cli-schematic-writeback-and-refresh.md`：嘉立创 CLI 导线组逐组写 `net`、Source 写入后保存重开刷新画布绑定、网络标签用 `updateNetLabel` 重排并允许同网标签跨同网导线段布置。
- 新增 `easyeda/experience/vending-machine-schematic-writeback-2026-12-27.md`：自动售卖机真实外框方案写回、174 个导线组、网表 0 diff / DRC 0 error 与标签重排复盘。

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


