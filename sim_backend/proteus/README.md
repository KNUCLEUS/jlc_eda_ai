# Proteus 仿真后端

本目录是 `works/eda` 中 Proteus 自动生成工具的工程内副本，用于数字与混合电路仿真。

## 路径约定

- `PROTEUS_HOME` 环境变量指向 Proteus 安装目录，默认 `C:\Proteus 8 Professional`。
- 器件库：`%PROTEUS_HOME%\DATA\LIBRARY`。
- 空白模板：`samples\Rescap.pdsprj`，对应安装目录的 `DATA\SAMPLES\Graph Based Simulation\Rescap.pdsprj`。
- 无标题栏模板：`templates\111.DTF`、`templates\simism123.DTF`。
- 运行库：`vendor\`，通过 `sys.path` 引入，无需安装为系统包。
- 专用 Python：`$env:USERPROFILE\Desktop\works\eda\.venv-proteus\Scripts\python.exe`。

## 运行

```powershell
$env:PROTEUS_HOME = 'C:\Proteus 8 Professional'
$py = '$env:USERPROFILE\Desktop\works\eda\.venv-proteus\Scripts\python.exe'
& $py .\sim_backend\proteus\scripts\build_full.py
& $py .\sim_backend\proteus\scripts\traffic_err.py .\sim_backend\proteus\scripts\build\traffic_spaced.pdsprj .\sim_backend\proteus\scripts\build\traffic_err.png
```

生成器与检查脚本都已改为相对本目录查找 `vendor`，输出写入 `scripts\build\`，不再写入原始 `works\eda` 目录。

## 文件说明

| 文件 | 说明 |
|---|---|
| `PROTEUS_AI_GUIDE.md` | 原始实操手册，包含 API、引脚表、报错速查、布局约束和交付清单 |
| `vendor/*.py` | `proteus_automatic_api` 与底层器件库、工程编解码、原生窗口控制 |
| `scripts/build_full.py` | 双方向四相位交通灯整机生成器 |
| `scripts/build_main4.py` | 主干道单方向三状态验证生成器 |
| `scripts/traffic_err.py` | 运行仿真并捕获 Proteus 错误对话框 |
| `scripts/paper.py` | 设置并保存图纸大小 |
| `samples/Rescap.pdsprj` | 空白模板工程 |
| `samples/traffic_spaced.pdsprj` | 交通灯参考成品 |
| `templates/111.DTF`、`templates/simism123.DTF` | 无标题栏界面模板 |

## 关键约束

- 一个引脚只能贴一个端子；先 `add` 器件再 `add_terminal`。
- 位号唯一且合规，不能重复或过长。
- `74LS160` 的 `MR`、`LOAD` 低有效；`74LS192` 的 `PL` 低有效，`MR` 高有效。
- 低有效信号合并使用与门，不用或门。
- LED 必须串 330Ω 电阻。
- 不要用组合逻辑窄脉冲作时钟，改用 1Hz `CLOCK` 加 `ENP` 使能。
- `74LS192` 上电初态常为 1111，加全 1 检测自举，不要依赖 RC 清零。
- 555 模拟定时在本机不收敛，改用 `CLOCK` 器件。

完整规则见 `PROTEUS_AI_GUIDE.md` 和 `docs/12-Proteus仿真后端使用手册.md`。