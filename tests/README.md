# 测试说明

## 运行

```powershell
py -3 tests\run_tests.py
py -3 tests\test_eprj3.py
py -3 tests\test_explain.py
```

## 目录结构

```
tests/
├─ cases/<id>/case.json        # 示例网表用例输入与元信息
├─ expected/<id>.json          # 人工标注标准答案
├─ fixtures/eprj3/             # 真实 .eprj3 工程夹具
├─ run_tests.py                # 示例网表解析 → 建图 → 解释 → 对比标注
├─ test_eprj3.py               # .eprj3 解析、T 接、多部件聚合、建图测试
└─ test_explain.py             # 引脚名识别与 74HC138 两种 LED 接法测试
```

## 三个示例用例

1. `01-non-inverting-amp`：模电同相放大器；
2. `02-74hc138-decoder`：数电译码器 + LED；
3. `03-unmatched-reject`：残缺电路，必须拒答。

## 说明

`run_tests.py` 真实调用 `src/parser/parser.py`、`src/graph/graph.py`、`src/explain/explain.py`，逐项比对模块、元件角色、判断依据和拒答原因，不再使用模拟解释函数。