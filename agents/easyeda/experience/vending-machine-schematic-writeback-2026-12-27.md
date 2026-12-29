# 自动售卖机嘉立创原理图真实布局布线写回（2026-12-27）

## 做了什么

- 计划脚本 `scripts/plan_schematic.py` 加入真实符号 `bodyBBox`（`audit/symbol_bodies.json`，37 个 part 单元；4 个 netport 仍估算），布线障碍排除引脚自身出线走廊；随后进一步把**所有引脚的完整本体边缘→尖端引脚线**纳入 2.5 半宽障碍，只保留尖端→escape 15 单位走廊。
- 真实外框初版方案：43 网络、152/152 端点、0 失败、0 非法接触、160 严格交叉、总长 66,005、405 合并线段；18 处 intrusion 均来自 S7/S8/S9 自身引脚走廊。
- 引脚障碍 + S7/S8/S9 外框修正后最终方案：65,635 总长、389 合并线段、196 严格交叉、0 `body_intrusions`、0 `pin_intrusions`。
- 通过有头 `lceda-pro` CLI 直接把新布局写入用户当前实验工程：移动 41 个非 sheet 单元；写回先迭代为 175 个带 `net` 导线组，后为解决拖线冒标签问题，把每个网络的多条折线合并为 1 个导线组（`wire.add` 的 `line` 传折线数组），最终 43 个导线组、43 个标签、43 个网络；保存、关闭、重开页面后验证持久化。

## 问题与解决

1. 405 条单段导线只给首段写 `net` → 网表拆成 148 个孤立网络、出现 `$1N` → 改为每个导线组都写 `net`，按引脚端点和度≠2 节点重拆为 174 组。
2. 移动后画布绑定为空、DRC 误报 37 条 `MISSDEVICE` + 37 条 `MISSFOOTPRINT` → 保存并关闭重开图页刷新绑定，DRC 回到原 3 条 warning。
3. canvas 隐藏网络标签不持久 → 改 `sch_SourcePrimitiveAttribute.updateNetLabel` 移动标签；早期为了让每网只显示 1 个标签，保留 175 个标签属性并把同网标签坐标重合到唯一锚点，静态预览正常但用户拖动导线时对应导线组的标签会从叠放锚点分离，出现重复同名标签且标签看似来自别的导线。最终查明 `SCH_SourcePrimitiveWire.add` 的 `line` 支持折线数组：一次传入该网络全部分支折线创建**同一个导线组**，只写 1 个 `net`，于是每网只生成 1 个真实标签；再用 `updateNetLabel` 把唯一标签放到本网线段锚点。重开后 43 个导线组、43 个标签属性（每网恰好 1 个）、43 个不同坐标，拖动不再有重复标签。
4. 用户截图反馈“导线从 U7 引脚中间穿过” → 根因是 `Router._build_geometry` 只阻挡 `bodyBBox` 外扩，未阻挡 body edge→pin tip 的引脚线，只挖了 tip→escape 走廊 → 新增全引脚线障碍与 `pin_intrusions`/`pin_intrusion_pairs` 校验；同时把 S7/S8/S9 body 顶部从 `-40` 改回 `-20`，消除 18 处自身走廊入侵。最终方案 65,635 长、389 合并段、196 交叉、0 body intrusion、0 pin intrusion。合并为 43 个导线组后重开，实时几何与 plan `wire_edges` 逐网络 0 缺失/0 多余；U7 局部放大确认 S0/S1/S2/S3/COUT 引脚端接线正常；43 个标签各自位于本网络导线组上，估算 bbox 0 重叠、最小净空 58.1。
5. 重开页面后最终网表与 `audit/jlc_snapshot.json` 逐网络 0 diff、0 `$1N`；DRC 0 error / 3 条原 warning。

## 产物

- `audit/layout_route_plan.json`（真实外框计划）
- `audit/symbol_bodies.json`
- `audit/apply_payload_v4.json`（175 导线组基线载荷）
- `audit/apply_payload_v5.json`（最终 43 个单网导线组载荷，`line` 为折线数组）
- `audit/net_label_positions.json`（最终 43 个标签位置，每网恰好 1 个）
- `audit/layout_route_preview.png`（最终在线工程渲染）
- `audit/live_netlist_after.txt`
- `docs/布局布线算法研究.md`

## v6 紧凑布局重写（2026-12-28）

- 用户反馈右侧 R9/R1/J1/LED1 与 LOAD_B/DISPENSE/CLK_TRIG 等端子离主体过远、整体太宽。先试整体 scale 1.45/1.35/1.25 与 xscale 0.95/0.9/0.85：轻则改善有限，重则 `stub edge overlap`、GND/COIN/RETURN `no_path` 或 `pin_intrusions=10`，说明均匀缩放/单轴压缩不是正确方向。
- 在 `scripts/plan_schematic.py` 增加通用紧凑化：`unit_footprint`（本体+完整引脚线+15 单位出线走廊）、`compact_columns`（按 footprint x 区间分列，只压缩超过 `--compact-gap` 的列间空白）、`place_netports`（网络端子按所连网络 hots pin 就近吸附并碰撞避让）；新增 `--compact-gap`、`--port-gap`、`--no-compact`、`--xscale`。最终采用 `--scale 1.4 --compact-gap 50 --port-gap 100`。
- v6 plan：bbox 2455×1249（v5 3275×1400，宽 −25.0%），总长 52,600（−19.9%），合并线段 382，严格交叉 185，152/152 连通，0 失败/非法接触，0 body/pin intrusion；旧版备份在 `audit/layout_route_plan_v5_155.json`。
- 写回顺序踩坑：先写新导线刷新页面但未移动器件时，旧器件坐标配新导线导致 DRC 大量 `SHOWFLOATING`/`CHECKFLOATPIN`；补做 41 个器件移动到新坐标并刷新后恢复。规则化为“先移器件→再写导线→最后刷新验收”，不要在中间状态刷新误判。
- 最终在线验收：41 个器件/端子坐标与 plan 一致；43 个单网导线组、175 条多折线、10,520 单位边与 plan `wire_edges` 逐网络完全一致（`getState_Line()` 实为每 4 数字一段的线段列表）；43 个标签由 `scripts/choose_labels.py` 重定位，43 个不同坐标、0 重叠、最小器件净空 26.0；网表 43 网/148 成员 0 diff、0 `$1N`；DRC 0 error + 原 3 条 warning。
- 产物更新：`audit/layout_route_plan.json`、`audit/apply_payload_v6.json`、`audit/net_attrs_v6_raw.json`、`audit/net_label_positions.json`、`audit/layout_route_preview.png`、`audit/u7_pin_check.png`、`audit/live_netlist_after.txt`、`scripts/choose_labels.py`。视觉复核先按已知器件/导线校准 PNG 与 plan 的 Y 反向映射再裁剪。

## v8 二维紧凑算法重排（2026-12-28）

- 用户反馈 v6 仍太空旷，要求改通用算法让器件靠近、禁止按截图或固定坐标硬编码。根因：v6 `compact_columns` 只压缩 x 列距，剩余空白来自仿真坐标的纵向间隔与二维模块空洞；试过逐器件连通吸引/自由移动，结果模块序散乱、孤立电源类器件漂移到远端，不适合作为通用方案。
- 新算法：`scripts/plan_schematic.py` 新增 `compact_2d`。按 `#` 前基名把 `#L/#P` 拆分的符号组成刚性组，组 footprint 为成员 `unit_footprint` 并集；先 `compact_columns` 粗压，再交替做垂直/水平分离约束：同轴按 footprint 中心排序，另一轴投影间距 < gap 的两组加前→后约束 `pos_v >= pos_u + max_u - min_v + gap`，DAG 最长路径求最小坐标；约束连通分量整体平移保持原 footprint 中心均值；每轮两轴后吸附 5 单位网格，取整重叠时 gap+5 重试。新增参数 `--compact-iters`，默认平衡值改为 `--compact-gap 60 --compact-iters 4`。
- 参数扫描（scale 1.4, port 100）：gap40/i8 1240×980、长39,300、交叉283（过密）；gap60/i4 1795×780、长42,440、交叉249（采用）；gap60/i8 1160×880、交叉319；gap80/i2 2375×1029、交叉301（压缩不足）。v8 相比 v6：bbox 2455×1249→1795×780（面积 −53.6%）、总长 52,600→42,440（−19.3%）、合并段 382→431、交叉 185→249、单位边 10,520→8,488，152/152 连通、0 失败/0 非法接触/0 body/0 pin intrusion。
- 写回过程：先写入 gap40/i8 过密版并导出预览，确认视觉过密后，重新抓 live 状态、用 `audit/apply_payload_v7.json` 的 key→id 映射生成 41 个单元移动与 43 个单网导线组（174 条多折线、8,488 单位边）payload 重写为 gap60/i4；`scripts/choose_labels.py` 输入统一为 `audit/net_attrs_raw.json`，43 个标签重定位后 0 重叠、最小器件净空 25.5、异网导线穿越 8 个（v6 为 11）。
- 最终在线验收：41 个单元坐标与 plan 0 差异；`getState_Line()` 按 5 单位展开 8,488 边与 plan `wire_edges` 逐网 missing/extra 0；43 导线组 / 43 标签属性（43 不同坐标）/ 43 网络 / 0 `$1N`；Protel2 网表 43 网 / 148 成员与 v6 基线 0 diff；DRC 0 error，仅保留原 3 条 warning（`$1N1769/$1N1768` 2 条 `SHOWDANDLING` + 1 条 `CHECKFLOATPIN`，涉及引脚与基线一致）。备份 `audit/layout_route_plan_v6.json`、`audit/layout_route_plan_v7_dense.json`、`audit/live_netlist_v6_final.txt`；当前 plan/payload/netlist 为 v8。

## 复现要点

- 只操作有头用户会话，不新建无头会话、不关闭用户会话。
- **一网一个导线组**：`wire.add({line: [polyline1, polyline2, ...], net})`，一个网络仅生成 1 个标签；不要删同网标签（会浮空 `$1N`），不要叠放同网多标签（拖动会冒出重复标签）。`updateNetLabel` 只移动每网唯一的标签。
- 当前 43 个标签全部可见（仅 `LOAD_B`、`DISPENSE` 原有隐藏）；可见性隐藏方案在该版本 CLI 不可持久化。
- 障碍模型必须包括完整引脚线，不能只挡 `bodyBBox`；写回前后都用 `pin_intrusions` 和 live-vs-plan 单位边对账复核。
- PCB 尚未按此版原理图同步与重排。
