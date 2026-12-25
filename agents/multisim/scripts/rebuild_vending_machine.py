# -*- coding: utf-8 -*-
"""Full relationship rebuild on the clean layout.

Learned from the working 重建_06_AI重布.ms14: do not use the simplified
msedit wire writer, because it only makes a geometric wire.  Here the bundled
builder's own wire_all() creates real pin anchors, live pin-tree junctions,
network nodes and one linked net-name per net.
"""
import sys, os, json, math, time, argparse
from collections import defaultdict
from pathlib import Path

# In the repository this is <repo>/sim_backend/multisimforge.  A caller can
# also set PYTHONPATH or MULTISIMFORGE_PATH when running from an unpacked bundle.
_repo = Path(__file__).resolve().parents[3]
for _p in (_repo / "sim_backend" / "multisimforge", os.environ.get("MULTISIMFORGE_PATH", "")):
    if _p and Path(_p).is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import xml.etree.ElementTree as ET
from multisimforge import xmlio
from multisimforge.check import Circuit, symbol_bbox
from multisimforge.builder import pin_info, Builder
from multisimforge.parts import identity, Library
from multisimforge import router

_examples = Path(__file__).resolve().parent.parent / "examples" / "vending-machine"
_ap = argparse.ArgumentParser(description="Rebuild the vending-machine Multisim wiring with full native relationships")
_ap.add_argument("--layout", default=os.environ.get("VSRC", str(_examples / "重建_01_布局.ms14")),
                 help="zero-wire clean layout .ms14")
_ap.add_argument("--output", default=os.environ.get("VOUT", "rebuild_vending_output.ms14"))
_ap.add_argument("--report", default=os.environ.get("VREPORT"), help="route report JSON (default: beside output)")
_ap.add_argument("--cross-cost", type=float, default=float(os.environ.get("VCROSSCOST", "600")))
_args = _ap.parse_args()
SRC = str(Path(_args.layout).resolve())
OUT = str(Path(_args.output).resolve())
REPORT = str(Path(_args.report).resolve()) if _args.report else os.path.splitext(OUT)[0] + "_route_report.json"
router.CROSS_COST = _args.cross_cost


class _Workbook:
    """Minimal parsed view of an existing .ms14 (read helpers only; no msedit dependency)."""
    def __init__(self, path):
        self.root = xmlio.load(path)
        self.lib = Library()
        self.diag = next(el for el in self.root.iter() if el.get("PageWidth") and el.get("PageHeight"))
        self.objects = self.diag.find("Components/CODComposite/Objects")
        self.refs = self.diag.find("Components/CODComposite/ReferencedComponents")
        self.elements = self.diag.find("Elements")
        self.circuit_item = next(it for it in self.elements if it.get("Class") == "CiCircuit")
        self.circuit = self.circuit_item.find("CiCircuit")
        mx = 0
        for el in self.root.iter():
            for k in ("ID", "CiID"):
                v = el.get(k)
                if v and v.isdigit(): mx = max(mx, int(v))
        self.next_id = mx + 1000

    def move_symbol(self, sym_item, dx, dy):
        ch = sym_item[0]
        if sym_item.get("Class") == "CIITSymbolComp":
            ch.set("Transformer-M20", str(float(ch.get("Transformer-M20", "0")) + dx))
            ch.set("Transformer-M21", str(float(ch.get("Transformer-M21", "0")) + dy))
        else:
            for el in sym_item.iter():
                if el.get("Transformer-M20") is not None:
                    el.set("Transformer-M20", str(float(el.get("Transformer-M20")) + dx))
                if el.get("Transformer-M21") is not None:
                    el.set("Transformer-M21", str(float(el.get("Transformer-M21")) + dy))

    def save(self, path):
        xmlio.save(self.root, path, compress=str(path).lower().endswith(".ms14"))


doc = _Workbook(SRC)
c = Circuit(doc.root)


def sym_pins(cid, sym):
    out = {}
    if sym.get("Class") == "CIITSymbolComp":
        s = sym[0]
        tx, ty = float(s.get("Transformer-M20", "0")), float(s.get("Transformer-M21", "0"))
        for pid, geo in pin_info(sym).items():
            port = c.ports.get(pid)
            if port is None: continue
            pname = xmlio.unasc(port[0].get("LocalName"))
            out[pname] = {"x": tx + geo["x"], "y": ty + geo["y"], "port": pid,
                          "conn": geo["connector"], "dir": geo["direction"]}
        return out
    bb = symbol_bbox(sym)
    for sub in sym.iter("Item"):
        if sub.get("Class") != "CIITPinSymbolComp" or not len(sub): continue
        s = sub[0]; pid = s.get("PortID")
        if not pid or pid not in c.ports: continue
        conn = s.find("Objects/Item[@Class='CIITPinConnectorComp']")
        if conn is None: continue
        cc = conn[0]
        x = float(s.get("Transformer-M20")) + float(cc.get("ptCenterX"))
        y = float(s.get("Transformer-M21")) + float(cc.get("ptCenterY"))
        pname = xmlio.unasc(c.ports[pid][0].get("LocalName"))
        bx0, by0, bx1, by1 = bb
        if abs(x - bx0) < .1: d = (-1, 0)
        elif abs(x - bx1) < .1: d = (1, 0)
        elif abs(y - by0) < .1: d = (0, -1)
        elif abs(y - by1) < .1: d = (0, 1)
        else: raise AssertionError((cid, pname))
        out[pname] = {"x": x, "y": y, "port": pid, "conn": conn.get("ID"), "dir": d}
    return out


syms = {}
for it in doc.objects:
    if it.get("Class") in ("CIITSymbolComp", "CIITAnimationSymbolComp"):
        cid = it[0].get("CiComponent")
        if cid in c.comps: syms[cid] = it
label_to_cid = {}
vcc_cids, gnd_cids = [], []
for cid in c.comps:
    idt = identity(c.comps[cid][0])
    if idt[0] == "VCC" and idt[2] != "ground": vcc_cids.append(cid)
    elif idt[2] == "ground": gnd_cids.append(cid)
    else: label_to_cid[c.comp_label(cid)] = cid
assert len(vcc_cids) == 6 and len(gnd_cids) == 8

# Small symbol-only grid snap used by the working candidate.
for cid in vcc_cids + gnd_cids:
    g0 = next(iter(sym_pins(cid, syms[cid]).values()))
    dx = round(g0["x"] / 9) * 9 - g0["x"]; dy = round(g0["y"] / 9) * 9 - g0["y"]
    if dx or dy: doc.move_symbol(syms[cid], dx, dy)

nets = {"VCC": [], "GND": []}
def assign(label, mp):
    cid = label_to_cid[label]
    for pin, net in mp.items():
        if net is not None: nets.setdefault(net, []).append((cid, pin))

assign("U1", {"A":"D0","B":"D1","C":"D2","D":"D3","CLR":"RETURN","DOWN":"VCC","QA":"Q0","QB":"Q1","QC":"Q2","QD":"Q3","UP":"COIN","~LOAD":"LOAD_B","~BO":None,"~CO":None})
assign("U2", {"A":"Q0","B":"Q1","C":"Q2","D":"Q3","GND":"GND","OA":"OA","OB":"OB","OC":"OC","OD":"OD","OE":"OE","OF":"OF","OG":"OG","VCC":"VCC","^BI^/RBO":"VCC","^LT":"VCC","^RBI":"VCC"})
assign("U3A", {"1A":"SEL2","1B":"SEL3","1Y":"P1"})
assign("U9A", {"1A":"P1","1B":"SEL4","1Y":"ANY_SEL"})
assign("U10A", {"1A":"ENOUGH","1B":"DISPENSE","1Y":"DISP_OR"})
assign("U15A", {"1A":"DISP_OR","1B":"BUY","1Y":"DISPENSE"})
assign("U4A", {"1A":"DISPENSE","1Y":"LOAD_B"})
assign("U7", {"A1":"Q0","A2":"Q1","A3":"Q2","A4":"Q3","B1":"SEL3","B2":"SEL2","B3":"ANY_SEL","B4":"ANY_SEL","C0":"GND","C4":"ENOUGH","SUM_1":"SUM0","SUM_2":"SUM1","SUM_3":"SUM2","SUM_4":"SUM3"})
assign("U17", {"1D":"SUM0","2D":"SUM1","3D":"SUM2","4D":"SUM3","5D":"GND","6D":"GND","7D":"GND","8D":"GND","~CLR":"VCC","CLK":"DISPENSE","1Q":"D0","2Q":"D1","3Q":"D2","4Q":"D3","5Q":None,"6Q":None,"7Q":None,"8Q":None})
segs="ABCDEFG"
assign("U8", {"A":"SEG_A","B":"SEG_B","C":"SEG_C","D":"SEG_D","E":"SEG_E","F":"SEG_F","G":"SEG_G","COM":"GND"})
assign("LED1", {"A":"LED_A","K":"GND"})
for i,r in enumerate(["R2","R3","R4","R5","R6","R7","R8"]): assign(r, {"1":"O"+segs[i],"2":"SEG_"+segs[i]})
assign("R9", {"1":"DISPENSE","2":"LED_A"})
assign("R1", {"1":"CLK_A","2":"CLK_TRIG"})
assign("C1", {"1":"VCC","2":"GND"}); assign("C2", {"1":"VCC","2":"GND"})
assign("S1", {"1":"GND","2":"COIN","3":"VCC","4":"COIN"})
assign("S5", {"1":"GND","2":"RETURN","3":"VCC","4":"RETURN"})
assign("S6", {"1":"GND","2":"BUY","3":"VCC","4":"BUY"})
assign("S7", {"1":"GND","2":"SEL2","3":"VCC"}); assign("S8", {"1":"GND","2":"SEL3","3":"VCC"}); assign("S9", {"1":"GND","2":"SEL4","3":"VCC"})
assign("J1", {"P1":"DISPENSE","P2":"GND"})
assign("XSC1", {"1":"LOAD_B","4":"GND","2":"DISPENSE","5":"GND","3":"CLK_TRIG","6":"GND"})
assign("U16", {"1":"CLK_A"})

pins = {}
for cid, sym in syms.items():
    sp = sym_pins(cid, sym)
    if cid in vcc_cids: nets["VCC"].append((cid, next(iter(sp))))
    elif cid in gnd_cids: nets["GND"].append((cid, next(iter(sp))))
    for p, geo in sp.items(): pins[(cid, p)] = geo
assigned = set(k for v in nets.values() for k in v)
assert len(assigned) == 146, len(assigned)
assert all(k in pins for k in assigned)
assert len(pins) == 152, len(pins)

# Unique symbol keys, including for the duplicate-power symbols.
def skey(cid):
    if cid in vcc_cids: return "wire:" + cid
    if cid in gnd_cids: return "wire:" + cid
    return c.comp_label(cid)

boxes = []
for cid, sym in syms.items():
    bb = symbol_bbox(sym)
    x0, y0, x1, y1 = bb
    boxes.append({"refdes": skey(cid), "owner": skey(cid), "x": x0, "y": y0, "width": x1-x0, "height": y1-y0})

connections = {}
for net, keys in nets.items():
    arr = []
    for key in keys:
        geo = pins[key]
        d = {"x": geo["x"], "y": geo["y"], "refdes": skey(key[0]), "direction": geo["dir"],
             "connector": geo["conn"], "symbol": syms[key[0]], "port": geo["port"],
             "key": key, "ground": key[0] in gnd_cids}
        arr.append(d)
    connections[net.lower()] = arr

# ---------------------------------------------------------------------------
# Full four-layer object relations: builder.Builder.wire_all is the known-good
# implementation from the other conversation.  Use it unbound on our existing
# parsed diagram rather than the simplified msedit writer.
# ---------------------------------------------------------------------------
ids = xmlio.IdAllocator(max(int(doc.next_id), 900_000_000))
w = object.__new__(Builder)
w.lib = doc.lib
w.root = doc.root
w.diagram = doc.diag
w.objects = doc.objects
w.refs = doc.refs
w.elements = doc.elements
w.circuit_item = doc.circuit_item
w.circuit = doc.circuit
w.ids = ids
w.nodes = {}
w.connections = connections
w.boxes = boxes
w.labels = []
w.wires = {}
w.route_failures = []
w.warnings = []
w.degraded = False

def node(net):
    if net not in w.nodes:
        item = w.lib.struct("node_named.xml")
        xmlio.remap([item], w.ids)
        it = item
        it.set("CiID", ids())
        ch = it[0]
        ch.set("LocalName", xmlio.asc(net))
        ch.set("Circuit", w.circuit_item.get("CiID"))
        xmlio.clear(ch.find("Ports"))
        w.nodes[net] = it
        # put new net objects before the circuit marker
        idx = list(w.elements).index(w.circuit_item)
        w.elements.insert(idx, it)
        w.circuit.find("Nodes").append(ET.Element("Item", {"CiID": it.get("CiID")}))
    return w.nodes[net]

w.node = node

# Detach all visible pins from old temporary power nodes; six NC stay empty.
old_nodes = [e for e in w.elements if e.get("Class") == "CiNode"]
for key, geo in pins.items():
    p = c.ports[geo["port"]]
    if p[0].find("Nodes") is None:
        ET.SubElement(p[0], "Nodes")
    xmlio.clear(p[0].find("Nodes"))
    for on in old_nodes:
        pl = on[0].find("Ports")
        if pl is not None:
            for x in list(pl):
                if x.get("CiID") == geo["port"]: pl.remove(x)
    if key in assigned:
        net = next(n for n, ks in nets.items() if key in ks).lower()
        nd = node(net)
        p[0].find("Nodes").append(ET.Element("Item", {"CiID": nd.get("CiID")}))
        nd[0].find("Ports").append(ET.Element("Item", {"CiID": geo["port"]}))

t0 = time.time()
try:
    w.wire_all(colors={}, net_names=True, explicit=None, wire_width=1, allow_fallback=False)
except Exception as exc:
    print("WIRE_ALL FAILED", type(exc).__name__, str(exc)[:2000], flush=True)
    raise
print("ROUTED nets", len(w.wires), "wires", sum(len(v) for v in w.wires.values()),
      "junction owners", sum(1 for o in w.objects if o.get("Class") == "CODPinComp"),
      "texts", sum(1 for o in w.objects if o.get("Class") == "CODNodeTextComp"),
      "failures", len(w.route_failures), "elapsed %.1f" % (time.time()-t0), flush=True)

# Make the large physical sheet fit the circuit, like the working rebuild.
doc.diag.set("PageWidth", "50"); doc.diag.set("PageHeight", "40")
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
os.makedirs(os.path.dirname(REPORT) or ".", exist_ok=True)
doc.save(OUT)
report = {"source": SRC, "output": OUT, "nets": {n: [ [skey(k[0]), k[1]] for k in ks] for n,ks in nets.items()},
          "wires": {n: [list(map(list,p)) for p in paths] for n,paths in w.wires.items()},
          "route_failures": w.route_failures, "cross_cost": router.CROSS_COST,
          "junction_owners": sum(1 for o in w.objects if o.get("Class") == "CODPinComp")}
with open(REPORT, "w", encoding="utf-8") as f: json.dump(report, f, ensure_ascii=False, indent=1)
print("SAVED", OUT, REPORT, flush=True)
