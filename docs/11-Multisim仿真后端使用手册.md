# 给其他 AI：在本机用 MultisimForge 做 Multisim 仿真和报告（交接手册）

> 工程内位置：`sim_backend/multisimforge/`。下文命令中的 `$root` 按仓库实际路径设置，其余本机 Multisim 安装路径与 Python 路径保持不变。
> 记录日期：2026-12-21。这次做的是《电路分析》实验四「RC 一阶电路的响应测试」。
> 给下一个接手的 AI 用：先读这一页，再读 `SKILL.md`。不要一上来就点 GUI。

## 0. 一句话流程

不用鼠标在 Multisim 里画图。用本地 Python 包 **multisimforge**：写一份 JSON（SPICE 风格网表 + 元件坐标 + 示波器设置）→ `builder.build()` 生成 `.ms14` → 用自带的 `capture` 自动打开 Multisim、运行仿真、截取真实示波器图和电路窗口图 → 需要的话用 PIL 把黑底截图反白 → 用 python-docx 生成 Word 报告。

## 1. 位置速查

- 项目根目录：`.\sim_backend\multisimforge`
- 包和说明都在这个目录里：`multisimforge\`、`SKILL.md`、`docs\spec.md`、`docs\parts.md`、`examples\rc_lowpass.json`
- 本次任务的脚本、网表、截图、报告源码：`<项目根>\work\rc_sim\`
  - `spec_*.json`：各电路的定义
  - `build_variants.py`：批量建 1000p / 3300p / 10000p / 100n / 微分 / 积分
  - `capture_no_adjust.py`：关闭自动重设 sim_time 的截图脚本（做尖峰波形时必需）
  - `whiten_scope.py`：把黑底示波器截图反白的示例（只针对 cap2_* 文件）
  - `build_report_rc.py`：18 页报告的生成脚本（python-docx）
  - `build_summary.py`：章节小结生成脚本
  - `report_assets\`：报告里嵌的图
  - `manual\`：用户手动截的放大波形图（含光标读数）
  - `cap_*\`：每次 `capture` 的输出目录
- 最终交付目录当时是 `$env:USERPROFILE\Desktop\RC一阶电路仿真\`：
  - `姓名-班级-仿真报告.docx` / `.pdf`
  - `姓名-班级-章节小结.docx` / `.pdf`
  - `仿真电路\*.ms14`
  - `仿真截图\*.png`
  - （桌面文件夹后来可能被用户移动；脚本/网表/截图原件仍都在 `work\rc_sim\`。）

### 工具位置和运行环境

- 主 Python（64 位，已装 numpy、pandas、python-docx、Pillow、**pywin32、scipy**）：

  `$env:USERPROFILE\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`

- `multisimforge` 的 32 位 COM 辅助 Python（有 win32com）：

  `$env:LOCALAPPDATA\MultisimForge\python32\python.exe`

  **注意**：配置代码默认去找 `...\MultisimForge\.venv32\Scripts\python.exe`，这个路径在这台机器上不存在。必须用环境变量指到上面的 `python32\python.exe`。

- Multisim 14.3 主程序：

  `C:\Program Files (x86)\National Instruments\Circuit Design Suite 14.3\multisim.exe`

- Multisim 临时工作目录：`C:\msim_work\capture\<run_id>\`

### 每次开一个新的 PowerShell 先设的环境

```powershell
$root = '.\sim_backend\multisimforge'
$py = '$env:USERPROFILE\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH = $root
$env:MULTISIMFORGE_PYTHON32 = "$env:LOCALAPPDATA\MultisimForge\python32\python.exe"
Set-Location $root
& $py -m multisimforge --help
```

如果报 `Capture extras not installed (pywin32, scipy)`，执行一次：

```powershell
& $py -m pip install pywin32 scipy
```

（当时已经装过，主 Python 里 `import win32api, scipy` 应成功。）

## 2. 先读哪些文档

- `<项目根>\SKILL.md`：命令总表、硬规则、已知限制
- `<项目根>\docs\spec.md`：spec JSON 字段、netlist 语法、元件/示波器/函数发生器写法、布局规则
- `<项目根>\examples\rc_lowpass.json`：最小的可用 spec 例子

`multisimforge` 是一个本地目录包，不是需要另外 pip 安装的库。`python -m multisimforge` 在项目根下、设好 `PYTHONPATH` 后就能用。

## 3. 写 circuit spec（核心）

最小 RC 充电电路 `work\rc_sim\spec_rc1000p.json` 长这样：

```json
{
 "netlist": "* RC step response\nV1 vin 0 PULSE(0 3 0 100n 100n 0.5m 1m)\nR1 vin vout 10k\nC1 vout 0 1000p\nXSC1 vin vout 0 nc1 0 nc2 OSCILLOSCOPE\n",
 "output": "work/rc_sim/rc_1000p.ms14",
 "layout": {"V1":[108,216],"R1":[252,180],"C1":[396,252,90],"XSC1":[540,126],
            "GND":[[108,306],[396,342],[612,198]]},
 "instruments": {"XSC1":{"timebase":"100us","a_scale":"5V","b_scale":"2V","trigger":"none"}},
 "sim_time": "2ms"
}
```

要点：

- netlist 每行一个元件/仪表，`*` 开头是注释。`PULSE(低 高 延迟 上升 下降 脉宽 周期)`。0～3V、1kHz、50%：`PULSE(0 3 0 100n 100n 0.5m 1m)`。5kHz 全响应：改成 `PULSE(0 3 0 100n 100n 0.1m 0.2m)`。
- 元件：`R1 vin vout 10k`、`C1 vout 0 1000p`、`C1 vin vout 3300p`（微分：电容串在输入与输出之间，`R1 vout 0 30k` 从输出接地）。
- 示波器六端顺序是 `<A+> <B+> <A−> <T+> <B−> <T−>`。`XSC1 vin vout 0 nc1 0 nc2 OSCILLOSCOPE` 表示 A 通道接输入（红）、B 通道接输出（蓝），A−/B− 接地，未用的 T+/T− 用唯一网名 nc1、nc2。**接地端必须和信号源地共地**。
- `layout` 的坐标是引脚包围盒中心，吸附 9 的网格；`[x,y,90]` 表示旋转 90°（电阻/电容竖放时用）。`GND` 列表里每个地面符号的位置都要给。
- 仪表：`timebase` 是每格时间，`sim_time` 是停止时间；示波器一屏是 **10 格 × timebase**。100µs/Div → 一屏 1ms（正好一个 1kHz 周期），200µs/Div → 一屏 2ms。`a_scale`/`b_scale` 是每格电压，看小信号时别设得太大：`a_scale:"5V", b_scale:"2V"` 比较合适；微分输出用 `b_scale:"1V"`。也可以写 `a_offset`/`b_offset`/`x_offset`（单位：格），以及 `trigger_source/edge/level`。
- `sim_time` 要大于电路建立稳态的时间（RC 的话至少 5τ；本次 1kHz 下用 2ms 即可；全响应用 1ms）。它和时基最好匹配，一屏 = 10×timebase。
- 输出文件名只能含字母数字下划线连字符；目录可以有中文。

## 4. 建电路：builder.build（这条能跑）

```powershell
& $py -c @"
import json
from multisimforge import builder, check
s=json.load(open(r'work\rc_sim\spec_rc1000p.json',encoding='utf-8'))
r=builder.build(s)
print(r['ms14'])
print('problems:', check.check_file(r['ms14'])['problems'])
print('warnings:', r.get('warnings', []))
"@
```

- `problems` 必须为空；`Wires of different nets cross in 1 places` 这种一般只是走线交叉，不影响正确性。
- 也可以用 CLI：`& $py -m multisimforge build work\rc_sim\spec_rc1000p.json`（**不要加 `--preview`**，见下面 COM 说明）。
- 自动布线会自动找路；有时一根线会绕一圈，但 `check` 通过 + 截图看起来正确就行。想要更漂亮，调 `layout` 的坐标并重新 build。
- **不要盲目重跑 `build_variants.py`**：它按最初的值重建所有电路，会把你后来调过的 `rc_diff`（现在 timebase=200us、sim_time=3ms）覆盖回旧设置。改哪个就编辑哪个 `spec_*.json` 后单独 `builder.build(s)`。

## 5. 截图：`capture`（真正好用的路径）

```powershell
& $py -m multisimforge capture work\rc_sim\rc_1000p.ms14 work\rc_sim\cap_1000p --timeout 150
```

它会自己启动一个 Multisim 窗口、按 F5、等仿真停住、用 Win32 `PrintWindow` 截屏，并输出：

- `<...>\<stem>_XSC1.png`：示波器面板原图（1184×867 或 592×434，看窗口状态）
- `<...>\<stem>_circuit.png`：电路窗口截图（有时会被窗口缩放裁成局部）
- `<...>\<stem>_montage.png`：电路 + 示波器拼在一张，**这个最可靠**。好的尺寸是 4134×1628；取左侧 `crop((0,0,2880,1250))` 就是“仿真电路图”，见 `report_assets\circuit_*.png`。

同目录的 `cap_1000p` 是第一次成功的 1000pF 全窗口截图；`cap_ur_1000p_b` 是 u_R 完整双尖峰；`cap_full_5k` 是全响应；`cap_full_diff_try2` 是最终的微分电路完整波形；`cap5_rc_integrator`、`cap3_rc_diff` 里有好看的整窗电路图。

**必须遵守/注意：**

1. `capture` 运行前会 `com.stop()` 杀掉后台 COM 实例，并且同一时间只能有一个 Multisim。不要同时开着你自己的 Multisim 窗口。
2. 它是后台 Win32 截图，不会抢焦点；不需要 Computer Use/cua。一次 capture 约 20～40 秒，`--timeout 150` 足够（急用可以 120）。
3. 打开后先 `read_image` 或 PIL 看图！`scope_coverage` 只是“彩色列占屏幕比例”的启发式：对尖峰/稀疏波形会把“大部分时间贴在零线”误判为“没画满”。别只看 JSON 的 PASS。
4. `capture` 有自动调 sim_time 的逻辑：coverage<0.9 就改 sim_time 再跑一遍。导致两个现象：
   - 一般方波（1000p、3300p）调完反而刚好：`sim_time_adjusted` 到约 2.82ms，一屏完整 1ms 周期。
   - **微分电路的尖峰只有很窄的彩色列，会反复触发调整，结果截出来的屏幕只剩最后一个尖峰的尾巴**。试过 50µs/Div×2.5ms、100µs/Div×2ms、50µs 都对不上。
   - 最终解法：`rc_diff.ms14` 设为 **timebase=200us, sim_time=3ms, a_scale=5V, b_scale=1V, trigger=none**，并调用下面的 `capture_no_adjust.py` 禁用启发式，一屏 2ms 里就能看到完整的 +3V 和 −3V 两个尖峰（`cap_full_diff_try2`）。
5. `capture_no_adjust.py` 的实质（30 行）：把 `capture.scope_coverage` 临时换成 `lambda img: 1.0`，再调用 `capture.capture(src,outdir,timeout=150)`，这样它不做自动重调，直接按文件里的 sim_time 截图。命令：

```powershell
& $py work\rc_sim\capture_no_adjust.py work\rc_sim\rc_diff.ms14 work\rc_sim\cap_full_diff_try2
```

6. `--cur1/--cur2` 可以在示波器里放两个光标（`--cur1 2ms --cur2 2.01ms`），但在我们的试验里两次都吸附到同一个时间 2.021ms（读到的 B=2.666V 仍可用）。**不要假设光标一定按你要求分开了**；要精确读数，最好让用户在界面上手动拖光标、截 580×428 的白底图。用户给的 4 张放大图在 `manual\`。
7. 同一次会话里连续截图，窗口有时缩小成 592×434、底部的读数栏/刻度栏会丢（例如 `cap2_*` 的图），有时又回到 1184×867。要带读数栏的完整图，重开一次 capture 或直接用用户的截图。
8. 不要用 `--desktop-screen` 除非必要：它需要前台、会打扰用户；默认的 PrintWindow 就行。

## 6. COM 相关的坑（这条很重要）

`multisimforge preview`、`sim`、`spice` 都用 COM。我们实测：

- 最初 `preview`/`sim` 报 `FileNotFoundError`：因为 `MULTISIMFORGE_PYTHON32` 默认路径（`.venv32\Scripts\python.exe`）不存在；
- 设了正确的 `MULTISIMFORGE_PYTHON32=...\python32\python.exe` 后，仍然报
  `ComError: com_error: (-2147467259, '未指定的错误', None, None)`。
- 所以本次**全部绕开 COM**：建图只用 `builder.build`（纯 Python 写 XML），截图只用 `capture`（Win32 路径）。没有用 `sim` 的数值；数据全部来自真实截图里的光标读数（或手算 RC 理论值），不要伪造“仿真数值”。
- 如果你接手后 COM 仍报错，不要在这上面耗时间。`builder` + `capture` 已经够做完整流程。若 COM 哪天正常了，`sim --nets vin,vout --tran 3m --csv dir` 可以直接导出数据；我们没有依赖它。

## 7. 把示波器黑底变白底

用户要求“背景要白的”。Multisim 示波器右下角有一个 **反向** 按钮，点一下就是白底、红蓝波形还在（用户手动截的 `manual\*.png` 就是白底）。

自动截图默认是黑底。我们是对已有截图做像素处理，**没有改波形**：

- 只在绘图区做（找 dark=像素最大值<60 的行；例如 1184×867 图的绘图区约 y=61…538；不要处理下方白色读数面板）。
- 只反转“灰/黑”像素（`max-min<=35`），红/蓝的彩色像素原样保留。**千万别整个 `ImageOps.invert`**：红会变青、蓝会变黄，底部的读数文字也会没。
- 第一个脚本只找“最长连续暗行”导致只翻转了上半屏（中间零线是一条亮线，把暗行截断了）；后来改成取全部 dark rows 的 min..max 并限制 `rows<600` 才完整。这个坑不要重犯。
- 也可以让用户直接点“反向”截白底，最省事。`whiten_scope.py` 是早期示例（只 glob `cap2_*`），后来的全尺寸图（图4/6/12/13/15 等）是用同样逻辑单独跑的。

## 8. 这次实验的数值/截图对应关系（防接错）

报告最终：**18 页、图 1～图 15、表 1～表 3，另有 4 联电路图**。`build_report_rc.py` 里 `A` 指向 `report_assets`，`OUTDIR` 当时是 `$env:USERPROFILE\Desktop\RC一阶电路仿真`（重建前先确认目录/改 OUTDIR）。

| 报告图 | 文件（report_assets / 仿真截图） | 要点 |
|---|---|---|
| 图 1(a)～(d) | `circuit_basic.png`…`circuit_full.png` | 四联电路图：基本 RC、微分、积分、全响应；每个 2880×1250（来自 montage 左窗 crop） |
| 图 2 | `fig_param_v1.png` | 用户截图：PULSE_VOLTAGE 对话框（0/3V、100ns、500us、1ms） |
| 图 3 | `fig_param_sim.png` | 用户截图：Interactive Simulation，TSTOP=0.002 s，TMAX 未勾选 |
| 图 4 / 5 | `fig_1000p.png` / `fig_1000p_zoom.png` | 1000pF uC 全周期；放大 + 光标（2.015ms、2.298V → τ=10.33µs） |
| 图 6 | `fig_ur_1000p.png` | R 两端电压 uR（+3V/−3V 尖峰），来自 `cap_ur_1000p_b` |
| 图 7 / 8 | `fig_3300p.png` / `fig_3300p_zoom.png` | 3300pF uC；2.021ms、1.402V → τ=33.34µs |
| 图 9 / 10 | `fig_10000p.png` / `fig_10000p_zoom.png` | 10000pF uC；1.980ms、23.342mV（放电尾）→ τ=98.84µs |
| 图 11 | `fig_100n.png` | 0.1µF，半周期充不满，约 1.18V |
| 图 12 | `fig_diff.png` | **完整微分波形**（200us/Div，±3V 两个尖峰都有），来自 cap_full_diff_try2 |
| 图 13 | `fig_diff_zoom.png` | 用户手截放大图：2.088ms、1.247V → τ=100.2µs |
| 图 14 | `fig_integrator.png` | 积分电路（10k/1µF）三角波 |
| 图 15 | `fig_full_response.png` | 全响应：5kHz、C=10000pF、T/2=τ=100µs；uC 0.81↔2.19V |

关键数值（来自截图读数，不是 `sim` CSV）：

- 1000p：理论10µs；读数 2.015ms/2.298V → 10.33µs（另一次 2.021ms/2.666V → 9.57µs，平均9.95）
- 3300p：33µs → 33.34µs
- 10000p：100µs → 98.84µs（用 1.5→1.98ms 放电尾）
- 微分 30k/3300p：99µs → 100.2µs
- 全响应：T/2=τ=100µs 的方波，U₁≈0.807V、U₂≈2.193V；uC(t)=3+(0.81−3)e^(−t/100µs)。
- 10k/1000p 的 uR：uR=Ee^(−t/τ)（充电），−Ee^(−t/τ)（放电），t=τ 时 |uR|=0.368E=1.104V。

## 9. 报告相关（python-docx）

- `build_report_rc.py` 里函数：`h1/h2`、`para`、`pic`、`table`、`caption`、`circuit_panel_table`。
- 图片必须放在 `report_assets` 用英文文件名引用；图片宽度用 Cm。
- 用 `doc.add_page_break()` 控制封面。
- **改图/改文字后的正确顺序**：修改 → `& $py work\rc_sim\build_report_rc.py` → 用文档转换工具 `document_convert(docx→pdf)` → 把新导出的 PDF 复制回交付目录 → `document_render` 看一眼。
- 我们踩过一次坑：只跑了 `document_convert`，忘了把新的临时 PDF 拷回，结果验证的是旧 PDF。一定要覆盖后再渲染。
- 排版：`pic()` 段落、`caption()` 都设 `keep_with_next=True`；`table()` 加了行 `cantSplit` + 首行 `tblHeader` + 行间 keep_with_next，否则表 2 会被分页切成两半（第一页只剩第一行）。改完若变 17/18 页正常。
- 添加/删图会改变图号：改 generator 里所有 `图 N` 引用（最好用 regex 对全部一起改），还要同步把 `仿真截图\图*.png` 文件重命名。本次先加2张参数图时，把原 2～13 顺延为4～15就是这个原因。

## 10. 指导书要求和缺项（已按它补过）

指导书在 `$env:USERPROFILE\xwechat_files\<微信ID>\msg\file\2026-12\《电路分析实验》指导书.docx`（微信缓存，别改）。

- 实验目的里提到了 **零输入、零状态、完全响应**；6.1 的上升沿=零状态、下降沿=零输入，6.5 补了 5kHz 全响应。
- 实验报告第 1 条要 **Uc 和 UR 两条曲线**：我们补了图 6（uR）；之前只放了 uC。
- 需要 **实验仪器、注意事项**：已加“二、实验目的与实验仪器”和 5.3 仿真步骤与注意事项。
- 要“由曲线测得 τ、与 RC 比较、分析误差”：已写 0.632E/0.368E 法和误差讨论。
- 要“总结微分/积分形成条件、波形变换特征”。
- 原来只有一张电路图，后来改成四联（基本/微分/积分/全响应），并加了两张参数对话框截图。
- 指导书说“在坐标纸上绘出 Uc 和 UR”；我们是用示波器白底截图代替的，如果老师要求手绘坐标纸，还没做。
- 封面“姓名/学号/班级/指导教师”是空白下划线，交前要填并把文件名改成 `你的姓名-你的班级-仿真报告`；还有一份 `姓名-班级-章节小结`。

## 11. 可直接贴给另一个 AI 的提示词

```text
你在 Windows 上接手一个 Multisim 仿真任务。请先只读这几份材料：
1) .\sim_backend\multisimforge\SKILL.md
2) 同目录 docs\spec.md 和 examples\rc_lowpass.json
3) 同目录 work\rc_sim\build_variants.py、build_report_rc.py、capture_no_adjust.py
4) 同目录 work\rc_sim\给其他AI的Multisim操作指南.md

环境：
$root='.\sim_backend\multisimforge'
$py='$env:USERPROFILE\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH=$root
$env:MULTISIMFORGE_PYTHON32="$env:LOCALAPPDATA\MultisimForge\python32\python.exe"
Set-Location $root
然后 python -m multisimforge --help。

硬规则：
- 不要用 GUI 鼠标画电路；用 spec JSON + builder.build(builder.build 直接返回 ms14，输出文件名只能用字母数字下划线短横)，
  检查 problems 为空。用 capture 自动运行和截图（一次约20-40秒，timeout 150）。
- 开 capture 前不要同时开你的 Multisim。不要用 preview/sim/spice：本机 COM 报 ComError -2147467259。
- 看截图后确认波形；不要只信 scope_coverage。微分尖峰用 capture_no_adjust.py，不用 stock capture 的自动 sim_time 调整。
- 不要修改用户的原始 .ms14 / 指导书；只写 work\rc_sim 下的副本；不要伪造仿真数据，数值要来自截图光标或解析计算。
- 截图要真实来自 Multisim；白底只是反色，不能改波形。不要整图 invert，红色会变青。
- 报告是 python-docx 生成：build_report_rc.py → 转 PDF → 复制回输出目录 → render 检查；图号/文件名/正文引用要同步。
```

## 12. 这次新增的关键文件

- `work\rc_sim\capture_no_adjust.py`：禁用自动 sim_time 重调（微分图的关键）
- `work\rc_sim\report_assets\fig_diff.png`：最终的完整微分波形（200us/Div，±3V）
- `work\rc_sim\report_assets\fig_ur_1000p.png`：uR 波形
- `work\rc_sim\report_assets\fig_full_response.png`：全响应
- `work\rc_sim\report_assets\circuit_basic.png`、`circuit_diff.png`、`circuit_integrator.png`、`circuit_full.png`：四联电路图
- `work\rc_sim\report_assets\fig_param_v1.png`、`fig_param_sim.png`：用户提供的参数截图
- `work\rc_sim\report_assets\fig_1000p.png` … `fig_100n.png`：白底示波器截图
