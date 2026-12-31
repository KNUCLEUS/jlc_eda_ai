# 嘉立创 EDA 全流程 Agent 入口

> 先读本页，再按任务读 `agents/` 的专项规则；完整复盘见 `docs/14-项目经验总结.md`。本文件是导航和硬约束，不再堆叠所有过程日志。

## 1. 定位

- 公开仓库：`github/` ↔ `https://github.com/KNUCLEUS/jlc_eda_ai`，持续更新；对外只发布可公开内容，必须带话题 `#嘉立创EDA AI生态热身赛`。
- 本地工作区和过程稿：`jlc_模数电/`、其他本地目录不直接公开。
- 主线：**嘉立创 EDA 原理图 → PCB → 实物**。CircuitJS、Multisim、Proteus 是辅助仿真验证，不能代替主线交付。
- 每次按用户当轮范围做：只说某仿真就只做那项；说做硬件工程就先完成原理图和 PCB。能连续完成的一批任务不要每 1～3 条就停下来汇报。

## 2. 文件怎么找

| 要做什么 | 先读 |
|---|---|
| 总规程、权限、证据分级、学习闭环 | `agents/README.md`、`agents/shared/AGENT.md`、`agents/shared/rules/` |
| 嘉立创 EDA 原理图/PCB（主线） | `agents/easyeda/AGENT.md`、`agents/easyeda/rules/cli-schematic-writeback-and-refresh.md`、`agents/easyeda/experience/`、`docs/14-项目经验总结.md` |
| 改 Multisim `.ms14`、对象关系、可撤销性 | `agents/multisim/AGENT.md` 及 `rules/`、`experience/`、`scripts/` |
| Proteus / CircuitJS 辅助仿真 | `agents/proteus/README.md` / `agents/circuitjs/README.md` |
| 给仓库做代码/文档改动 | `github/README.md`、`github/docs/08-工作流程与约束.md`、测试命令见下 |

## 3. 硬约束

### 证据与停止条件

- 先备份/读源数据，再改工作副本；原件不可变。完成后回读实际对象、网表/DRC、数量、坐标，不能只看命令返回 `ok`。
- 证据等级：L0 可解析 → L1 静态检查 → L2 关系/网表/几何对账 → L3 真实软件打开或用户验收。上一级不能冒充下一级。
- `completed + progress:100` 仍可能有 `partial:true`；DRC 0 也可能漏掉单焊盘网络、无实体端口的虚拟网络、板外封装。报告时必须列真实 warning 和未完成项。
- 真实验收前不得写“完成/可交付”。用户负责的仿真交互测试由用户操作，AI 不重复慢速视觉代测。

### 嘉立创 EDA（主线）

- 用户指定只用 CLI 时，只通过 `lceda-pro invoke/doc/session` 等 CLI 工作，不切换桌面自动化、不开无头会话、不关闭用户会话。
- 原理图必须与仿真的逐门画法一致。逻辑门从用户个人库 `*_GATE` 取信号单元和电源单元，禁止整颗封装替代；其他器件优先系统库，换库前经用户同意。
- 要真实导线，不用网络标签桩/短桩冒充。引脚坐标从运行时读取；避障正交布线，异网不允许重叠或端点碰触，不搞中心星形扇出，不用改名掩盖错连。
- 同一网络在真实 T 点分线，批量写完再回读网表；以逐引脚成员为准，不能有 `$1N...` 杂网。用户拒绝挤牙膏式分批。
- PCB 从当前原理图重新同步；逻辑符号数 ≠ 封装数，按位号/封装/焊盘/网络核对。板框默认 ≤100×100mm，最终必须导出实测 mm，并检查每个封装都在板内且没有远离器件区的孤立件。
- 不要凭文档描述猜坐标方向：`pcb_MathPolygon` 的 `R` 参数和板框实际 bbox 必须用导出 `getAutoRouteJsonFile().boardOutline.bbox` 验证；本轮曾因 Y 方向把板框和铺铜放到错误象限。
- 自动布局后人工审位置。移器件先删旧走线/铺铜，再改坐标、回读焊盘。布线后检查 `partial`、线/孔数、各网连通和 DRC；约 0.01 的微短线曾导致 `No Connection`。
- 铺铜先建边框再重建填充，必须回读 `pcb_PrimitivePoured` 的填充；只有 Pour 边框不算。正反两面都要，范围直接与板框一致，GND 实心、不保留孤岛；以铺铜后 DRC 为准。
- 画布批量写原理图导线时，每一网络只给首条折线传 `net`，其余折线不传，由画布在共享端点/T 点自动拆散合并；每段都传同名 `net` 会生成重复 NET/ONENETNAME，完全不传会碎成 `$1N`。写后等一致性检查再导出网表逐脚核对。
- 自研 PCB 布局布线：OVAL 焊盘必须按真实跑道形距离建模，不能按外接矩形 OBB；A* 多格焊盘的候选源格也必须经过异网 `cell_free` 过滤；同排/同侧多引脚总线按几何逃逸出口顺序调度；板框用 `pcb_PrimitivePolyline` 层 11，PCB 重新同步 `importChanges` 必须 force=true，回读实际封装/焊盘/走线数量。
- 对外电源接口（2P-VH、电源排针、接线端子等）放板框边缘、开口朝外，前端面与所在板框边平行，不朝板内或斜放；先留插拔净空，再布局内部器件和布线。

### Multisim 辅助文件

- `multisimforge build` 不用于含 74LS 的整机重建；不新加模型、电源、地。只能移动现有模型再连线，按真实 `.ms14` 对象关系写。
- 删对象必须清全部引用和 RefDes 残留；改 XML 要保持 SPICE 模板换行。外挂脚本只产仿真草图，交付版必须经真实 Multisim 原生“另存为”重建网络/撤销元数据；只 `problems=0` 不够。
- 用户确认可用的 `.ms14` 是黄金样例，不修改原样。新修改必须再次原生打开/测试；全功能演示未过不能写仿真验收完成。交互测例由用户做时，AI 只给步骤、读结果。

### 网页、仓库与交付

- 网页模板及仿真布局与嘉立创原理图一致；默认静态讲解，只有用户要求仿真才加载本地 CircuitJS。布局、引线、标签、NC 标记都必须纳入真实 bbox，检查 1440×900 与1920×1080。
- 网页里的电路图、信号流图、SVG、表格和所有文字标签不得重叠、压线或被裁切：位号、参数、引脚名、网络标签、模块说明按真实 bbox 排布，文字只能放在空白区域；网页完成后必须用 1440×900 桌面端和移动端截图至少检查两遍，确认无重叠、截断、遮挡和页面级横向溢出后再交付。
- 代码能少注释就少；必要只用单行。公开文档使用相对路径，不放个人绝对路径、token、聊天原文；仓库更新后核验 commit、测试和远端。
- 测试：`py -3 tests\run_tests.py`、`tests\test_eprj3.py`、`tests\test_explain.py`。上传优先用 `scripts\publish.ps1`（GitHub API），用户明确授权更新后才上传。

## 4. 当前状态（2026-12-30）

- **数字钟**：讲解网页、Multisim、Proteus、原理图 DRC0、PCB DRC0（99.06×99.06mm，底层 GND 覆铜）、录屏资料已收尾；实物安装孔、丝印、电源/时钟入口、兼容性与上电测试未做，后续不再继续实物验证。
- **自动售卖机原理图**：已按 v8 二维紧凑化（scale 1.4、compact-gap 60、compact-iters 4、port-gap 100）写回：41 个非 sheet 单元、43 个单网导线组、43 个网络标签、43 网络，bbox 1795×780（v6 为 2455×1249），总长 42,440，431 段，8,488 单位边，249 交叉，0 失败/0 非法接触/0 body/0 pin intrusion；重开后在线单位边 8,488 与 plan 逐网一致，43 个标签 0 重叠（最小器件净空 25.5，异网导线穿越 8），网表 43 网/148 成员 0 diff、0 `$1N`，DRC 0 error / 3 条原 warning。算法为 `compact_columns` 粗压 + `compact_2d` 刚性组两轴交替分离约束，不读取截图硬编码。4 个外部信号只是虚拟端口，无实体 PCB 连接器。
- **自动售卖机 Multisim**：`重建_07_层关系重建.ms14` 是用户原生打开的辅助仿真样例；完整功能验收与实物另列，不借旧结论替代。
- **自动售卖机 PCB**：自研模拟退火布局 + 阻容行列对齐 + 八方向 45° A* 在线重布并双面 GND 铺铜：88.90×77.47mm、32 封装、273 线（顶层140/底层133；10mil 227/20mil 46）、35 过孔（SMD 焊盘内 8 个居中偏差0）、顶层108/底层95 填充区，在线 DRC total 0；回读线段方向均 0/45°倍数，2度拐点无 >45° 转弯，三岔分支无 <45° 夹角。尚待用户在嘉立创界面人工验收，不写“已交付”；实物打样/上电不再继续。通用规则见 `agents/easyeda/rules/pcb-self-layout-routing.md`。
- **交通灯控制板max（唯一实物验证）**：项目最初版嘉立创 CLI / Agent 制作；原理图 38 器件 / 50 网络 / 0 `$1N`，0 error + 1 条 `ATTRMATCHCODE` warning；PCB 38 封装、124.46×58.80mm、513 段走线、38 个过孔、DRC 0；GND 铺铜边框 2 个但当前无填充区，不计已完成铺铜。用户确认上电验证成功，照片见 `demo/traffic-light-max/`，说明见 `docs/16-交通灯控制板max实物案例.md`；只验证这一个，后续不再继续实物验证。
- **交通灯控制板_录屏演示（重建）**：新建在线工程从头重做并保存；原理图 38 器件 / 50 网络 / 152 有效连接引脚，与旧实物板网表逐脚 diff 0，0 `$1N`，DRC 0 error（1 条 `ATTRMATCHCODE` + 13 个 NC/DP 提示）；PCB 99.06×96.52mm、38 封装、270 段实际走线（顶层138/底层132；10mil 240、20mil 30）、20 过孔、双面同板框 GND 铺铜填充 60/62 区，铺铜后在线 DRC 0；线段方向 0/45°/90°、2 度转弯≤45°、分支夹角≥45°、无过孔落在焊盘内。待用户界面人工验收；J1 仍为默认朝向，未按电源接口朝外规则回调重布；不再做新一轮实物打样。复盘见 `agents/easyeda/experience/traffic-light-rebuild-2026-12-30.md`。
- **交通灯控制板 Proteus 仿真**：本地 `test/test3` 生成 `交通灯控制板_Proteus仿真.pdsprj`（40 器件：AT89C51 + 两位共阳数码管 ×2 + LED ×6 + 4 键）；AT89C51 不接外部 VCC/GND/EA（隐藏电源冲突会导致 SPICE singular matrix）、RP1 `MODTYPE=ANALOG`、R6~R9 10K 位选下拉仅仿真。布局已按 A3 原生模板居中重排：时钟/复位、U1、RP1/RN1/DS1/DS2、LED 两行、Q1~Q4 与 K1~K4 分区对齐，长标签外移与密引脚单调阶梯扇出完成；真实 PDS 8.17 SP2 加载完成后 `ANIMATING`，重采 32 帧/30 秒四相位复核通过，倒计时与 LED 相位正确。调试图归档 `_dbg/debug_images`、仿真证据在 `_dbg/seq_main_v5`，根目录无散落图片；规则见 `agents/proteus/rules/at89c51-traffic-sim.md`、`agents/proteus/rules/layout-and-cross-stage-handoff.md`、`docs/12-Proteus仿真后端使用手册.md` 第 10 节；待用户界面最终验收。
- **作品提交**：开源材料、目标验收表、连续提交、3 个测试案例与复现命令已具备；**演示视频仍未交付**（仓库无视频文件、README 无链接），A1/A2 量化统计与 A4 A/B 测试待补；提交前必须补视频链接，视频简介/话题保留 `#嘉立创EDA AI生态热身赛`。
- 详细状态和复盘见 `docs/14-项目经验总结.md`；旧版长篇规则已留存 `_archive/AGENTS-2026-12-25-legacy.md`。

## 5. 维护规则

1. 修完问题后把可复用根因补到对应 `agents/<软件>/rules` 或 `experience`，不要只追加到本页。
2. Rule 必须写：现象 → 根因 → 通用做法 → 验证方法；脚本和成功/失败证据一并保留。
3. 改 `agents/` 后运行 `py agents\shared\scripts\artifact_manifest.py create agents` 更新 `artifact-manifest.json`，升 `VERSION` 与 `CHANGELOG.md`，再打包。
4. 上传前跑仓库测试、检查 `git status`、扫描个人路径；更新后用 API 核验 commit、README 话题和远端文件。
