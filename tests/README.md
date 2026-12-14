# 测试说明

## 运行

```powershell
python tests/run_tests.py
```

## 用例结构

```
tests/
├─ cases/<id>/case.json      # 输入与元信息
├─ expected/<id>.json        # 人工标注标准答案
└─ run_tests.py              # 运行器（当前为框架自检）
```

## 三个用例

1. `01-non-inverting-amp`：模电同相放大器；
2. `02-74hc138-decoder`：数电译码器 + LED；
3. `03-unmatched-reject`：残缺电路，必须拒答。

## 说明

当前 `run_tests.py` 使用 `fake_explain()` 返回人工标注，用于验证：
用例完整性、schema 正确性、拒答用例存在。接入真实解释器后，把 `fake_explain()` 替换为 `src/explain` 的调用即可。