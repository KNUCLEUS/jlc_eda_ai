# Multisim 专用读写契约

规则前缀 `MS-RW`。适用于 `.ms14` 的“从零整板重建”；小修仍必须满足同一对象不变量。

## 一、读（Read）

| ID | 规则 |
|---|---|
| MS-RW-R01 | 读取用户原始/基线文件，记录 SHA-256；不在其上直接执行布局移动后保存回同名。 |
| MS-RW-R02 | 将 `layout`（器件位置/bbox/引脚几何）与 `target netlist`（引脚—网络分组）分开。旧候选的走线几何一律不读进新方案。 |
| MS-RW-R03 | 引脚键用 `(CiID, pin_name)`；标签重名（VCC/GND 电源符号）用 `wire:<CiID>`；不把 `comp_label` 当唯一键。 |
| MS-RW-R04 | Pins 表只收可见接线脚；NC 单列并在写时清空；隐藏 VCC/GND 脚不参与路由但保留旧同名节点。 |
| MS-RW-R05 | 改完落盘后，必须用新的 `xmlio.load` 重新解码；L1/L2 用重读对象计算。 |

本案例的输入前提（可当尺，不要硬编码到别的图）：
- 干净布局 `重建_01_布局.ms14`：45 个 `CiComponent`（31 真器件 +6 VCC +8 GND），`problems=0`、0 导线。
- 可见引脚 152 = 接线146 + NC6；43 个有线的网络（含 VCC、GND）。
- `重建_02` 的“第一根线已测可拖可撤销”**不代表整图安全**；它是简化写法的局部样本。该样本 LED_A 的 x=1971 竖段还穿过 J1.P1/P2 引脚尖端，最终改成绕行（见经验）。

## 二、写（Write）——整板路线

| ID | 规则 | 原因/检查 |
|---|---|---|
| MS-RW-W01 | 输出新版本文件名，不覆盖 01/02/06/最佳已验收文件 | `hash(source before)==hash(source after)`；失败候选进历史，不占最终名 |
| MS-RW-W02 | 使用 `builder.Builder.wire_all(colors={}, net_names=True, wire_width=1, allow_fallback=False)` 生成导线网络；其内部用 `router.route_all` | 不要自己手拼锚点/T接点/文字；用成功实物同款实现 |
| MS-RW-W03 | 在 `wire_all` 前：对 146 个接线可见引脚，清空旧 `CiPort.Nodes`、从旧 `CiNode.Ports` 去除该端口，再将其 `Nodes` 指向新 `CiNode`；新节点 `Ports` 加回 | 06/07 的 old nodes 仍剩 16 个隐藏电源脚；新节点 ports合计146；NC6为空 |
| MS-RW-W04 | 必须从 `node_named.xml` 新造节点，不创建 `net=0` 专用地节点；`LocalName=xmlio.asc(lowercase_net)`；节点加入 `Elements`（在 CiCircuit 标记前）和 `CiCircuit/Nodes` | 本样例43新节点；不对旧同名节点“回收利用”到可见接线 |
| MS-RW-W05 | 引脚锚点只由 `wire_all` 创建；每个 anchor `ConnectList→connector` 与 connector `ConnectList→anchor` 必须一一对应 | 自造 `Doc.add_extpin` 只做了一半关系，见05反例 |
| MS-RW-W06 | 多引脚网络必须通过 `route_all` 的树（或等价算法）生成 junctions；不能以“每脚连根线到另一脚”冒充树 | 本样例161线/58 owners/176 members；每个 branch 一个 member |
| MS-RW-W07 | 导线属性由 wire_all 全填：`Connect1/2` 唯一资源、`Node` 正确、`NodeText` 指向网络文字、`NetModifier=NAMED` + `Value=&ASCnet` + 唯一 GUID、`Pen-Width` | `audit_multisim.py` 检查所有；05是 `plain=True` 的 `<ModifierInfo><Element/></…>`，不能算等价 |
| MS-RW-W08 | 每网络恰好一个 `CODNodeTextComp`（43），`Links` 列该网全部导线；每线 `NodeText` 回指；不要每线复制文字 | 成功样例 links总数=导线总数；用文本对象链接而非显示名猜测 |
| MS-RW-W09 | 新对象同时登记：owner在Objects；锚点/member/text在refs（text另有object wrapper）；wire两处都登记；node在Elements与CiCircuit/Nodes | 对象存在但没引用=孤儿；撤销堆会受伤 |
| MS-RW-W10 | 路由/写入失败则停止，不保存“差不多版”；不得 fallback 到直线或旧候选的走线 | `wire_all(...allow_fallback=False)` 默认就会抛；记录 failures |
| MS-RW-W11 | 最后设置图纸能容纳全部对象，再改仿真时间到新输出文件 | 旧 route4 的超框 warnings 来源；07用50×40英寸后只余交叉 warning |
| MS-RW-W12 | L1 problems=0 后仍审计关系；L2 后请用户做L3；未做不说通过 | 05 `problems=0` 仍被用户退回 |

## 三、为什么不直接用 msedit 写（最重要的教训）

`msedit.Doc` 的便捷方法 `attach_port/add_extpin/attach_pin/add_wire` 对“验证一个新脚一条线”的最小实验有效。成功 `重建_02` 就是这样生成的。但在批量整板时：

- `Doc.add_wire(..., plain=True)` 交付的是裸 `CIITLinkComp`；05 的 `ElectricalObject/ModifierInfo` 是空 Element，没有网络名/GUID；
- 05的 `objects` 只有 `CIITLinkComp`，没有 `CODPinComp` junction owner，没有 `CODNodeTextComp`；refs只有146锚点+103links；
- 它的103条“线”没有真正的 T 接点 owner/member；多脚网络把同 pin 锚点/line直接拼在一起，看起来像连通但不是原生树对象；
- 因此虽然 `problems=0`，用户实测仍是“不行”。

结论：**05的失败不是 A* 和 Dijkstra 谁更好的问题，而是写入层缺了四层关系。** 任何“新算法”若还走同样的简化 writer，仍不算修复。

## 四、GUID、命名与序列化细节

- wire 用 `lib.struct("wire_named.xml")`，`xmlio.remap([wire_item], ids)` 会生成新的实例标识/模板里的 GUID；完成后审计 GUID 唯一、NetModifier 为 NAMED、Value 经 `xmlio.unasc` 等于 net 小写名。
- 名称`&ASCNI_EWB_NET_NAME`；`allow_fallback=False`；`net_names=True`；`colors={}`。
- `a["extpin"]` 由 `wire_all` 在回调时填到每个 pin dict；不要把连接件 ID 当 extpin，也不要重复跑 `wire_all`（会重复加锚点）。
- `xmlio.remap` 后节点的 `CiID` 必须设置且唯一；`CiCircuit.Nodes`引用 `CiNode.CiID`，`CiNode.Circuit`引用 `CiCircuit item.CiID`。
- 旧 node 中隐藏脚的 Ports 和 CiPort.Nodes 不动；NC的旧链接清掉。复刻时以06/07审计计数为门，不靠猜。
