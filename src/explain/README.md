# explain 解释层

职责：基于图结构与知识库生成解释，并在无依据时拒答。

## 待实现

- [ ] 解释 schema（角色/依据/信号流向/置信度）；
- [ ] RAG 检索 `data/datasheets` 与 `data/topologies`；
- [ ] 拒答规则与阈值；
- [ ] 批量跑测接口（供 `tests/run_tests.py` 调用）。

## 拒答输出示例

```json
{ "reject": true, "reason": "缺少运放供电与反馈网络，无法确认拓扑" }
```