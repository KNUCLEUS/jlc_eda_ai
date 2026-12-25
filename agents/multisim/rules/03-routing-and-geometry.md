# Multisim 布线、几何与布局规则

规则前缀 `MS-GEO`。几何规则服务于电气正确与对象完整，不是图面美化优先。

## 1. 输入如何给到 router

`router.route_all(connections, boxes, labels=())` 是 bundled 实现（`sim_backend/multisimforge/multisimforge/router.py`）。

- `boxes`: 每符号 `{"refdes":唯一键, "owner":唯一键, "x":bbox.x0, "y":bbox.y0, "width":x1-x0, "height":y1-y0}`。
- `connections`: `{net_lower: [{"x":pinx,"y":piny,"refdes":同一唯一键,"direction":(dx,dy),"connector":connID,"symbol":symItem,...}]}`。
- `direction`：静态门/计数器用 `pin_info` 的 `direction`，动画元件用引脚所在 bbox 边推导；它决定 pin escape 朝外，不能随机。
- 对重复电源名：键用 `wire:<CiID>`，这样 pin_escape 的 `refdes` 匹配唯一 owner。
- 在调用前 `router.CROSS_COST=600`（默认90）。这是本案例成功参数；改动参数=新方案，需要重测L1/L2/L3，不能拿07的验收为它背书。
- 43 个网络，每个pin数 ≥2；VCC 20 个可见接线pin，GND 28；均为目标分组的一部分。

## 2. route_all 的机制与边界

1. 按网络跨度短→长排序，让短网先占通道、长网绕行；
2. 多脚网络先连最近的一对 pin，再逐个把未接 pin 接到现有线树最近位置；
3. 接入位置生成 `junctions`；原有 edge 被拆成两段，每个入线对应一个 member；
4. 走水平/垂直；障碍=器件 bbox + pin boxes；pin 先 outward escape（默认9）；
5. 禁止不同网络共线重叠；交叉有代价；穿过器件内部禁止；
6. 失败会换顺序最多4次；`allow_fallback=False` 时任何失败都停止不写出。

本案例 route_all 一次全过（用 01 布局和上述43组）：**161 根线，58 个junction**（56个三度、2个四度）。`重建_06`为162/59，说明 pin列表/排序等微小输入差异可改变树形；两者网络成员一致。只要对象不变量满足，树形不同不是错。

## 3. 退出码/失败判断

- `w.route_failures` 必须为空；`wires` 数应与 161 一致（本输入）。
- `problems>0`（悬空、混网、重叠短路等）→ 不可交付。
- 交叉 warning 不自动失败：06有203交叉+1地符号穿体，07有181交叉且无穿体。必须原样报告数字。
- **不能为了让交叉数/线长好看而手动改某条 wire 的 Points**：那会让 T接点 member拆分的 edge 长度/端点不匹配，甚至改变树关系。要优化几何只能整体重跑 router/wire_all 并从 L1 重验。

## 4. 布局规则

- 从干净布局 `重建_01` 出发，坐标以实际 `.ms14` 为准，不凭旧总结的坐标表。
- bbox 用 `symbol_bbox(sym)`；动画符号的 anchor 与 pin 偏移不固定，要遍历子Item。
- 本样例有若干 power 符号 pin 初读不在9px网格上，生成前只对14个电源符号做小范围吸附（round to9）。小符号移动不改变电气网络；信号器件完全不动。
- 隐藏电源脚不引长线。NC不接。
- 图纸页面要容纳全部坐标。07 用 50×40 英寸（diag PageWidth=50, PageHeight=40），`check_file` 没有超框 warnings。不要把旧 route4 的 1123×794 默认页带进成品。
- 关键区别：`symbol_bbox` 不是器件外形的全部语义，例如导线沿 bbox 边界走可能 checker 不报穿体但会碰引脚尖端。几何坐标“贴边”要谨慎。

## 5. 一个真实几何陷阱：第一根线的 pin-tip 冲突

`重建_02` 的 LED_A 路线是：
`R9.2(1971,612) → (1971,288) → (1944,288) → LED1.A(1944,297)`。

x=1971 这段竖直从 y288 到612，正好穿过 J1 的 P1/P2 引脚尖端（1971,459/477），也是 LED1/R9/J1 bbox 的右边界列。`check_file` 对02仍报0 warning（它不把端点/引脚尖端相交当 crossing）。这个“用户已实测可拖一根线”的样本因此也不能直接复制为全图基础。07将 LED_A 重新由 router 生成，绕开 J1 列。教训：

- **最小单线可撤销，不证明它的几何在多器件网络中也正确；**
- **几何检查没有报错，不等于不存在 pin-tip 接触；**
- 用参考网表与关系审计，不把已验证样本的具体坐标神圣化，更不能把其坐标贴进新全图。

## 6. 后续想减少交叉时

07 的181个checker crossings比06的203少，但仍是 warning。若未来优化：

1. 先保留并比对对象不变量与当前成功样例；
2. 可试不同 route_all 合法输入顺序/span tie或无fallback的拥塞代价搜索，但输出必须仍为真正的树 junction对象，而不是把线改细；
3. 以 L1 problems/warnings、L2审计、L3原生撤销三者联合验收；
4. 任何只有 crossings下降、editability没测的结果都不能替换07为golden。
