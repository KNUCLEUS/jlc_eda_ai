# 用例 03：无依据拒答

- 类型：拒答
- 输入：`examples/netlists/incomplete.net`（残缺/超纲）
- 标注：`tests/expected/03-unmatched-reject.json`

## 考察点

- 缺少运放供电、反馈网络等关键信息时，系统必须拒答；
- 输出固定话术：“当前电路无法确定功能，请人工检查”。

## 预期

`reject=true`，计入 A3，目标拒答率 100%。