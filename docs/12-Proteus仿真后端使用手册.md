# 让 AI 做 Proteus 工程 · 实操手册

> 工程内位置：`sim_backend/proteus/`，运行库在 `vendor/`，脚本在 `scripts/`，模板与参考工程在 `samples/`、`templates/`。脚本通过 `PROTEUS_HOME` 读取 Proteus 安装目录，默认 `C:\Proteus 8 Professional`。
> 这份文档是给"另一个 AI"看的：路径、API、电气规则、踩过的坑、交付检查。
> 来源：十字路口交通灯 74LS160/138/153/192/48 仿真项目，实测 60+ 轮迭代总结。

---

## 0. 环境与文件位置（全部已验证存在）

| 东西 | 路径 |
|---|---|
| Proteus 主程序 | `C:\Proteus 8 Professional\BIN\PDS.EXE`（8.17 SP2） |
| 器件库 | `C:\Proteus 8 Professional\DATA\LIBRARY` |
| 图纸模板 | `C:\Proteus 8 Professional\DATA\TEMPLATES\`（`111.DTF`、`simism123.DTF` 为无标题栏模板；`DEFAULT.DTF`、`Landscape A0.DTF`…） |
| 空白模板工程 | `C:\Proteus 8 Professional\DATA\SAMPLES\Graph Based Simulation\Rescap.pdsprj` |
| API 库（vendored） | `$env:USERPROFILE\Desktop\works\eda\dual_mcu\vendor` |
| 专用 Python | `$env:USERPROFILE\Desktop\works\eda\.venv-proteus\Scripts\python.exe` |
| 整机生成器（成品） | `...\eda\dice\build_full.py` |
| 单方向验证生成器 | `...\eda\dice\build_main4.py` |
| 仿真可行性检查 | `...\eda\dice\traffic_err.py`（启动 PDS 跑仿真，检测错误对话框） |
| 纸张大小 | `...\eda\dice\paper.py` |
| 最终电路 | `$env:USERPROFILE\Desktop\交通灯_验证\OK6_红绿灯修正.pdsprj`（61 元件） |
| 标签拉开版 | `...\交通灯_验证\OK7_标签拉开.pdsprj` |

---

## 1. 最小可运行骨架

```python
import sys, pathlib
sys.path.insert(0, r"$env:USERPROFILE\Desktop\works\eda\dual_mcu\vendor")
import device_library
REAL = pathlib.Path(r"C:\Proteus 8 Professional\DATA\LIBRARY")
device_library.LIBRARY_ROOT = REAL                      # 必须指向真实器件库
device_library.Library.__init__.__defaults__ = (REAL,)   # 不补这一行 import_device 会找不到库

from proteus_automatic_api import Circuit

c = Circuit(template_project=r"C:\Proteus 8 Professional\DATA\SAMPLES\Graph Based Simulation\Rescap.pdsprj")

for d in ("CLOCK", "74LS160", "74LS138", "7SEG-COM-CATHODE"):
    try:
        c.import_device(d)          # 用到的器件必须先导入
    except Exception:
        pass

c.add("CLOCK", "V1", "1Hz", 0, 0)       # device, ref, value, x, y
c.add("74LS160", "U2", "74LS160", 40*100_000, 0)

def net(name, *pins):                   # pins 写成 "U2.Q0" 或 ("U2","Q0")
    for p in pins:
        c.add_terminal("label", name, pin=tuple(p.split(".")))

net("CLK", "V1.*", "U2.CLK")
c.add_terminal("power", "VCC", pin=("U2", "ENP"))
c.add_terminal("ground", "GND", pin=("U2", "D0"))

c.save(r"C:\...\out.pdsprj", title="Traffic Light", overwrite=True)
```

**坐标单位**：`1 mm = 100_000`（内部是 1e-5 mm）。
`c.add()` 的 x/y 是整数（这个单位），不会自动缩放，写 `40` 就是 0.4 µm。

**API 方法**（`Circuit`）：
```
open(path) / save(dst, title=None, overwrite=False)
add(device, ref, value, x, y, *, rotation=0, mirror_x=False, mirror_y=False, properties=None)
add_terminal(kind, name, pin=None, *, position=None, rotation=None)   kind = "label" | "power" | "ground"
delete_terminal(id) / terminals() / components() / pins(ref) / nets() / move(ref, x, y)
connect(...) / delete_component(...) / rotate(ref, …) / mirror(...)
import_device(name) / import_from_project(path)
```

---

## 2. 连线规则（照着做，不会错）

1. **只用网络标号端子**（`add_terminal("label", "NETNAME", pin=("U2","Q0"))`）；同名 = 同一个网络。
2. **一个引脚只能有一个端子**。重复会报：
   `No simple junction bus fits this layout: Pins share the same bus attachment`
   → 用 `c.nets()` 先看网络已有成员，再决定是否要重复接。
3. **先 `c.add()` 器件，再 `add_terminal`**，否则报 `Unknown component in connection`。
4. 器件必须出现在 `import_device` 列表里，否则 `Device is not in the imported template library`。
5. **位号格式**：`[A-Z][A-Z0-9_]*[0-9][A-Z0-9_]*`（如 U2、R12、DS100），不能重复、不能过长 →
   `Duplicate/oversized reference`。不同方向建议用不同百位：主干 100+、支干 200+。
6. 电源用 `add_terminal("power","VCC",pin=…)`，地用 `add_terminal("ground","GND",pin=…)`。
   不要试图用 label 名 "VCC" 代替电源端子。
7. 保存前自检（必须）：遍历 `c.nets()`，确认关键网络的端点集合 = 预期（如 Q0 必须含
   U2.Q0 + U3.A + 6 片 153 的 A）。自检不过**不要出图**。

---

## 3. Proteus 器件实际引脚名（本机库，逐字抄）

| 器件 | 引脚名 |
|---|---|
| 74LS160 | D0 D1 D2 D3 Q0 Q1 Q2 Q3 ENP ENT CLK LOAD MR RCO |
| 74LS138 | A B C E1 E2 E3 Y0~Y7 |
| 74LS153 | 1X0~1X3 1Y 2X0~2X3 2Y A B 1E 2E |
| 74LS192 | D0~D3 Q0~Q3 UP DN TCU TCD PL MR |
| 74LS48 | A B C D QA~QG BI/RBO RBI LT |
| 74LS30 | A~H Y（8 输入与非门） |
| 74LS74 | D Q CLK $Q$ S R |
| 7SEG-COM-CATHODE | A B C D E F G COM |
| LED-RED / LED-GREEN / LED-YELLOW | A K |
| RESISTOR / CAPACITOR | 1 2 |
| CLOCK | `*`（输出脚，用 `"V1.*"`） |

注意：`74LS04`、`74LS08` 在本库里是**单门器件**（每片只有 1 个门，多门请多放几片）。
引脚名有斜杠的（`BI/RBO`）直接写 `"U105.BI/RBO"` 即可。

---

## 4. 电气规则 + 踩过的坑（最重要的部分）

### 4.1 控制脚极性（低有效，最常翻车）
| 芯片 | 脚 | 有效电平 |
|---|---|---|
| 74LS192 | **MR** | **高有效**（接 GND=正常计数；接高=清零） |
| 74LS192 | **PL** | **低有效**（接 VCC=不装载；接低=一直装 D 的值） |
| 74LS192 | UP / DN | 上升沿时钟 |
| 74LS160 | **MR** | **低有效**（接 GND=一直清零 → 状态永远是 0） |
| 74LS160 | **LOAD** | **低有效（同步）** |
| 74LS153 | 1E / 2E | 低有效使能（接地=使能） |
| 74LS138 | E1 高 / E2、E3 低 | 输出 Yn 低有效 |
| 74LS48 | LT / BI/RBO / RBI | 低有效 → 不用的必须接 **VCC**，否则全灭 |

### 4.2 低有效信号合并要用「与门」
`S0..S3` 是低有效的（同一时刻只有一个为低）。
- "两个相位任一有效" = 低有效信号的 **OR** = **AND 门**（`AND(0,1)=0`）。
  踩坑：红灯用了 74LS32 或门 → 永远不亮。
- "装载条件 = 全 0 或 全 1 都触发" = 低有效的两个检测输出用 **AND** 合并（74LS08）。
- 用或门（74LS32）会变成"必须两个都为低"，永远不成立。

### 4.3 上电初态不可控
- 74LS192 的模型上电常见 **1111**（不是 0）；74LS160 也见过初态=2。
- **不要用 RC 做上电清零**：仿真里电容的直流工作点会让 MR 挂着（要么一直清零卡 0，要么无效）。
- 可靠做法：加**"全 1 检测"**（74LS30 直接接 8 个原始输出）并入装载门，上电瞬间自动装入预置数。

### 4.4 状态机不要用组合逻辑窄脉冲当时钟
Proteus 数字门是**零延迟**的：由 "==01 检测" 这类门电路形成的脉冲宽度不足一个仿真步长，
74LS160 的 CLK 有时抓到、有时抓不到 → 状态乱跳 / 卡死 / 丢相位。
**正确做法**：`CLK ← 1 Hz 时钟`，`ENP = ENT ← "计数==01" 的电平`（电平保持整整一拍）。
等价于"先到 0 的一方向决定相位结束"。

### 4.5 LED 必须串电阻
- LED 直挂在逻辑输出上会**把电平钳位**（高电平读成未知），还会让 PROSPICE 报
  `TRAN: Timestep too small ... #L4_H4#branch`。
- 每只 LED 串 **330 Ω**（VCC → R → LED 阳极 → LED 阴极 → 信号）。
- 数码管段线不需要串电阻（74LS48 直接驱动）。
- **不要**为了调试在逻辑脚上挂"指示灯"（会把关键信号拉塌——整台机器曾因此怎么都不动）。

### 4.6 其它
- 74LS30 多余的输入要接 VCC（高）才不影响结果。
- 级联：个位 74LS192 的 **TCD → 十位 DN**，直接连，不要额外门（已验证可靠）。
- 74LS160 做模 4：`MR` 接 VCC（不用），`LOAD = NOT(Q2)`，`D0~D3 = GND`；四状态才能装 4 组预置数。
- 555 模拟定时（报告的 NE555 方案）在这个仿真里**起不来**（PROSPICE Gmin 不收敛）→
  用 `CLOCK` 器件（属性 Frequency=1Hz）。交图时若必须画 555，可画上但不接进主电路。
- 电源脚：Proteus 的 74 系列默认隐藏电源脚，通常不用接；如需显式供电视器件而定。

---

## 5. 标准工作流

```
① 画模块级框图（谁驱动谁，4 个相位 → 预置数 → 倒计时 → 显示）
② 写生成器 build_xxx.py（一次产出完整工程，不手工拖线）
③ 运行 → 打印网表自检 PASS（关键网络端点齐全）
④ 用 dice\traffic_err.py <pdsprj> 或人工在 Proteus 里 调试→运行仿真
⑤ 用户反馈现象（"第几秒 / 哪个方向 / 显示几 / 哪只灯"）→ 定位 → 改 → 重跑
⑥ 交付前：无标题栏模板、A0 纸张、标签不重叠、无 LED 干扰（或已串电阻）
```

**重要方法论**：现象 → 假设 → 做**最小电路**验证假设（一个芯片 + 数码管/表），
不要一次改整机。验证通过再推整机。

---

## 6. 常见报错速查

| 报错 | 原因 | 修法 |
|---|---|---|
| `Duplicate/oversized reference` | 位号重复或不合规 | 换唯一位号（按方向分段编号） |
| `Unknown component in connection` | net 引用了还没 add 的器件 | 先 add 再 net |
| `Device is not in the imported template library` | 漏了 import_device | 补进导入列表 |
| `Pins share the same bus attachment` | 一个引脚贴了两个端子 / 同一网络重复接 | 删重复的端子 |
| `Unsupported sheet objects` | 文件被界面编辑过（图形对象） | 用生成器重出，或用界面手动改 |
| `SPICE: Gmin stepping failed / singular matrix` | 有模拟器件（RC/555）不收敛，或 VCC-GND 短路 | 去掉模拟部分；检查电源端子 |
| `TRAN: Timestep too small … #xxx#branch` | LED 直挂 / 理想源短路 | LED 串 330Ω |
| `Real Time Simulation failed to start` | 同上 | 同上 |

---

## 7. 布局与标签（防重叠）

- 用 `c.move(ref, x, y)` 把器件的引脚框左上对齐到 (x, y)：
  `x = 目标x*MM - min(pin.x)`，`y = 目标y*MM - max(pin.y)`（注意 y 向下为负）。
- 纸张和坐标系以真实 PDS 保存的模板为准：PDS 图纸原点在图框中心，生成坐标要统一减去图框中心偏移（A3 模板见 `test/test3/assets/template_A3.pdsprj`），不要照默认页面大小猜坐标；脚本直接设置纸张不可靠，`dice\paper.py` 只作辅助。
- 自动排布：每个器件按 `bbox + margin` 计算宽度（IC 2.6 mm、7SEG 4 mm、LED/R 3 mm），
  横向间隔 ≥ 8 mm、行距 ≥ 10 mm，一行放不下换行；同时给位号、参数、标签留出净空，文字本身也要进布局包围盒。
- **相邻引脚的标签会叠字**（只隔 2.54 mm）→ 不要按列循环交替深度；同侧标签按列从左到右采用单调阶梯外移（例如按 `len<=2: 2.54mm; len=3: 3.81mm; len=4: 5.08mm; len>=5: 6.35mm` 外移，密引脚再按列增加阶梯深度），保证较浅标签右侧没有更深列引线穿过文字。
- **左向引脚长网络名**：默认文字锚点贴近端子圆圈，按引脚方向额外外移并随名称长度增加；旋转电阻、三极管、排阻、晶振、按键等位号/参数用 `label_offsets` 显式放到本体外侧，U1 的 `PROGRAM` 属性用 offset 移到左侧空白区。
- 图面完成判据：真实 PDS 整图视图逐区放大无重叠/压线/出框，且布局前后网表、元件值不变；调试图统一放进 `_dbg/debug_images` 等子目录，工程根目录不留散落截图。
- 去标题栏：Proteus 界面 **设计 → 编辑图纸属性 → 模板(模型名) → 选 111 或 simism123**。
  （脚本改模板不生效，必须界面里改。）
- 完整通用机制与跨阶段移交清单见 `agents/proteus/rules/layout-and-cross-stage-handoff.md`。

---

## 8. 已跑通的交通灯参考结果（验收标准）

四相位、51 秒一轮：

| 相位 | 时长 | 主干道 | 支干道 | 主干灯 | 支干灯 |
|---|---|---|---|---|---|
| S0 | 25 s | 25→01 | 28→04 | 绿 | 红 |
| S1 | 3 s | 03→00 | 03→00 | 黄 | 红 |
| S2 | 20 s | 23→04 | 20→01 | 红 | 绿 |
| S3 | 3 s | 03→00 | 03→00 | 红 | 黄 |

器件：74LS160×1、74LS138×1、74LS153×6、74LS192×4、74LS48×4、7SEG×4、
74LS30×5、74LS08×6、74LS04×19、LED×6、330Ω×6、CLOCK×1 → **61 个**.

预置数表（S0…S3）：
- 主干道：T1=[1,0,1,0]，U0=[1,1,1,1]，U1=[0,1,1,1]，U2=[1,0,0,0]，U3=[0,0,0,0]
- 支干道：T1=[1,0,1,0]，U0=[0,1,0,1]，U1=[0,1,0,1]，U2=[0,0,0,0]，U3=[1,0,0,0]

---

## 9. 交付检查清单

- [ ] 生成器可重跑（build_full.py），自检 PASS
- [ ] 打开工程能跑仿真、无错误对话框
- [ ] 无标题栏（模板 111 / simism123）
- [ ] A3/A4 原生图框、器件与标签不重叠、无出框
- [ ] LED 全部串 330Ω（或不放 LED）
- [ ] 预置数表与相位灯色一致
- [ ] 文件名用中文可辨（OK6_红绿灯修正.pdsprj 之类）
- [ ] 调试图归档，工程根目录无散落截图

---

## 10. AT89C51 单片机交通灯实测（2026-12-29）

本地工作副本：`test/test3/交通灯控制板_Proteus仿真.pdsprj`（不随仓库发布），由 `test/test3/build_traffic.py` 一次生成；固件 `fw/main.c`、`fw/main.hex`，AT89C51 12 MHz。

### 工程组成（40 器件）

- 主控 AT89C51 ×1，7SEG-MPX2-CA 两位共阳数码管 ×2（NS-TIME-1、EW-TIME-1），RESPACK-8 10K 上拉 ×1，RX8 300R 段限流 ×1，12 MHz 晶振 + 30pF ×2，复位 RC（10uF + 10K），去耦 100nF/10uF。
- 4 个 PNP（SS8550）+ 1K 基极电阻驱动位选 S1~S4；6 路 LED（共阳接 VCC，阴极经 150R 到 P2.0~P2.5）；KEY1~KEY4 接 P3.2~P3.5（当前固件未使用按键）。
- 实物板上的 CONN-SIL2/4 排针在 Proteus 没有仿真模型，仿真工程不放置，只保留电气等效网络。

### 仿真专用电路与必须固定的模型属性

1. **U1 不接外部 VCC/GND/EA**：Proteus 的 AT89C51 模型自带隐藏 VCC、GND、EA 原语；外接电源端子会报 `[SPICE] singular matrix: check node #Y...b#branch`。去掉后仿真正常启动，EA 默认高电平、固件可运行。
2. **RP1 设 `MODTYPE=ANALOG`**：RESPACK-8 默认 `DIGITAL` 不能作为 P0 的模拟上拉，P0 浮空会导致显示异常。
3. **位选下拉 R6~R9 10K**：S1~S4 各对地接 10K，拉低 PNP 关断后的浮空公共极，避免鬼影/乱亮。教材明确标注仅仿真需要、不参与 PCB；转实物板时从 BOM/PCB 删除。
4. 生成器末尾调用 `configure_power({"GND": 0, "VCC/VDD": 5}, {"VCC": "VCC/VDD"})`；`sim_backend/proteus/vendor/component_codec.py` 已改为写 `SCRIPTS/PWRRAILS.DAT` 时同步把该文件名登记进 `PROJECT.XML` 的 `SCRIPTS/STRING` 列表。
5. 调用 `build_traffic.py` 前先 `Stop-Process -Name PDS -Force` 关闭旧 Proteus 进程（产物在默认交付路径 `交通灯控制板_Proteus仿真.pdsprj`），再 `Start-Process PDS.EXE '"工程路径"'`。

### 启动与整周期验收

- PDS 启动约 6–10 秒后才加载完成（标题先是工程名，随后 `Loading STARTUP` 结束）；等待 ≥10 秒再发送运行命令 `WM_COMMAND 576`。
- 运行判据：状态栏出现 `ANIMATING: 00:00:xx.xxxxxx`，无 VSM Debugger / Simulation Errors 弹窗。
- 按 1 秒间隔抓取 31 帧覆盖完整循环。实测四相位（30 秒循环，倒计时为 NS / EW）：

| 相位 | 主干道 NS | 支干道 EW | 倒计时示例 |
|---|---|---|---|
| S0 12 s | 绿灯 | 红灯 | 12/15 → … → 01/04 |
| S1 3 s | 黄灯 | 红灯 | 03/03 → 02/02 → 01/01 |
| S2 12 s | 红灯 | 绿灯 | 15/12 → … → 04/01 |
| S3 3 s | 红灯 | 黄灯 | 03/03 → 02/02 → 01/01 |

- 抓帧中每个相位的两位数字均正确点亮，6 路 LED 的颜色与方向互锁正确；31 帧证据在本地 `test/test3/_dbg/seq_main/montage.png`（不随仓库发布）。
- 运行中不要发送 `332` 等视图框选命令，也不要在未加载完成时发送命令；缩放只用于事后查看，截图后不要再把视图缩至极小。

### 布局整理与最终复核（2026-12-30）

- 原生 A3 模板 `test/test3/assets/template_A3.pdsprj` 在 PDS 中保存；生成器改用 `OX, OY = 210, 145` 按图框中心平移，器件全部进入 A3 图框。
- 分区：时钟/复位在左上，U1 居中，RP1/RN1 与 DS1/DS2 在右侧，LED 上下两行拉开（top y=110、bottom y=45），驱动 Q1~Q4 与按键 KEY1~KEY4 按列对齐（pre x=198/254/310/366）。
- 标签与文字：左向长网络标签沿引脚方向按名称长度外移；DS1/DS2 十根密引脚改为从左到右单调阶梯深度；LED、限流电阻、三极管、排阻、晶振、按键的位号/参数用 `label_offsets` 放到本体外；U1 的 `PROGRAM` 属性 offset 移到左侧空白区。
- 布局重排未改拓扑与固件：重新用 PDS 8.17 SP2 打开，A3 整图逐区放大无重叠/压线/出框；运行后状态栏 `ANIMATING: 00:00:07.650000`，无报错框；重采 32 帧覆盖完整 30 秒周期，证据在 `test/test3/_dbg/seq_main_v5/`（`f00.png..f31.png`、`montage.png`）。
- 调试图归档：`test/test3/_dbg/debug_images/` 59 张布局与调试截图；工程根目录 0 张 png/jpg。最终 A3 整图见 `_dbg/debug_images/layout_final_sheet.png`（均不随仓库发布，仅本地证据）。
- 边界：该 Proteus 工程用于逻辑/时序辅助验证，不替代嘉立创原理图与 PCB；仅仿真下拉 R6~R9 不进入主线 BOM/PCB；交通灯控制板max 仍是项目唯一实物上电案例。
