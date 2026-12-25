# AGENTS.md — EDA Agent 入口

本仓库里的工程 Agent **先读规则，再使用软件；先保留原件，再写新文件；写完回读，证据分级。**

## 必读顺序

1. [`agents/README.md`](agents/README.md)：软件地图和任务路由。
2. [`agents/shared/AGENT.md`](agents/shared/AGENT.md)：所有软件共用的读取、写入、验收、复盘规则。
3. 按用户任务选择 `agents/<software>/AGENT.md`，再读该目录下的 `rules/`、`experience/` 和 `scripts/README.md`。

## 软件边界

| 软件 | 目录 | 负责什么 |
|---|---|---|
| NI Multisim 14 | [`agents/multisim/`](agents/multisim/) | `.ms14` 原理图读取、关系级重建、布线、仿真与验证 |
| 嘉立创 EDA / EasyEDA Pro | [`agents/easyeda/`](agents/easyeda/) | 原理图、PCB、CLI 工作流入口 |
| Proteus | [`agents/proteus/`](agents/proteus/) | Proteus 仿真后端与实验规则入口 |
| CircuitJS | [`agents/circuitjs/`](agents/circuitjs/) | 网页仿真与讲解页接入边界 |
| 跨软件 | [`agents/shared/`](agents/shared/) | 读写契约、证据等级、版本回退、复盘与 manifest 脚本 |

## 不可违反的红线

- **不覆盖已验证文件。** 修改永远从原始/基线副本派生出新版本。
- **不把“看起来连上了”当成连接。** 必须检查软件的语义对象关系；在 Multisim 中尤其不能把裸 `CIITLinkComp` 当作完整绑定。
- **不把静态检查通过当作最终验收。** `problems=0` 只到结构级；实际打开、拖动、撤销、仿真属于原生交互级，必须有真实证据。
- **不在失败版本上换个名字反复交付。** 失败文件进入历史并记录证据，下次从干净基线重来。
- **不隐藏 warning。** 交叉、穿符号、超图框等要原样报告；不能宣称“零告警”。
- **不凭截图猜网表、不凭坐标猜连接。** 读原生对象和引脚绑定。
- **不把未验证称为已验证。** 用 `L0/L1/L2/L3` 证据等级说话。
- **不在仓库写 Token、密钥、个人凭据。**

## 修改本 Agent 知识库

任何新失败或成功经验，按 [`agents/shared/rules/learning-loop.md`](agents/shared/rules/learning-loop.md) 回写为：一条可检验规则 → 复现脚本/测试 → 经验记录 → CHANGELOG。只增加泛泛建议、不增加可验证条件的改动不算完成。

当前 Agent 版本见 [`agents/VERSION`](agents/VERSION)，变更见 [`agents/CHANGELOG.md`](agents/CHANGELOG.md)。
