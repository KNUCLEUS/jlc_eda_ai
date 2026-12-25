# CircuitJS（网页讲解 / 辅助仿真）Agent 入口

> 先读 `../shared/AGENT.md`。CircuitJS 是网页/本地静态资源中的教学仿真与讲解层，不是 `.ms14/.eprj3` 工程编辑器的替代品。
> **项目主线仍是 [`../easyeda/AGENT.md`](../easyeda/AGENT.md) 的 `jlccli` 原理图/PCB；CircuitJS 只作讲解与辅助验证。**

## 本仓库资源

- `templates/gate-template.html`：静态网页原理图讲解模板；`CIRCUIT` 对象中数据集中。
- `lib/circuitjs/`：本地 CircuitJS 资源。
- `docs/08`、`docs/09`：模板、仿真字段、数据模型边界。

## 读规则

1. 先读模板内 `CIRCUIT` 数据/相关文档，不凭截图猜网表。
2. 未配置 `CIRCUIT.sim` 时保持纯静态讲解，不自动打开需联网的仿真。
3. 需要本地服务时从仓库根 `py -3 -m http.server 8000` 再访问静态页；不要偷偷起替代生产服务。

## 写规则

1. 修改只发生在模板仿真数据/静态资源；不把别的 EDA 的二进制当源码改。
2. 修改后浏览器实际打开/运行，记录看到的现象；没有运行不冒称已验证。
3. 不声称做了交互式 Web 全流程图元联动（当前边界明确不做）。

## 经验

本项目已有静态网页模板与本地 CircuitJS 集成；它用于“讲解/按需查看仿真”，不是复杂电路原时代替布线的工具。新的网页仿真经验与脚本放本目录 `experience/`、`scripts/` 并写清版本；通用读写/验收规则引用 `../shared/`，不重复复制。
