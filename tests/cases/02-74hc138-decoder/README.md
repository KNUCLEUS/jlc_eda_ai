# 用例 02：74HC138 译码器 + LED

- 类型：数字电路
- 输入：`examples/netlists/74hc138-decoder.net`
- 标注：`tests/expected/02-74hc138-decoder.json`

## 考察点

- 识别 74HC138 及 A/B/C、G1/G2A/G2B 使能脚；
- 识别 R1~R3 为 LED 限流电阻；
- 识别 D1~D3 为输出指示；
- 说明低有效输出。

## 预期

`reject=false`，模块“译码”和“LED 指示”被正确识别。