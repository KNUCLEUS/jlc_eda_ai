# 自动售卖机 Multisim 重建样例

本目录是**固定可复核的真实样例**，不是占位符。只用于回归和教学；二进制文件不在编辑器中打开改后再提交。

## 文件

| 文件 | 角色 | SHA-256（小写） |
|---|---|---|
| `重建_01_布局.ms14` | 输入：干净零线布局；用户测过拖动/Ctrl+Z；606271字节 | `a5a1a1a82e8d9783c18088477a2a00b9a9d35a990a3c24d98819abd5939a9ac7` |
| `重建_06_参考成功.ms14` | 另一对话的已知可用对照；162线/59T/203交叉+1穿地符号warning | `2c211ba2a47e0d7cd3b22c09f483873f1c0a1026db2f0be8fefa02bf73dc22ee` |
| `重建_07_层关系重建.ms14` | **本Agent最终golden**；161线/58T/181交叉；用户确认可用 | `40a7e4628131999310eda7750a10c43b781bbf61a572e6acac609af8b42d15ab` |
| `route_report_07.json` | 07的43网络引脚映射、每网络折线坐标、路由参数（X/Y绝对坐标是源文件坐标） | 见manifest |
| `audit_07.json` / `audit_06.json` | `audit_multisim.py --json` 的L1/L2证据记录；含各网络成员 | 见manifest |

还有 `accepted.json` 记录成功验收摘要。文件hash/size在本目录 `artifact-manifest.json` 与全局发布manifest里都可查。

## 07 的关键事实（回归断言）

```text
networks=43, total visible pins=152, routed pins anchors=146, NC=6, hidden power pins remain old nodes
wires=161, junction owners=58 (degrees: 56*3 + 2*4), members=176, net text objects=43
all new wire nodes=43, their Ports total=146, old hidden-port nodes=16
L1: problems=0, warnings=1, crossings=181, nets=43
warnings: only different-net crossings (十字交叉, no overlap short)
L2: l2_ok true; all bad counts 0; each endpoint used once; GUIDs161 unique
```

## 怎么复现

```powershell
$env:PYTHONPATH="$PWD\sim_backend\multisimforge"
python agents\multisim\scripts\rebuild_vending_machine.py `
  --layout agents\multisim\examples\vending-machine\重建_01_布局.ms14 `
  --output out\rebuild_reproduced.ms14
python agents\multisim\scripts\verify_multisim.py out\rebuild_reproduced.ms14
python agents\multisim\scripts\audit_multisim.py out\rebuild_reproduced.ms14
python agents\multisim\tests\test_golden_vending.py
```

脚本已在本机重新跑通：新的复现文件同样 `problems=0,warnings=1,crossings=181,nets=43; anchors146/owners58/members176/wires161/texts43`。但哈希与07不同是正常的（新分配对象ID/浮点序列化）；**07的hash guard只对07 fixture本身**。新复现文件仍需用户原生L3才可单独称可用。

## 手动验收要点（L3）

1. 保留原件，打开 `重建_07_层关系重建.ms14`；
2. 拖 R9 或 U9A，看导线是否随动；
3. Ctrl+Z，多试几次；确认无崩溃；
4. F5/按用户功能步骤检查仿真（TMAX=1e-04, TSTOP=600已在新副本固定）；
5. 如果继续修改文件/脚本/路由参数，重新从L1/L2→原生L3，不继承本次结论。

想节省先做完整结构审计，不用重读全部文档：直接跑 `scripts/audit_multisim.py` 与 `tests/test_golden_vending.py`。
