import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO))

from src.explain.explain import explain


def comp(ref, type_name, pins, pin_details):
    return {
        "ref": ref,
        "type": type_name,
        "value": "",
        "pins": pins,
        "pin_details": pin_details,
    }


def pin(num, name, net):
    return {"num": num, "name": name, "net": net}


class ExplainTest(unittest.TestCase):
    def test_opamp_uses_pin_names_not_fixed_net_names(self):
        components = [
            comp(
                "U2",
                "OPAMP",
                ["$N1", "$N2", "$N4", "$N3", "$N5"],
                [
                    pin("3", "IN+", "$N1"),
                    pin("2", "IN-", "$N2"),
                    pin("4", "V-", "$N5"),
                    pin("1", "OUT", "$N3"),
                    pin("8", "V+", "$N4"),
                ],
            ),
            comp("R5", "R", ["$N3", "$N2"], [pin("1", "1", "$N3"), pin("2", "2", "$N2")]),
            comp("R6", "R", ["$N2", "$N5"], [pin("1", "1", "$N2"), pin("2", "2", "$N5")]),
            comp("P1", "J", ["$N1", "$N5"], [pin("1", "1", "$N1"), pin("2", "2", "$N5")]),
        ]
        result, graph = explain(components)
        self.assertFalse(result["reject"])
        self.assertEqual(result["circuit"], "同相放大器")
        roles = {c["ref"]: c["role"] for c in result["components"]}
        self.assertEqual(roles["R5"], "反馈电阻")
        self.assertEqual(roles["R6"], "接地电阻")
        self.assertIn("comp:U2", {n["id"] for n in graph["nodes"]})
        self.assertIn("net:$N2", {n["id"] for n in graph["nodes"]})

    def _decoder_components(self, source_mode):
        pins = ["A", "B", "C", "G1", "G2A", "G2B", "Y0", "Y1", "Y2", "VCC", "GND"]
        nets = ["A", "B", "C", "G1", "G2A", "G2B", "Y0", "Y1", "Y2", "$5V", "$GND"]
        unit = comp("U3", "74HC138", nets, [pin(str(i + 1), p, n) for i, (p, n) in enumerate(zip(pins, nets))])
        if source_mode:
            return [
                unit,
                comp("R1", "R", ["Y0", "MID"], [pin("1", "1", "Y0"), pin("2", "2", "MID")]),
                comp("D1", "LED", ["MID", "$GND"], [pin("1", "A", "MID"), pin("2", "K", "$GND")]),
            ]
        return [
            unit,
            comp("R1", "R", ["$5V", "MID"], [pin("1", "1", "$5V"), pin("2", "2", "MID")]),
            comp("D1", "LED", ["MID", "Y0"], [pin("1", "A", "MID"), pin("2", "K", "Y0")]),
        ]

    def test_decoder_low_active_sink_reason(self):
        result, _ = explain(self._decoder_components(source_mode=False))
        self.assertFalse(result["reject"])
        d1 = next(c for c in result["components"] if c["ref"] == "D1")
        self.assertEqual(d1["reason"], "Y0 输出为低时点亮")

    def test_decoder_high_active_source_reason(self):
        result, _ = explain(self._decoder_components(source_mode=True))
        self.assertFalse(result["reject"])
        d1 = next(c for c in result["components"] if c["ref"] == "D1")
        self.assertEqual(d1["reason"], "Y0 输出为高时点亮")


if __name__ == "__main__":
    unittest.main(verbosity=2)