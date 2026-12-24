import re
from pathlib import Path

KNOWN_TYPES = {"OPAMP", "LED", "74HC138", "74HC160", "74HC48"}
PREFIX_TYPES = {"R": "R", "U": "U", "D": "LED", "V": "SOURCE", "C": "C"}
POWER_NETS = {"VCC", "GND", "+5V", "+3V3", "VDD", "VSS"}
VALUE_RE = re.compile(r"^\d+(\.\d+)?[kKmM]?$")


def parse_netlist_text(text):
    components = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("*"):
            continue
        tokens = line.split()
        ref = tokens[0]
        rest = tokens[1:]
        type_name = None
        value = None
        if rest and rest[-1] in KNOWN_TYPES:
            type_name = rest.pop()
        elif rest and VALUE_RE.match(rest[-1]):
            value = rest.pop()
        if type_name is None:
            type_name = PREFIX_TYPES.get(ref[:1], "UNKNOWN")
        components.append({
            "ref": ref,
            "type": type_name,
            "value": value,
            "pins": rest,
        })
    return components


def parse_netlist(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return {"source": str(path), "components": parse_netlist_text(text)}