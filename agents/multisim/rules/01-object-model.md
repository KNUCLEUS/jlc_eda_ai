# Multisim `.ms14` 原生对象模型（读写共用）

规则前缀 `MS-OBJ`。对象名来自 `multisimforge` 结构模板与成功样例 `重建_07`。

## 1. 两类 DOM 容器

```xml
<MSMElectronicsWorkbench>
  <Project>
    <DesignSheet> ... </DesignSheet>
    <!-- 主图 CIITDiagram 内 -->
    <Components>
      <CODComposite>
        <Objects>               <!-- Objects：能被绘制/组合的顶层对象 -->
        <ReferencedComponents> <!-- refs：可被其它对象 ID 引用的原子对象 -->
      </CODComposite>
    </Components>
    <Elements>
      <CiComponent .../> <CiPort .../> <CiCircuit>...</CiCircuit>
      <CiModel .../> <CiNode .../>
    </Elements>
  </Project>
</MSMElectronicsWorkbench>
```

- `Objects` 中可枚举 `CIITSymbolComp`, `CIITAnimationSymbolComp`, `CIITLinkComp`, `CODNodeTextComp`, T 接点 owner 的 `CODPinComp`。
- `refs` 中可枚举引脚锚点 `CODPinComp`、T接点 member `CODPinComp`、导线 `CIITLinkComp`、文字 `CODNodeTextComp` 等。
- **owner 在 Objects，member 与引脚锚点在 ReferencedComponents。** 两者都 class=`CODPinComp`，不要只按 class 盲数。

## 2. 各对象的前缀/形状/关键字段

下表针对导线的“写入网络”。数字是 `重建_07` 成功样例，`重建_06` 为括号对照。

| 逻辑对象 | XML class | 个数（06） | 关键结构 |
|---|---|---:|---|
| 器件符号 | `CIITSymbolComp` + 动画符号 | 28 +17 | 本身保留，不重建 |
| 原引脚连接件 | `CIITPinConnectorComp` | 146 接线 + 6 NC + 16 隐藏脚 | 位于符号对象内部；其 `ConnectList` 被锚点占用 |
| 引脚锚点 | `CODPinComp`(in refs) | 146（146） | `CenterX/Y=pin`, `Mobility=1`,`Pen-Style=5`; `ConnectList → [connector]` |
| 网络节点 | `CiNode` | 43 新 + 旧隐藏节点 | `LocalName=&ASCnet`, `Circuit=CiCircuit.CiID`, `Ports` 列端口 |
| 端口 | `CiPort` | 168 总 | `Nodes → [new CiNode.CiID]`；NC为空，隐藏脚留旧节点 |
| 导线 | `CIITLinkComp` | 161（162） | `Connect1/2`, `Node`, `NodeText`, `Points`, `NetModifier`, GUID |
| T接点 owner | `CODPinComp`(in objects) | 58（59） | `Mobility=0`,`CenterX=Y=0`; `Transformer-M20/21=坐标`; `ConnectList→该点所有member` |
| T接点 member | `CODPinComp`(in refs) | 176（178） | `Mobility=1`,`Pen-Style=5`; `CenterX/Y=坐标`; `ConnectList→[owner]` |
| 网络文字 | `CODNodeTextComp` | 43（43） | `Links→所有wire IDs`; 每个wire `NodeText→text ID` |

T 接点 owner 的 `ConnectList` 在成功样例中**只列 member**（`Total members=176`），不列 pin anchor；pin anchor 直接接导线端点。不要在一个 owner 上混入 pin anchor。

## 3. 一张完整连接链（必须双向）

```text
CIITPinConnectorComp.ConnectList
      ⇄  [CODPinComp 引脚锚点].ConnectList
                 ⇄
CIITLinkComp.Connect1/Connect2  ──(Node)──▶ CiNode(CiID)
                                      └─(NodeText)─▶ CODNodeTextComp
CODNodeTextComp.Links ───────────────▶ 该网络所有 CIITLinkComp.ID
```

T 接点替代其中的“引脚锚点”作为端点：

```text
CIITLinkComp.ConnectX ─▶ CODPinComp member.ID
member.ConnectList ─▶ owner.ID
owner.ConnectList ─▶ [每个 member.ID]
```

owner 位于 `Objects`，每个 member 位于 `refs`。本样例每个分支消费一个 member，**一个 member 只被一根 wire 引用一次**。

## 4. 数量恒等式（树，可作通用审计）

设全图有 `P` 个引脚锚点、`J` 个 T 接点 owner、`E` 根线，网络树共有 `C` 个连通分量（本样例
`C=43` 个有线的网络），且每个网络是一棵树：

```text
E = P + J - C                 # 森林的顶点数 V=P+J，边数 E=V-C
2E = P + Σ_j len(owner_j.ConnectList)   # 每条边两个端点：锚点/成员各被恰好使用一次
P=146, J=58, C=43, E=161；Σ_j deg(j)=176
```

不要只手算；脚本现场从对象枚举：

- `wire_count == len(anchor_ids) + len(owner_ids) - wired_net_count`；
- 每个 anchor/member 在全部 wire 端点中恰使用 1 次（本样例）；
- `sum(owner.ConnectList 长度) == 2*E - P`；
- 每个 wire 的 Node、NodeText 都能解析；每个 node 的 LocalName 与 wire 的 NetModifier 名一致。

## 5. 符号几何

- `symbol_bbox(sym)` → 器件本体/图元范围，用于障碍和引脚所在边。
- 静态多段符号（74 系列门/计数器）取 `pin_info(sym)` 的每个 `pid` 的 `x,y,direction,connector`，再用符号的 `Transformer-M20/M21` 平移。
- 动画符号（电阻、LED、开关、电容、表笔等）需遍历其嵌套 `CIITPinSymbolComp`：`Transformer-M20/M21 + CIITPinConnectorComp.ptCenterX/ptCenterY`。方向从 pin 位于 bbox 的哪条边界推出，推不出就报错停下。
- `Mobility=1` 的引脚锚点让锚点随器件移动；`CIITLinkComp` 的 `Connect1/2` 指向锚点，因此拖器件仍能保持线绑定。这是“原生可撤销”的关键之一。
- 隐藏电源脚不在可见 146 个中；不要为了“全连”强行给它们造锚点或长线。保留它们原有同名电源节点。
- NC 的 6 个（本设计为 `U1.~BO,U1.~CO,U17.5Q..U17.8Q`）必须清空端口节点，不接锚点/导线。

## 6. 网络文字

成功样例每网络一个 `CODNodeTextComp`：`Links` 全部导线、每根线 `NodeText` 指回；总链接数=导线数。样例里 `CODNodeTextComp.Output` 属性读回是空字符串，所以可依赖的是对象链接闭环，不要凭空宣称它还验证了可见显示名。若要填 `Output` 或改变外观，属于新的写变更，必须另做 L3。
