"""`.eprj3` 解析回归测试（使用真实工程夹具）。

夹具：tests/fixtures/eprj3/non-inverting-amp/（嘉立创EDA 专业版导出的同相放大器，
符号库已内嵌在 P1.esch2 里，.eprj3 只是文件夹索引）。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO))

from src.graph.graph import build_graph  # noqa: E402
from src.parser.eprj3 import parse_eprj3  # noqa: E402

FIXTURE = ROOT / "fixtures" / "eprj3" / "non-inverting-amp"


class Eprj3ParserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = parse_eprj3(FIXTURE)
        cls.by_ref = {c["ref"]: c for c in cls.data["components"]}

    def test_project_meta(self):
        self.assertEqual(self.data["format"], "eprj3")
        self.assertEqual(self.data["name"], "non-inverting-amp")
        self.assertEqual(self.data["stats"]["sheets"], 1)

    def test_components_found(self):
        refs = set(self.by_ref)
        self.assertTrue({"U1", "R1", "R2"}.issubset(refs))
        # 图框/标题栏不能算器件
        self.assertFalse(any(r.startswith("Drawing-") for r in refs))
        self.assertEqual(self.by_ref["U1"]["type"], "OPAMP")
        self.assertEqual(self.by_ref["R1"]["type"], "R")
        self.assertEqual(self.by_ref["R2"]["type"], "R")

    def test_nets_found(self):
        for net in ("IN+", "IN-", "OUT", "VCC", "GND"):
            self.assertIn(net, self.data["nets"])

    def test_opamp_pin_nets(self):
        u1 = self.by_ref["U1"]
        got = {pd["name"]: pd["net"] for pd in u1["pin_details"]}
        self.assertEqual(got.get("IN+"), "IN+")
        self.assertEqual(got.get("IN-"), "IN-")
        self.assertEqual(got.get("OUT"), "OUT")
        self.assertEqual(got.get("VCC"), "VCC")
        self.assertEqual(got.get("GND"), "GND")

    def test_feedback_network(self):
        def nets_of(ref):
            return {pd["net"] for pd in self.by_ref[ref]["pin_details"]}

        self.assertEqual(nets_of("R1"), {"OUT", "IN-"})  # 反馈电阻
        self.assertEqual(nets_of("R2"), {"IN-", "GND"})  # 接地电阻

    def test_graph_can_be_built(self):
        graph = build_graph(self.data["components"])
        self.assertIn("OUT", graph["nets"])
        self.assertIn("GND", graph["power_nets"])
        self.assertTrue(graph["edges"])

    def test_no_duplicate_component_uid(self):
        uids = [c.get("uid") for c in self.data["components"]]
        self.assertEqual(len(uids), len(set(uids)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
