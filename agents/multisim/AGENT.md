# NI Multisim 14 / `.ms14` 重建 Agent

> 先读 `../shared/AGENT.md` 与证据规则。本文件只讲 Multisim 专用的对象模型、写入路线和验收。
>
> **定位：辅助仿真验证，不是项目主线。** 本仓库的主线交付物是 [`../easyeda/AGENT.md`](../easyeda/AGENT.md) 的 `jlccli` 原理图/PCB。只有任务明确落到 `.ms14` 辅助仿真、其文件修复或逻辑/时序旁证时才使用本目录；本目录文档详尽不代表优先级高于主线，也不能用 `.ms14` 交付冒充原理图/PCB。

## 1. 适用任务

- 已有原理图布局，但导线/引脚绑定损坏、无法可靠拖动或撤销；
- 要在保留器件位置/型号/参数的前提下，按目标网络重新建立全部连线；
- 要判断一个 `.ms14` 是“形状上有线”还是对象关系完整；
- 要调整交互仿真时间（TMAX/TSTOP），或做静态结构检查与关系审计。

当前有真实正反例的任务：**自动售卖机 vending machine**。样例与复盘在 `examples/vending-machine/`、`experience/`。

## 2. 文件是什么

`.ms14` 是带压缩的 Multisim 工作簿 XML。用 `multisimforge.xmlio.load/save` 读取。有效主图 `CIITDiagram` 下：

| 区域 | 关键元素 | 作用 |
|---|---|---|
| `Components/CODComposite/Objects` | `CIITSymbolComp` 等 | 符号（视觉器件本体） |
| `Components/CODComposite/ReferencedComponents` | `CODPinComp` 等 | 可被引用的对象/实例引用 |
| `Elements/CiNode` | `LocalName`, `Ports` | 电气网络节点、成员端口反向表 |
| `Elements/CiPort` | `Nodes` | 引脚所属端口，正向指向网络节点 |
| `Elements/CiComponent/CiModel/CiCircuit` | — | 器件/模型/回路容器 |
| `CIITLinkComp` | `Connect1/2`, `Node`, `NodeText`, `Points` | 一根真正的“导线”及其两端对象、网络、名字链接 |

**重要：`Objects` 里有一个 `CIITLinkComp` 并不等于它已经正确接上。** 需要整个对象图完整。

## 3. 读规则（Multisim 专用）

1. 读引脚坐标：优先 `pin_info(sym)` + 符号 `Transformer-M20/M21`；动画符号从嵌套 `CIITPinSymbolComp` 与 `CIITPinConnectorComp.ptCenterX/Y` 求绝对坐标。
2. 引脚方向：静态符号用 `pin_info.direction`；动画符号从 `symbol_bbox` 的四条边界与 pin 坐标关系推出。方向用于出线，不可用中心连直线。
3. 网络分组单独建档：`(CiID, pin_name) -> net`，NC 单列。不得用顶层显示标签当唯一主键（VCC/GND 符号有重名，用 `wire:<CiID>`）。
4. 读前记录源文件 SHA-256；读的是原始/基线，不是旧失败候选的几何。
5. 读包/图层/属性计数只代表 L0。下一步用 `multisimforge.check.check_file`；再下一步用 `scripts/audit_multisim.py`。

详见 [`rules/01-object-model.md`](rules/01-object-model.md)。

## 4. 写规则（最重要的部分）

### 4.1 唯一推荐的整板路线

**干净布局 + 独立求出的目标网络表 → `Builder.wire_all()`（调用 `router.route_all()`）→ 新文件 → L1/L2 → L3。**

- 运行时可把完整代码作为模板：[`scripts/rebuild_vending_machine.py`](scripts/rebuild_vending_machine.py)。
- 它保留成功 `重建_07` 的实际流程：解析 01 布局 → 为 43 个可见网络新建 `CiNode` → 重接可见端口/保留隐藏脚 → builder 创建 146 锚点/路由树/T 接点/导线/文字。
- `route_all(connections, boxes, labels)` 需要 `connections[net]=[{x,y,refdes,direction,connector,...}]` 和每个 symbol 的 `boxes`。先置 `router.CROSS_COST=600`。
- 不要在旧坏版本上“补线”。不打断每根坏线的对象，就无法保证新关系；从布局基线重新生成。

### 4.2 哪些 API 能用，哪些只可做极小事

| API | 评价 |
|---|---|
| `builder.Builder.wire_all` | **推荐**：我们成功例子的完整原生关系生成器，含锚点/T 接点/文字/引用表 |
| `router.route_all` | 推荐用于从零生成树；产生 `edges, junctions`，由 wire_all 写成真正对象 |
| `xmlio.load/save`, `check_file` | 只读/验证用 |
| `msedit.Doc.add_wire` / `add_extpin` / `attach_pin` | 可做 1 个网络的最小学实验；**不足以批量生成完整的 T 接点、节点文字与反向索引**。`重建_05` 的失败就是此层不够 |
| 旧 `vending_route3/4.py`、旧整板路由结果 | 历史负样本，禁止拿来做新候选的起点或回退 |

### 4.3 逐层对象约束（写入后必须成立的 invariants）

- **网络节点**：每个有线的网络一个新建 `CiNode`（本样例 43 个）；可见接线端口的 `Nodes` 指回它，节点 `Ports` 反向列出。6 个 NC 清空；隐藏电源脚保留原有节点。
- **引脚锚点**：每个接线可见脚一个 `CODPinComp`（146 个）；`CenterX/Y=pin`，`Mobility=1`, `Pen-Style=5`；锚点 `ConnectList` 只指回原 `CIITPinConnectorComp`，而 connector 的列表只指向该锚点。
- **T 接点**：每个分支位置一组 owner(`Objects` 中 `CODPinComp`, `Mobility=0`, `CenterX=CenterY=0`, `Transformer-M20/21=点坐标`) + 每入线一个 member(`ReferencedComponents`, `Mobility=1`, `Pen-Style=5`). owner `ConnectList` 列 members，member 反向指 owner；member 中心坐标等于 owner 坐标。
- **导线**：每根 `CIITLinkComp` 的 `Connect1/Connect2` 必须各是唯一锚点/唯一 member（每个资源只一次）；`Node` 指向该网络节点；`NetModifier=&ASCNI_EWB_NET_NAME` 且 `Value=&ASC<net>`；带唯一 GUID；自定义类型 `plain=False` 等价。
- **网络文字对象**：每网络一个 `CODNodeTextComp`（43 个）；`Links` 一次列出该网络全部导线；每根导线的 `NodeText` 回指它。不是每线孤立一个文字。
- **登记**：新节点在 `Elements` 且登记到 `CiCircuit/Nodes`；新对象进入 `Objects`；引用/索引在 `ReferencedComponents`；不可只改一边。
- 具体 XML 路径/样例见 [`rules/02-read-write-contract.md`](rules/02-read-write-contract.md)。

### 4.4 写后自检是强制的

用 `scripts/audit_multisim.py --json` 审计，再依赖 `scripts/verify_multisim.py`。成功样例断言值：`problems=0`, `nets=43`, anchors146, owners58, members176, wires161, texts43；warnings仅交叉181（06为锚点146/owners59/members178/wires162/texts43，交叉203并多一条地符号穿体 warning）。任何 `bad != 0` 不允许交付为完成版。

## 5. 交互仿真时间

交付 F5 可用版通常要固定 `TMAX` 与 `TSTOP`。用 `scripts/set_simulation_time.py --src ... --out ... --tmax 1e-04 --tstop 600`。仅改 SimState 的 TMAX/TSTOP，不碰网络/绑定。先输出到新文件，重读校验后交付。默认 `TSTOP=600` 只是本样例测试值，不是所有电路通用常数。

## 6. 何时用 route_all / 何时需要别的路由

- route_all 在 bundled `router.py`：稀疏坐标 A*，障碍为器件 bbox，pin escape 9，拐弯有代价，`CROSS_COST` 默认90；本案例成功用600。
- 多引脚网：先连最近两脚，再逐个接到现有线树最近点；接线点生成 junction。
- 短网先布、长网绕行；失败最多试4种顺序；任一失败时 `allow_fallback=False` 直接不保存。
- 本样例 route_all 首次全过：161线，58 junction（56 个三度、2 个四度）。不要手工改它的 edges/junctions；要优化交叉应先读 [`experience/failure-ledger.md`](experience/failure-ledger.md) 的风险。

## 7. 读本目录的顺序

1. [`rules/01-object-model.md`](rules/01-object-model.md)
2. [`rules/02-read-write-contract.md`](rules/02-read-write-contract.md)
3. [`rules/03-routing-and-geometry.md`](rules/03-routing-and-geometry.md)
4. [`rules/04-validation-release.md`](rules/04-validation-release.md)
5. [`experience/case-study.md`](experience/case-study.md) + `experience/failure-ledger.md`
6. [`scripts/README.md`](scripts/README.md) 与成功样例目录。
