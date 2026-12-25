# Multisim 经验目录

- [`case-study.md`](case-study.md)：自动售卖机重建的完整时间线、错误假设、因果链、最终数字。
- [`failure-ledger.md`](failure-ledger.md)：失败版本/禁用路线与具体证据（FL-M002/004/005/007）。
- 成功路径已落成可运行脚本；本目录不重复存旧失败脚本，避免被误当模板。

**给下一次任务的一句话**：先用 `audit_multisim.py` 看对象关系是否真的长齐；不要用“我换了新A*/Dijkstra、交叉数降了、problems=0”说服自己绕过 `Builder.wire_all` 的语义写入层。
