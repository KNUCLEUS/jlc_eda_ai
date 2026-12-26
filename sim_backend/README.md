# 仿真后端

本仓库保留三套本地仿真后端。用户未明确要求仿真时不启用；需要网页仿真、模拟仿真或时序逻辑仿真时按需选择 CircuitJS、Multisim 或 Proteus，三套互不替代。

## 引擎选择

| 引擎 | 适用场景 | 位置 |
|---|---|---|
| CircuitJS 网页仿真 | 用户要求网页仿真时加载，组合逻辑快速查看波形 | `templates/gate-template.html`（配置 `CIRCUIT.sim` 后）、各项目 `web/` 页面 |
| Multisim 14.3 | 模拟电路、RC 暂态、需要真实示波器截图或实验报告 | `sim_backend/multisimforge/` |
| Proteus 8 Professional | 数字时序、计数器、交通灯、单片机混合仿真 | `sim_backend/proteus/` |

## Multisim：multisimforge

Multisim 使用本地 Python 包 `multisimforge` 直接生成 `.ms14` 工程并自动截图，不通过鼠标画图。

```powershell
$root = (Resolve-Path .\sim_backend\multisimforge).Path
$py = '$env:USERPROFILE\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH = $root
$env:MULTISIMFORGE_PYTHON32 = "$env:LOCALAPPDATA\MultisimForge\python32\python.exe"
& $py -m multisimforge --help
```

标准流程：写 `spec_*.json` → `builder.build(spec)` 生成 `.ms14` → `check.check_file()` 确认 `problems` 为空 → `python -m multisimforge capture <ms14> <输出目录> --timeout 150` 获取真实电路图和示波器截图。

必守规则：

- 本机 `preview`、`sim`、`spice` 的 COM 接口报 `ComError -2147467259`，只使用 `builder.build` 加 `capture` 流程。
- 一次只运行一个 Multisim 窗口；不要用普通 GUI 鼠标画电路。
- 微分尖峰等稀疏波形调用 `work/rc_sim/capture_no_adjust.py`，固定时基 200µs/Div、`sim_time` 3ms、B 通道 1V/Div。
- 黑底截图转白底只处理绘图区灰黑像素，保留红蓝波形和下方读数栏；不要整图反相。
- 不重跑 `work/rc_sim/build_variants.py`，会覆盖已调好的 `rc_diff` 参数。
- 详细说明见 [docs/11-Multisim仿真后端使用手册.md](../docs/11-Multisim仿真后端使用手册.md)。

## Proteus：proteus

Proteus 后端通过 `vendor/` 下的 `proteus_automatic_api` 直接生成 `.pdsprj` 工程，再启动 PDS 运行仿真和检查错误对话框。

```powershell
$env:PROTEUS_HOME = 'C:\Proteus 8 Professional'
$py = '$env:USERPROFILE\Desktop\works\eda\.venv-proteus\Scripts\python.exe'
& $py .\sim_backend\proteus\scripts\build_full.py
```

目录内容：

- `vendor/`：`proteus_automatic_api`、`device_library`、`proteus_native` 等运行库。
- `scripts/build_full.py`：双方向四相位交通灯整机生成器，输出到 `scripts/build/traffic_spaced.pdsprj`。
- `scripts/build_main4.py`：主干道单方向三状态验证生成器。
- `scripts/traffic_err.py`：启动 Proteus 运行仿真并捕获错误对话框。
- `scripts/paper.py`：设置图纸尺寸。
- `samples/`：空白模板工程 `Rescap.pdsprj` 与参考成品 `traffic_spaced.pdsprj`。
- `templates/`：无标题栏模板 `111.DTF`、`simism123.DTF`。
- `PROTEUS_AI_GUIDE.md`：原始实操手册全文。

脚本默认从环境变量 `PROTEUS_HOME` 读取 Proteus 安装目录，未设置时使用 `C:\Proteus 8 Professional`。仿真前须确保 `DATA\LIBRARY` 器件库路径有效，`device_library.LIBRARY_ROOT` 已指向该目录。

必守规则：一个引脚只能接一个端子；先 `add` 器件再 `add_terminal`；`74LS160`、`74LS192` 的 `MR`/`PL`/`LOAD` 低有效；低有效信号合并使用与门；LED 必须串 330Ω；不要用组合逻辑窄脉冲作时钟；`74LS192` 上电初态用全 1 检测自举；555 模拟定时改用 `CLOCK` 器件。详细说明见 [docs/12-Proteus仿真后端使用手册.md](../docs/12-Proteus仿真后端使用手册.md)。