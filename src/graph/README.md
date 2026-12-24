# graph 映射层

职责：把扁平网表转成“图元—引脚—网络”图结构。

## 当前实现

- [x] 建图：component / net 节点与边；
- [x] 节点 ID 使用 `comp:<ref>` 与 `net:<net>` 前缀，避免与网络名冲突；
- [x] 电源网络识别（VCC/GND/+5V/+3V3/VDD/VSS/AGND/DGND）；
- [x] 按网络查元件、按位号查器件、查找两网络之间的电阻。

## 后续规划

- [ ] 邻域查询（BFS 支路）；
- [ ] 模块聚类（连通性 + 功能标签）；
- [ ] 输出 `graph.json`。

## 输出

- `build_graph()` 返回节点表、边表、`nets` 与 `power_nets`，供解释层与 CLI 使用。