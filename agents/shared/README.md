# shared — 与软件无关的底层规则

本目录只放能跨 NI Multisim、嘉立创 EDA、Proteus、CircuitJS 复用的原则。软件特有规则不写这里，避免污染通用层。

- [`AGENT.md`](AGENT.md)：角色、任务输入输出、状态机、读写/验收/复盘总协议。
- [`rules/reading-writing-contract.md`](rules/reading-writing-contract.md)：`SH-RW-xx`，原件只读、副本写入、双向引用、资源唯一、重读。
- [`rules/evidence-and-acceptance.md`](rules/evidence-and-acceptance.md)：`SH-EV-xx`，L0–L3 证据不互相替代。
- [`rules/learning-loop.md`](rules/learning-loop.md)：`SH-LR-xx`，失败如何入账、规则如何升级。
- [`templates/rule-template.md`](templates/rule-template.md)、[`templates/lesson-template.md`](templates/lesson-template.md)：新增规则/经验的固定格式。
- [`scripts/artifact_manifest.py`](scripts/artifact_manifest.py)：为交付目录生成或核对 SHA-256 manifest。

## 共用规则摘录

1. 先读、再写、写完重读。
2. 原始基线不可覆盖；失败候选不占交付名。
3. 坐标不是连接；语义对象和双向关系才是。
4. `problems=0` 只是 L1；原生操作是 L3，必须明示有没有做。
5. 新经验至少产出一条可检查的规则或脚本，否则只是记录。
