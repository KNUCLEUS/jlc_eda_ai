"""测试运行器（框架自检版）。

当前阶段只验证：
1. 三个用例目录、case.json、expected/*.json 是否齐全；
2. expected 的 schema 是否符合约定；
3. 拒答用例是否标记 reject=true。

接入真实解释器后，把 fake_explain() 换成 src/explain 的调用。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
EXPECTED = ROOT / "expected"

REQUIRED_CASE_FIELDS = {"id", "name", "type", "source"}
REQUIRED_COMPONENT_FIELDS = {"ref", "role", "reason"}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fake_explain(case: dict) -> dict:
    """占位解释器：直接返回人工标注，用于框架自检。"""
    return load_json(EXPECTED / f"{case['id']}.json")


def validate_case(case: dict) -> list[str]:
    errors = []
    missing = REQUIRED_CASE_FIELDS - case.keys()
    if missing:
        errors.append(f"case.json 缺少字段: {sorted(missing)}")
    if not (ROOT / ".." / ".." / "examples").exists():
        pass  # 示例目录允许后续补充
    return errors


def validate_expected(expected: dict) -> list[str]:
    errors = []
    if "reject" not in expected:
        errors.append("expected 缺少 reject 字段")
        return errors
    if expected["reject"]:
        if not expected.get("reason"):
            errors.append("拒答用例缺少 reason")
        return errors
    if not expected.get("modules"):
        errors.append("非拒答用例缺少 modules")
    comps = expected.get("components") or []
    if not comps:
        errors.append("非拒答用例缺少 components")
    for c in comps:
        miss = REQUIRED_COMPONENT_FIELDS - c.keys()
        if miss:
            errors.append(f"元件 {c.get('ref', '?')} 缺少字段: {sorted(miss)}")
    return errors


def main() -> int:
    case_dirs = sorted(p for p in CASES.iterdir() if p.is_dir())
    if len(case_dirs) < 3:
        print(f"[FAIL] 用例不足 3 个，当前 {len(case_dirs)} 个")
        return 1

    rows = []
    failed = 0
    reject_total = 0
    reject_ok = 0

    for d in case_dirs:
        case_file = d / "case.json"
        if not case_file.exists():
            print(f"[FAIL] {d.name}: 缺少 case.json")
            failed += 1
            continue
        case = load_json(case_file)
        errors = validate_case(case)

        exp_file = EXPECTED / f"{case.get('id', d.name)}.json"
        if not exp_file.exists():
            print(f"[FAIL] {case.get('id', d.name)}: 缺少 expected 文件")
            failed += 1
            continue
        expected = load_json(exp_file)
        errors += validate_expected(expected)

        result = fake_explain(case)

        if expected.get("reject"):
            reject_total += 1
            if result.get("reject") is True:
                reject_ok += 1
            else:
                errors.append("拒答用例未返回 reject=true")

        status = "PASS" if not errors else "FAIL"
        if errors:
            failed += 1
            for e in errors:
                print(f"  - {e}")

        rows.append((case.get("id", d.name), case.get("type", "-"), status))

    print()
    print(f"{'用例':32} {'类型':8} 结果")
    print("-" * 52)
    for cid, ctype, status in rows:
        print(f"{cid:32} {ctype:8} {status}")
    print("-" * 52)
    print(f"总结: {len(rows) - failed}/{len(rows)} PASS, 拒答 {reject_ok}/{reject_total}")

    if failed:
        return 1
    print("框架自检通过。下一步：接入 src/parser -> src/graph -> src/explain。")
    return 0


if __name__ == "__main__":
    sys.exit(main())