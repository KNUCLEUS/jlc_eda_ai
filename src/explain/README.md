# explain 解释层

职责：基于图结构与引脚连接关系生成解释，无依据时拒答。

## 当前实现

- [x] 解释字段：`circuit`、`modules`、`components[].role/reason`、`reject/reason`；
- [x] 使用 `pin_details[].name` 识别引脚，不依赖固定网络名；
- [x] 同相放大器与 74HC138 驱动 LED 规则解释；
- [x] 74HC138 支持低电平灌电流和高电平拉电流两种 LED 接法；
- [x] 缺供电、缺反馈、缺输出回路时拒答。

## 后续规划

- [ ] 检索 `data/datasheets`（RAG）；
- [ ] 接入模型生成与置信度；
- [ ] 扩充更多拓扑模板。

## 拒答输出示例

```json
{ "reject": true, "reason": "缺少运放供电与反馈网络，且输入网络未闭合，无法匹配任何已知拓扑，请人工检查。" }
```