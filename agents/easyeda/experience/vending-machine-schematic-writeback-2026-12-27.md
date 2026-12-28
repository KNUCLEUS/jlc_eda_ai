# 自动售卖机嘉立创原理图写回复盘（2026-12-27～2026-12-28）

> 记录对象：从 Multisim 辅助仿真样例解析器件与网络，在嘉立创 EDA 在线工程中用有头 `lceda-pro` CLI 完成原理图批量布局、真实导线写入、网表/DRC 对账，并迭代到 v8 二维紧凑布局。本文只记可回读验证的结果与已定位的失败根因。

## 1. 背景与目标

- 输入：已验证的自动售卖机 Multisim 辅助样例（43 个网络、148 个物理引脚成员、6 个故意 NC 引脚）。
- 交付：嘉立创 EDA 原理图，不是拿仿真文件替代原理图；全程只通过有头 `lceda-pro` CLI 的运行时 API 读写，不新建无头会话、不关闭用户会话、不用桌面 GUI 点击。
- 约束：逻辑门使用带封装的多子部件 `*_GATE`；导线横平竖直、真实 T 接、不搞网络标签桩、不出现 `$1N...` 杂网；每网一个真实标签；默认只做原理图，本轮不进入 PCB 重排。

## 2. 写回与对象语义迭代

1. **单个导线只写首段 `net`**：网表被拆成多个孤立网络并出现 `$1N`。改为每个导线组写 `net` 后，同一网络仍因拆成多个导线组而出现多个同名标签。
2. **删除重复标签**：`removeNetLabel` 会让对应导线组浮空为 `$1N...` 并新增 `SHOWFLOATING`，不可行。
3. **叠放同网多标签**：静态图看似只有一个标签，但拖动导线时各导线组携带的标签分离，视觉上像“冒出同名标签且标签来自别的导线”。
4. **最终方案（v5）**：`SCH_SourcePrimitiveWire.add` 的 `line` 支持嵌套数组，把同一网络的全部分支折线一次写成同一个导线组、只写一次 `net`，于是每网只生成 1 个真实标签；再用 `sch_SourcePrimitiveAttribute.updateNetLabel` 把唯一标签移到本网导线旁。重开后 43 个导线组、43 个标签属性、43 个不同标签坐标、43 个网络、0 个 `$1N`。
5. **页面绑定**：移动器件后画布绑定为空，DRC 曾误报 `MISSDEVICE`/`MISSFOOTPRINT`；保存并关闭重开页面（`save → closeDocument → openDocument → waitForDocumentReady`）后绑定恢复、DRC 回到原 warning。

## 3. 障碍模型与引脚穿越修正

- 初版只按 `bodyBBox` 外扩并把 `tip → escape` 走廊挖空；用户截图指出导线从 U7 引脚线中间穿过。
- 根因：未阻挡 `body edge → pin tip` 的完整引脚线。修复：对所有引脚（含 NC）把整条引脚线按半宽 2.5 加入 blocked，只保留 `tip → escape` 15 单位走廊；修正 S7/S8/S9 开关外框到 `-20` 后消除自身走廊入侵。
- v4 结果：65,635 总长、389 合并段、196 严格交叉、152/152 连通、0 失败、0 非法接触、`body_intrusions=0`、`pin_intrusions=0`；U7 的 S0/S1/S2/S3/COUT 局部放大确认导线只接引脚尖端。

## 4. v6 列压缩与端口就近吸附

- 反馈：右侧 R9/R1/J1/LED1 与 LOAD_B/DISPENSE/CLK_TRIG 等端口离主体过远，整体太宽。
- 先试 `--scale 1.45/1.35/1.25` 与 `--xscale 0.95/0.9/0.85`：轻则改善有限，重则 `stub edge overlap`、GND/COIN/RETURN `no_path` 或 `pin_intrusions`，说明均匀缩放/单轴硬压不是方向。
- 新增通用 `unit_footprint`（符号本体 + 完整引脚线 + 15 单位 escape 走廊）、`compact_columns`（按 footprint x 区间分列，压缩超 `--compact-gap` 的列间空白）、`place_netports`（端口按所连网络 hots pin 就近吸附并避让），新增 `--compact-gap`、`--port-gap`、`--no-compact`、`--xscale`。
- v6 参数：`scale=1.4, compact_gap=50, port_gap=100`；bbox 2455×1249（v5 3275×1400，宽 −25.0%）、总长 52,600（−19.9%）、382 合并段、185 交叉、10,520 单位边、152/152 连通、0 入侵。
- 写回顺序踩坑：先写新导线并刷新、尚未移动器件时，旧器件坐标配新导线导致 DRC 大量 `SHOWFLOATING`/`CHECKFLOATPIN`；补做 41 个器件移动并重开页面后恢复。通用规则：先全部移动器件 → 删旧导线/写新导线 → 保存重开 → 重定位标签；不在中间状态刷新验收。
- v6 在线验收：41 个非 sheet 单元坐标 0 差异；43 个单网导线组、43 个标签（0 重叠、最小器件净空 26.0）；10,520 单位边与 plan `wire_edges` 逐网 0 diff；Protel2 网表 43 网 / 148 成员与基线 0 diff；DRC 0 error + 3 条原 warning。
- 导出图方向：CLI 导出 PNG 与 plan 的 Y 方向相反；先用已知器件/导线拟合 `x_px=a*x+b`、`y_px=c-d*y` 再裁剪放大，避免误判位置。

## 5. v8 二维紧凑算法（2026-12-28）

- 反馈：v6 仍太空旷，要求改通用算法让器件相互靠近，不能依据截图或固定坐标硬编码。
- 根因：v6 只压 x 列距，剩余空白来自仿真坐标的纵向间隔与二维模块空洞；逐器件自由力导向吸引会把模块顺序打散、孤立器件漂移；无锚全局压缩会把无约束器件吸到原点。
- 算法（`scripts/plan_schematic.py` 的 `compact_2d`）：
  - 同物理器件拆分的 `#L/#P` 等单元按 `#` 前基名组成刚性组，组 footprint 为成员 `unit_footprint` 并集；
  - 先 `compact_columns` 粗压；再交替做垂直/水平分离约束：目标轴按 footprint 中心排序，凡两组在另一轴投影间距小于 `gap` 的，加前→后单向约束 `pos_v >= pos_u + max_u - min_v + gap`，DAG 最长路径求最小可行坐标；
  - 每个约束连通分量整体平移，保持压缩前 footprint 中心均值；每轮两轴后吸附 5 单位网格；取整重叠则 `gap+5` 重试；
  - 再执行 `place_netports` 与居中。默认平衡参数：`--compact-gap 60 --compact-iters 4`。
- 参数取舍（scale 1.4, port 100）：gap40/iters8 → bbox 1240×980、交叉 283（过密）；gap60/iters4 → 1795×780、交叉 249（采用）；gap60/iters8 → 1160×880、交叉 319；gap80/iters2 → 2375×1029、交叉 301（压缩不足）。
- 中间试写：先写回 gap40/iters8 过密版并导出预览，确认标签/导线拥挤后放弃；重新抓 live 状态，用稳定 key→id 映射生成 41 个单元移动 + 43 个单网导线组载荷（174 条多折线、8,488 单位边），重写为 gap60/iters4 平衡版。
- 标签脚本 `scripts/choose_labels.py` 输入统一为 `audit/net_attrs_raw.json`；43 个标签 0 重叠、最小器件净空 25.5、异网导线穿越 8 个（v6 为 11）。
- 最终在线验收：41 个单元坐标与 plan 0 差异；`getState_Line()` 按 5 单位展开 8,488 边与 plan `wire_edges` 逐网 missing/extra 0；43 导线组 / 43 标签属性（43 不同坐标）/ 43 网络 / 0 `$1N`；Protel2 网表 43 网 / 148 成员与基线 0 diff；DRC 0 error，仅保留 3 条 warning（2 条 `SHOWDANDLING` 对应 `CLK_A/CLK_TRIG` 自动导线组、1 条 `CHECKFLOATPIN` 涉及 U1/U17 的 NC 引脚和 U8-7；warning 的 primitive 名随重写变化，类型与受影响引脚与基线一致）。

### v6 → v8 对照

| 指标 | v6 | v8 |
|---|---:|---:|
| 内容 bbox（body_rects ∪ wire_edges） | 2455×1249 | 1795×780 |
| 总长 | 52,600 | 42,440 |
| 合并段数 | 382 | 431 |
| 单位边 | 10,520 | 8,488 |
| 严格交叉 | 185 | 249 |
| 连通端点 | 152/152 | 152/152 |
| 失败 / 非法接触 | 0 / 0 | 0 / 0 |
| body / pin intrusion | 0 / 0 | 0 / 0 |

## 6. 产物

- `scripts/plan_schematic.py`：布局+布线计划；支持 `--scale`、`--compact-gap`、`--compact-iters`、`--port-gap`、`--no-compact`、`--xscale`、`--mode`。
- `scripts/choose_labels.py`：每网唯一标签重定位，读 `audit/net_attrs_raw.json`，输出 `audit/net_label_positions.json` 与 `audit/apply_labels.js`。
- `audit/layout_route_plan.json`：当前 v8 计划；备份 `audit/layout_route_plan_v6.json`、`audit/layout_route_plan_v7_dense.json`、`audit/layout_route_plan_v8.json`。
- `audit/apply_payload_v8.json`：v8 的 41 个单元移动与 43 个单网导线组载荷；历史 `audit/apply_payload_v6.json`、`audit/apply_payload_v7.json`（含稳定 key→id 映射）。
- `audit/layout_route_preview.png`：当前在线工程渲染预览（3000px 整页导出后按校准映射裁剪）。
- `audit/live_netlist_v8.txt`、`audit/live_netlist_after.txt`：当前网表；基线 `audit/live_netlist_v6_final.txt`。

## 7. 复现要点

- 只操作有头用户会话，不新建无头会话、不关闭用户会话。
- 一网一个导线组：`wire.add({line: [polyline1, polyline2, ...], net})`；不删同网标签、不叠标签、不用短标签桩。
- 障碍模型必须包含完整引脚线（`body edge → pin tip`，半宽 2.5），只留 `tip → escape` 15 单位走廊；写回前后都用 `pin_intrusions`、`body_intrusions` 和 live-vs-plan 单位边对账。
- 写回顺序：先移动全部器件 → 删旧导线并写新导线 → 保存关闭重开页面 → 重定位标签；不在中间态刷新验收。
- 布局算法只依赖 footprint、刚性组与分离约束，不读取截图硬编码；参数选择兼顾紧凑度、交叉数与可读性。
- **PCB 尚未按 v8 原理图重新同步与重排；本复盘只代表原理图阶段的证据，不代表 PCB 或实物完成。**