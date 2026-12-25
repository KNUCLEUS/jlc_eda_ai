#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression/acceptance fixture for the user-confirmed 重建_07 example.

Run: python agents/multisim/tests/test_golden_vending.py
Needs no pytest. It re-decodes both golden files fresh from disk and asserts
L1/L2 facts which are known for these exact artifact hashes.  It does NOT and
cannot replace native L3 validation of any new/modified file.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]            # repo root (or overlay root)
MULTISIM = HERE.parents[1]
sys.path.insert(0, str(MULTISIM / "scripts"))
try:
    from audit_multisim import audit
except ModuleNotFoundError as exc:
    sys.stderr.write("Cannot import multisimforge. Run from repository with sim_backend/multisimforge, "
                     "or set PYTHONPATH/MULTISIMFORGE_PATH.\n%s\n" % exc)
    raise


def main():
    ex = MULTISIM / "examples" / "vending-machine"
    p07 = ex / "重建_07_层关系重建.ms14"
    p06 = ex / "重建_06_参考成功.ms14"
    p01 = ex / "重建_01_布局.ms14"
    for p in (p07, p06, p01):
        assert p.is_file(), p
    d07 = audit(str(p07))
    d06 = audit(str(p06))
    c = d07["counts"]
    assert d07["l2_ok"], d07["errors"]
    assert c["anchor_total"] == 146
    assert c["junction_owner_total"] == 58
    assert c["junction_degree"] == {3: 56, 4: 2}
    assert c["junction_member_total"] == 176
    assert c["wire_total"] == 161
    assert c["network_text_objects"] == 43
    assert c["wire_node_count"] == 43
    assert c["node_Ports_entries"] == 146
    assert c["other_nodes_with_ports"] == 16 and c["other_node_Ports_entries"] == 16
    assert d07["l1"]["problems"] == 0 and d07["l1"]["warnings"] == 1
    assert d07["l1"]["crossings"] == 181 and d07["l1"]["nets"] == 43
    assert d06["l2_ok"], d06["errors"]
    assert d06["counts"]["wire_total"] == 162
    assert d06["counts"]["junction_owner_total"] == 59
    assert d06["l1"]["problems"] == 0 and d06["l1"]["warnings"] == 2
    assert d06["l1"]["crossings"] == 203
    assert d07["net_members"] == d06["net_members"], "43 network pin sets must match reference"
    # Hash guards mean editing the fixture forces an explicit review/update, not silent pass.
    assert hashlib.sha256(p07.read_bytes()).hexdigest() == "40a7e4628131999310eda7750a10c43b781bbf61a572e6acac609af8b42d15ab"
    assert hashlib.sha256(p06.read_bytes()).hexdigest() == "2c211ba2a47e0d7cd3b22c09f483873f1c0a1026db2f0be8fefa02bf73dc22ee"
    print("PASS golden_vending: 07 L2+hashes, 06 reference, 43/43 net membership; L3 remains a human/native gate")


if __name__ == "__main__":
    main()
