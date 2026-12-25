# Agent 知识库变更记录

## 1.1.0 — 2026-12-25

- **纠正优先级：`jlccli` / 嘉立创 EDA 原理图与 PCB 是项目主线交付；CircuitJS、Multisim、Proteus 全部只是辅助仿真验证。**
- 根 `AGENTS.md`、`agents/README.md`、根 README、`easyeda/AGENT.md` 与 `multisim/AGENT.md` 同步声明主线优先；Multisim 的详细复盘不等于主线。
- 新增 `agents/easyeda/AGENT.md`：主线的读取、jlccli 原生写入、回读网表/DRC、仿真如何只作约束与证据。
- 这是定位/路由的文档变更，不改变已验证 `.ms14` 黄金样例的字节或它的 L3 结论；辅助脚本仍可独立使用。

## 1.0.0 — 2026-12-25

首个可复用版本，来自自动售卖机 Multisim `.ms14` 的完整重建复盘。

- 按软件建立 `multisim` / `easyeda` / `proteus` / `circuitjs` 目录；跨软件规则移到 `shared`。
- 固化读前写后、证据分级 L0–L3、原件不可变、失败入历史、学习闭环。
- 公开成功路径：`MultisimForge builder.wire_all + router.route_all(CROSS_COST=600)`，而不是裸 `msedit.add_wire`。
- 记录对象关系不变量：引脚锚点、网络节点、连接件、T 接点 owner/member、每网一个网络文字对象、导线 GUID/NetModifier。
- 收入可运行脚本：整板关系重建、关系审计、结构检查、仿真时间设置、交付 manifest。
- 收入回归样例：`重建_07_层关系重建.ms14`（161 线 / 58 T / 181 交叉，`problems=0, nets=43`，用户原生验收通过）。
