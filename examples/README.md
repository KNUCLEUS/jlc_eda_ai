# 示例

- `netlists/`：供测试用例使用的示例网表；
- `.eprj3` 真实工程夹具放在 `tests/fixtures/eprj3/non-inverting-amp/`，可直接用 `py -3 -m src.cli parse tests\fixtures\eprj3\non-inverting-amp` 验证。

## 约定

- 网表使用简单文本格式：`位号 网络1 网络2 ...`；
- 每个网表首行以 `*` 注释说明电路名。