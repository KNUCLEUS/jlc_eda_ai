from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO))

from src.parser.parser import parse_netlist
from src.explain.explain import explain

CASES = ROOT / "cases"
EXPECTED = ROOT / "expected"

REQUIRED_CASE_FIELDS = {"id", "name", "type", "source"}
REQUIRED_COMPONENT_FIELDS = {"ref", "role", "reason"}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_case(case: dict) -> list[str]:
    errors = []
    missing = REQUIRED_CASE_FIELDS - case.keys()
    if missing:
        errors.append(f"case.json 缺少字段: {sorted(missing)}")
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


def run_case(case: dict) -> tuple[dict, list[str]]:
    netlist = parse_netlist(REPO / case["source"])
    result, graph = explain(netlist["components"])
    errors = []
    if not netlist["components"]:
        errors.append("解析结果为空")
    if not graph["nets"]:
        errors.append("图结构没有网络")
    if result.get("reject") and not result.get("reason"):
        errors.append("拒答缺少 reason")
    return result, errors


def compare_result(expected: dict, result: dict) -> list[str]:
    errors = []
    if expected.get("reject"):
        if result.get("reject") is not True:
            errors.append("期望拒答，但实际未拒答")
        elif expected.get("reason") and result.get("reason") != expected["reason"]:
            errors.append(f"拒答原因不一致: 期望 {expected['reason']} 实际 {result.get('reason')}")
        return errors
    if result.get("reject") is True:
        errors.append(f"期望正常解释，但实际拒答: {result.get('reason')}")
        return errors
    if expected.get("circuit") != result.get("circuit"):
        errors.append(f"电路识别不一致: 期望 {expected.get('circuit')} 实际 {result.get('circuit')}")
    exp_mods = [m["name"] for m in expected.get("modules", [])]
    got_mods = [m["name"] for m in result.get("modules", [])]
    if exp_mods != got_mods:
        errors.append(f"模块不一致: 期望 {exp_mods} 实际 {got_mods}")
    exp_comps = {c["ref"]: c for c in expected.get("components", [])}
    got_comps = {c["ref"]: c for c in result.get("components", [])}
    exp_roles = {ref: c["role"] for ref, c in exp_comps.items()}
    got_roles = {ref: c["role"] for ref, c in got_comps.items()}
    if exp_roles != got_roles:
        errors.append(f"元件角色不一致: 期望 {exp_roles} 实际 {got_roles}")
    for ref, exp in exp_comps.items():
        got = got_comps.get(ref)
        if got is None:
            continue
        if not str(got.get("reason") or "").strip():
            errors.append(f"元件 {ref} 缺少 reason")
        elif exp.get("reason") and got.get("reason") != exp["reason"]:
            errors.append(f"元件 {ref} 依据不一致: 期望 {exp['reason']} 实际 {got.get('reason')}")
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

        result, runtime_errors = run_case(case)
        errors += runtime_errors
        errors += compare_result(expected, result)

        if expected.get("reject"):
            reject_total += 1
            if result.get("reject") is True:
                reject_ok += 1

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
    print("真实解析、建图与解释流程通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
