# 案例复盘：自动售卖机 `.ms14` 从“有线、能检查”到“终于能用”

> 证据范围：2026-12-25 的同一工作会话及用户对其他对话成功件的反馈。  
> 这不是“A* 不行就换 Dijkstra”的故事，而是**写入层语义关系是否完整**的故事。

## 1. 最终结果

**成功样例（本次 Agent 输出）**：`../examples/vending-machine/重建_07_层关系重建.ms14`

```text
43 个网络 / 45 个器件（含电源符号）
146 个引脚锚点（接线可见脚）
161 根 CIITLinkComp 导线
58 个 T 接点 owner / 176 个 member（56 个三度、2 个四度）
43 个新 CiNode；新节点 Ports 合计146；旧节点仍保留16个隐藏电源脚
43 个 CODNodeTextComp，Links合计161
check_file: problems=0, warnings=1, crossings=181, nets=43
warning 仅为：不同网络十字交叉181处
用户验收：实际打开后确认“终于可以了”
```

**成功对照（另一个对话给我们的已知可用件）**：`重建_06_AI重布.ms14`

```text
146 anchors / 162 wires / 59 owners / 178 members / 43 texts / 43 nodes
problems=0, warnings=2 (gnd走过一个GND符号本体 + crossings203), nets=43
用户明确确认“另一个对话的就可以”
```

两者逐网络比较 43/43 引脚成员完全一致；树形/交叉数略有差异。07 不是复制06，而是从零线布局按同一条原生写入路径重新生成。

## 2. 设计目标与不可变基线

- 原始用户文件 `1.ms14` / `1_原始备份.ms14`：保留原件，不直接修改。
- `重建_01_布局.ms14`：从原始备份清理得到的干净布局：45 个 `CiComponent`（31 真器件 +6 VCC +8 GND），0 导线，`problems=0,warnings=0,crossings=0,nets=2`（只有原始内部电源net）；用户实测拖动/Ctrl+Z正常。
- `重建_02_第一网.ms14`：在01上用 `vending_step1.py` 手写一条 LED_A（4点折线），曾被用户实测拖R9/LED1和Ctrl+Z正常。**后来发现它几何上穿过J1的引脚尖端，不能作为整图坐标模板。**
- 目标网络：本案例共43个，完整映射由脚本中的 `assign(...)`表固定；6个NC保持空：`U1.~BO,U1.~CO,U17.5Q,U17.6Q,U17.7Q,U17.8Q`。
- 电源符号重名：6 VCC +8 GND 不能用显示label做唯一key，需 `wire:<CiID>`。

## 3. 时间线与每版的客观证据

| 版本 | 做了什么 | 静态证据 | 原生/用户证据 | 结论 |
|---|---|---|---|---|
| `重建_03_旧算法...` | 早期旧A*路由整板 | 记录为problems=0 | 用户拖U9A后Ctrl+Z崩溃（ntdll c0000374一类堆破坏） | 禁用 |
| `重建_04_仍用旧A星_不用` | 从01/02局部起点，但后102根又调用 `vending_route3/4.py` 旧A* | 103 wires、problems=0、warnings33、crossings241、nets43；还有大量超图框告警（页面小） | 用户明确退回：“不是…接着用新的布线方式，而不是用本来就证明有问题的” | 历史，禁止拿来当起点 |
| `重建_05_新法全布线` | 重新从01用独立Dijkstra替代旧A*，后做拥塞重排；但写回仍用msedit简化writers | 103 wires/146 anchors，**无junction objects、无CODNodeTextComp**，plain modifier空；`problems=0,warnings=1,crossings=72,nets=43` | 用户：“不行，另一个对话的就可以” | 最重要的负样本：换算法≠修好 |
| `重建_06_AI重布` | 其他对话：重建43节点+146锚点+树/T接点+文字+net name modifier/GUID | 162 wires/59 owners/178 members/43 texts；problems=0,warnings2,crossings203 | 用户确认可用 | 正例/对照 |
| `重建_07_层关系重建` | 本Agent按06同款 `Builder.wire_all+router.route_all(CROSS_COST=600)`，从01完整重生成 | 161 wires/58 owners/176 members/43 texts；problems=0,warnings1,crossings181 | 用户：“终于可以了” | 新golden |

> 03/04的旧中间文件已在 `_历史版本备份`；05的未完成写回版本有Security copy作为证据；06/07在交付目录。历史版本只作负例，任何脚本不得把其走线带入新候选。

## 4. 我们在错误路线上具体误判了什么

### 4.1 把“problems=0”误当成“能撤销”

旧路由/05的 `check_file` 都通过过。但check检查的是“由wire端点、CODPinComp的ConnectList、connector_port等能否重建图形组并对应电气net”，它并不验证图形对象是否完整到足以被原生编辑器安全重算撤销堆。用户实际拖动+Ctrl+Z是唯一可信的L3。后来06/07与05的差别恰好是完整的语义对象，不是线更多或颜色。

### 4.2 把“线段坐标正确”误当成“引脚已绑定”

05使用 `msedit` 的 `add_extpin`/`attach_pin`/`add_wire`：
- 确实建了146个CODPinComp extpin并让连接件指向它；
- 但批量写wire时没创建junction owner/member、没创建每net文字、没写NetModifier/GUID；objects只有103个link+原symbols；
- `plain=True` 让 `<Element>` 为空，连网络名都没写回；这不是“少了个辅助标签”，是语义层缺失。
- 因而用户在原生应用中认为“不行”。这点比走线形状更根本。

### 4.3 把“旧A*”当成问题全部

用户之前明确拒绝旧A*及复用旧几何。我们以为换一个独立Dijkstra/拥塞优化就能通过，但05仍失败，说明还必须换写入层。最终07使用 `router.route_all`（其实也是A*性质的寻路）但配上 `Builder.wire_all`完整关系，成功。正确结论是：
**问题主要不在搜索算法名，而在写回是否生成原生完整对象；当然旧A*产物的高交叉/旧几何也继续禁用。**

### 4.4 把一个成功单线当作整图安全样本

02的LED_A线在x=1971竖直穿过J1的P1/P2引脚尖端；检查器没报。说明一小段“可撤销”不能证明全图几何合法。07重新路由LED_A避免此列。这条记入 `MS-GEO`。

### 4.5 其他被排除/纠正的猜测

- 曾怀疑缺 `CDataElementMap/CSchDesignNetLabel`；原生另存后对象数变化但并没有变可撤销，不是充分原因。不要继续围绕错误猜想加补丁。
- 曾把“显示不亮”归因于蓝色七段管Vf/On电流；用户新建布局实际测试表明蓝管可显示，**不要再声称是电流原因**。这属于未经验证的物理解释，不写进电气结论。
- 自动截图/关闭 Multisim 本身有时产生ntdll异常，污染事件日志；但用户真实操作后的撤销崩溃确实存在。诊断时把“自动关闭崩溃”与“用户Ctrl+Z崩溃”分开；L3由用户实际操作判断。

## 5. 成功做法的因果链（为什么07行）

1. **从干净布局**出发（01，0线、布局用户已测拖拽），不是从坏图补；
2. 单独构建目标43网络分组；引脚坐标和方向从真实符号对象推导；
3. `router.route_all`按跨度排序布树：先最近两脚，再pin接现有树，T点记录为junction；
4. **`Builder.wire_all`是另一个对话已验证成功逻辑**：它给每pin造锚点并双向接connector；每junction造owner+每支member，owner/member双向+同坐标；每wire端点只用一个锚点/member并写Node/NetModifier/GUID/NodeText；每net一个text对象并让Links/NodeText双向；全部登记到Objects/refs/Elements/Circuit；
5. 新建43节点，重接146个可见端口；NC清空，隐藏脚留旧；0孤立；
6. 布局页面放大到50×40，simfix只改TMAX/TSTOP到新文件；重读 L1/L2；
7. 用户原生打开/确认；才记为成功。

**检验性反证**：同一01布局、同一目标网表，05只改几何算法/线路却失败；06/07换成完整对象写入后成功。虽然这不能单独证明每一个字段都是唯一必要条件，但足以把“必须用完整关系写入器、禁止简化writer批量交付”定为硬规则。

## 6. 最终留下什么可复用

- **硬规则**：见 `rules/01..04` 与 shared 规则。
- **成功配方**：`rebuild_vending_machine.py` 是直接可跑的、从01到07同性质输出的参数化脚本。
- **自动检查**：`verify_multisim.py` L1；`audit_multisim.py` L2；`test_golden_vending.py` 回归固定07的计数/网络。
- **失败账本**：见 [`failure-ledger.md`](failure-ledger.md)，记录路线、数字、为什么不要重试。
- **可改进接口**：新软件加 `<software>/`，共用不复制；新教训用shared模板并回写CHANGELOG。不要凭这次成功给未来变化背书。
