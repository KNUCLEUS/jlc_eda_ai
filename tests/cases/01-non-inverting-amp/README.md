# 用例 01：同相放大器

- 类型：模拟电路
- 输入：`examples/netlists/non-inverting-amp.net`
- 标注：`tests/expected/01-non-inverting-amp.json`

## 考察点

- 识别运放 U1 及其供电脚；
- 识别 R1 为反馈电阻（决定增益）；
- 识别 R2 为接地电阻（与 R1 组成反馈网络）；
- 识别 VCC/GND。

## 预期

`reject=false`，元件角色与标注一致，准确率计入 A1/A2。