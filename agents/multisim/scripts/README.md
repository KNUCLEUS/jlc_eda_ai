# Multisim 脚本说明（可直接运行）

所有脚本都是只读解析/新文件输出，不依赖固定桌面路径。依赖为本仓库 `sim_backend/multisimforge`（或环境 `MULTISIMFORGE_PATH`/`PYTHONPATH` 指向的同一源码）。在仓库根目录运行；若没有 `python` 命令使用本机 `py -3` 或虚拟环境解释器。

| 脚本 | 层 | 输入→输出 | 作用 |
|---|---|---|---|
| `verify_multisim.py` | L1 | `.ms14` → stdout/JSON | 调 `check_file`；problems非0时退出1；warnings原样显示 |
| `audit_multisim.py` | L2 | `.ms14` → stdout/JSON | 审计锚点/连接件、T owner/member、wire、node/text双向闭环；任何bad退出1 |
| `rebuild_vending_machine.py` | 写入 | 干净布局 + 内置43网络映射 → 新 `.ms14` + route report | 成功配方的可复现脚本：`Builder.wire_all` + `router.route_all(CROSS_COST=600)` |
| `set_simulation_time.py` | 仿真设置 | `--src --out --tmax --tstop` | 仅改新副本的TMAX/TSTOP；不碰对象关系 |

## 典型流水线

```powershell
$env:PYTHONPATH="$PWD\sim_backend\multisimforge"   # Windows; 若包已安装可省
python agents\multisim\scripts\verify_multisim.py path\old.ms14 --json
python agents\multisim\scripts\audit_multisim.py path\old.ms14 --json

# 新方案必须写新文件；不覆盖已验证样例
python agents\multisim\scripts\rebuild_vending_machine.py `
  --layout "path\clean-layout.ms14" --output "out\rebuild_new.ms14"
python agents\multisim\scripts\set_simulation_time.py `
  --src out\rebuild_new.ms14 --out out\rebuild_new_sim.ms14 --tmax 1e-04 --tstop 600
python agents\multisim\scripts\verify_multisim.py out\rebuild_new_sim.ms14
python agents\multisim\scripts\audit_multisim.py out\rebuild_new_sim.ms14 --json | Tee-Object out\rebuild_new_audit.json

# 回归黄金样例（期望 PASS）
python agents\multisim\tests\test_golden_vending.py
```

## 各脚本的边界

### `rebuild_vending_machine.py`

- 这是**自动售卖机专用但参数化路径**的写入样例：网络映射/电性归属属于该电路，换成别的电路应新建映射（不要盲改本脚本后假装通用）。路由与完整对象写入部分复用仓库 `builder.Builder.wire_all`。
- 输入 layout 必须是从干净0线布局；器件的坐标/引脚方向从输入实际读，不凭旧坐标表。
- 可选 `--cross-cost`（默认600），`--report`默认输出旁；stdout会显示 nets、wires、junction owners、texts、failures。
- `wire_all`的 `allow_fallback=False`：有route failure就抛异常、不保存完成；不要自行改成True。
- 本脚本07源输出与 `重建_07` SHA不同（浮点序列化/IDs随机性无关）但计数/网络/L2一致；发布用最终用户验收的07 fixture。验证新输出仍必须 L1→L2→L3。

### `audit_multisim.py`

Exit 0 只表示本脚本的 L2关系项全部成立（且L1无problems），**不表示L3通过**。它检查：

- anchor→connector且connector→anchor；anchor总数/连接件不同数；
- owner→member、member→owner、成员坐标=owner坐标、度≥3、成员无重；
- 每根wire两个端点各为唯一anchor/member资源且无漏用/多用；
- wire Node存在并与NetModifier同名、GUID存在且唯一、NodeText存在；`NetModifier=&ASCNI_EWB_NET_NAME`；
- 每个text Links→该net wires，每wire NodeText→text，无漏链/重复链；每net一个text；
- wired node的Ports反向匹配CiPort.Nodes、Circuit与CiCircuit.Nodes登记。
- 输出含L1摘要与 `net_members`（可用于与参考文件比）。

### `set_simulation_time.py`

只允许 `--out != --src`；若找不到 `DEFAULT_INST_SETTINGS/TSTOP`会停止不写。TMAX/TSTOP值是交互测试设置，不是电路模型参数；改后重跑L1/L2。

### `verify_multisim.py`

只读，不生成新文件；`--json`方便下一条流水线。存在warning不影响退出码但必须报告。

## 版本与发布

本目录脚本对应 Agent `1.1.0`（脚本本身自 `1.0.0` 起未改；`1.1.0` 是主线/辅助定位与路由的文档修订）。改逻辑前先备份样例hash；改后跑 `test_golden_vending.py`；若计数/交叉/hash变化，不能默默改断言——先记录变更理由、更新经验账本与CHANGELOG，再经实际原生验收才能写进accepted记录。
