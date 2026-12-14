# parser 解析层

职责：读取嘉立创EDA专业版工程（`.eprj3`）或导出网表，产出结构化 JSON。

## 待实现

- [ ] `.eprj3` 目录结构识别（工程、图页、符号、封装）；
- [ ] 网表解析（元件、引脚、网络）；
- [ ] 网络标号/电源标号提取；
- [ ] 输出 schema：`components[] / nets[] / pins[] / labels[]`。

## 输入输出约定

- 输入：`examples/netlists/*.net` 或工程路径；
- 输出：`build/parsed/<case>.json`（不修改源工程）。