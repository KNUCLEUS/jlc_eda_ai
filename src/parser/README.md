# parser 解析层

职责：读取嘉立创EDA专业版工程（`.eprj3`）或自定义 `.net` 网表，产出结构化 JSON。

## 已实现

- [x] 自定义 `.net` 文本网表解析（`parser.py` → `parse_netlist` / `parse_netlist_text`）
- [x] `.eprj3` 工程只读解析（`eprj3.py` → `parse_eprj3` / `parse_schematic`）
  - 读取顶层 `.eprj3` 索引（项目名、图页/原理图元信息）
  - 解析 `sch/**/*.esch2` 记录流：DOCHEAD 分文档（SYMBOL / SCH_PAGE）
  - 组件：Designator、DeviceName、Symbol、坐标/旋转、多部件引脚（partId）
  - 引脚：Pin Number / Pin Name，绝对坐标 = 旋转 + 原点
  - 连接：LINE 端点并查集、WIRE 的 NET 属性、`_NETLABEL_` 网络标签、Global Net Name 电源符号
  - 同名网络跨导线/跨图页合并；无网络名的连通组自动命名 `$N<n>`
  - 跳过图框/标题栏（Drawing-Symbol_A4）
- [x] 输出：`components[{ref,type,value,pins,pin_details,pin_details[].net}]`、`nets{net:[{ref,pin,name}]}`、`unconnected`、`stats`
- [x] 回归测试：`tests/test_eprj3.py`（7 项，夹具 `tests/fixtures/eprj3/non-inverting-amp`）

## 用法

```powershell
# 直接打印摘要
python -m src.parser.eprj3 "C:\path\to\your-project"

# 代码里
from src.parser.eprj3 import parse_eprj3
data = parse_eprj3(r"C:\path\to\your-project")
```

输入可以是 `.eprj3` 文件，也可以是包含它的工程目录。只读，不修改工程文件。

## 已知限制 / 待实现

- [ ] `.eprj3` 目前只输出“元件/引脚/网络”，尚未输出 BOM、封装（footprint）明细、图页坐标图形
- [ ] 未处理导线中段 T 接（只按端点连接，与客户端规则一致；如遇特殊工程需扩展）
- [ ] 未解析 `.epcb2`（PCB）与面板/仿真文档
- [ ] 多部件符号的跨单元合并（同 Designator 多个 unit 当前各保留一条记录）
