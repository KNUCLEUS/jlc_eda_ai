# Multisim 验证、交付与仿真时间规则

规则前缀 `MS-VAL`。

## 1. 四级流水线与命令

以下命令都在仓库根目录或已设置 Python/PYTHONPATH 的环境运行；脚本只依赖随仓库提供的 `sim_backend/multisimforge`。

```powershell
# L1 结构检查
python agents/multisim/scripts/verify_multisim.py <candidate.ms14>

# L2 关系审计（可选 --json；对06/07均返回0）
python agents/multisim/scripts/audit_multisim.py <candidate.ms14> --json

# L3：人工在 NI Multisim 中打开候选，拖 R9/U9A，Ctrl+Z，确认，再 F5/功能
```

若当前 Python 环境没有依赖，设置仓库内源码：`PYTHONPATH=<repo>/sim_backend/multisimforge`。脚本也会优先从同仓库的 `sim_backend/multisimforge` 找包。无第三方 GUI 操作时不能伪造 L3。

## 2. `verify_multisim.py` 期望

对 `重建_07_层关系重建.ms14`：
```text
problems 0
warnings 1
crossings 181
nets 43
```
warnings text应只有“Wires of different nets cross in 181 places”。出现任何其他 warning（穿器件/超框）或任何 problem，不当最终成功，先分流分析。

## 3. `audit_multisim.py` 期望（L2）

| 指标 | 07值 | 06对照 | 含义 |
|---|---:|---:|---|
| objects.CIITLinkComp |161|162|导线数|
| anchors（refs中的引脚锚点）|146|146|每个接线可见pin一个|
| objects.CODPinComp（owner）|58|59|T接点owner|
| refs中的member CODPinComp|176|178|每个入线分支一个|
| objects.CODNodeTextComp / refs同|43/43|43/43|每网络一个文字对象|
| new nodes wired net / nodes ports |43 /146|43 /146|每个网络一个节点，可见接线端都在新节点|
| old nodes still with ports |16|16|隐藏电源脚保留旧节点|
| wire endpoints used once |322/322|324/324|每个anchor/member恰好一次|
| bad anchor/connector reverse |0|0|锚点⇄原连接件|
| bad member/owner reverse / coord |0|0|member⇄owner且中心相同|
| bad wire (Node/NodeText/NetModifier) |0|0|三重链接与命名|
| text links total |161|162|等于导线数|
| net membership vs06 |43/43相同|基准|逐集合相等|

审计脚本应退出非0于任何 `bad_*` 或缺失关系。注意：它不能替代L3；它只能把 L2 打满。

## 4. L3 原生验收（必须具体）

建议用户步骤（最终成品的真实操作，非假称已做）：

1. 打开 `重建_07_层关系重建.ms14`（先保留原始06/07备份，不覆盖）。
2. 拖一个连接到多处的器件，例如 U9A 或 R9；看线是否随引脚走、是否出现异常连接点。
3. 按 Ctrl+Z，应恢复；重复2–3次，等待是否出现 `ntdll c0000374` 或闪退。
4. F5/交互仿真：重点确认基本可运行状态；具体功能项由用户按其测试步骤观察，不由Agent推断。
5. 若保存另存副本做进一步测试，记录变化后的hash。

证据记录：日期、文件hash、动作、软件版本、观察结果、是否崩溃。没有实际用户确认，只能交付“候选（L2通过，L3待验）”。

## 5. 仿真时间

`set_simulation_time.py` 仅将 `CIITDiagram/SimState`：
- `TMAX:string{calculate}` → `TMAX:string{<tmax>}`（多个出现全替）；
- 在 `DEFAULT_INST_SETTINGS` 后第一个 `TSTOP:double{...}` → `<tstop>`。

本次交互测试值：`tmax=1e-04`, `tstop=600`。这是交付给用户按F5的测试设置，不是电路物理参数，也不是普遍正确值。对每个新电路按需求调；保存到新文件、重读（L1/L2），确保不改网络绑定。若改回`calculate`或换时段，视为新版本并记录。

## 6. 交付包必备

- 新 `.ms14` 文件名可读且不与已验证旧名冲突（如 `重建_07_层关系重建.ms14`）；
- SHA-256、字节数、生成脚本版本/参数`CROSS_COST=600`；
- L1结果与L2审计JSON；warnings原样列出；
- L3状态：已由谁实际验证/待用户验证；
- 未改动旧版：01/02/06/07 hash对照；
- 若失败：保存失败账本，不把失败件列作交付。

## 7. 发布后回写

只有用户实际验收通过（“终于可以了”等明确信号）才将新版登记为golden；把其关键参数、对象计数、hash写入该案例的`accepted.json`与CHANGELOG。修改脚本逻辑或路由代价后必须新建版本并重过L1–L3，不拿本fixture的通过给自己免责。
