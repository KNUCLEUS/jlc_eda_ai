"""msedit: edit an existing Multisim .ms14 in place (move symbols, add wires/nodes/labels)
without touching any component/model XML. Uses multisimforge only for parsing/serialization/templates."""
import sys
import xml.etree.ElementTree as ET

ALIAS = {}
from pathlib import Path

REPO = Path(__file__).resolve().parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from multisimforge import xmlio
from multisimforge.parts import Library

GRID = 9


class Doc:
    def __init__(self, path):
        self.root = xmlio.load(path)
        self.lib = Library()
        self._find()
        mx = 0
        for el in self.root.iter():
            for k in ("ID", "CiID"):
                v = el.get(k)
                if v and v.isdigit():
                    mx = max(mx, int(v))
        self.next_id = mx + 1000
        self._nodes = {}
        self._node_objs = {}
        self._wires_of_net = {}
        self._text_objs = {}
        self.new_objects = []
        self.new_refs = []

    def _find(self):
        for el in self.root.iter():
            if el.get("PageWidth") and el.get("PageHeight"):
                self.diag = el
                break
        self.objects = self.diag.find("Components/CODComposite/Objects")
        self.refs = self.diag.find("Components/CODComposite/ReferencedComponents")
        self.elements = self.diag.find("Elements")
        for it in self.elements:
            if it.get("Class") == "CiCircuit":
                self.circuit_item = it
                break
        self.circuit = self.circuit_item.find("CiCircuit")
        self.circuit_cid = self.circuit_item.get("CiID")

    def nid(self):
        v = str(self.next_id)
        self.next_id += 1
        return v

    # ---------- moving ----------
    def move_symbol(self, sym_item, pin_dx, pin_dy):
        """Translate one symbol Item. CIITSymbolComp: shift its own transform.
        Animation symbols: children carry absolute transforms, shift all of them."""
        ch = sym_item[0]
        if sym_item.get("Class") == "CIITSymbolComp":
            ch.set("Transformer-M20", self._fmt(float(ch.get("Transformer-M20", "0")) + pin_dx))
            ch.set("Transformer-M21", self._fmt(float(ch.get("Transformer-M21", "0")) + pin_dy))
        else:
            for el in sym_item.iter():
                if el.get("Transformer-M20") is not None:
                    el.set("Transformer-M20", self._fmt(float(el.get("Transformer-M20")) + pin_dx))
                if el.get("Transformer-M21") is not None:
                    el.set("Transformer-M21", self._fmt(float(el.get("Transformer-M21")) + pin_dy))

    @staticmethod
    def _fmt(v):
        if abs(v - round(v)) < 1e-9:
            return str(int(round(v)))
        return f"{v:g}"

    # ---------- nodes / labels / wires ----------
    def node(self, net):
        if net in self._nodes:
            return self._nodes[net]
        item = self.lib.struct("node_named.xml")
        xmlio.remap([item], self._idfn())
        it = item
        it.set("CiID", self.nid())
        ch = it[0]
        ch.set("LocalName", xmlio.asc(net))
        ch.set("Circuit", self.circuit_cid)
        xmlio.clear(ch.find("Ports"))
        # insert before CiCircuit item inside Elements
        children = list(self.elements)
        idx = children.index(self.circuit_item)
        self.elements.insert(idx, it)
        self.circuit.find("Nodes").append(ET.Element("Item", {"CiID": it.get("CiID")}))
        self._nodes[net] = it
        self._node_objs[net] = it
        return it

    def _idfn(self):
        return self.nid

    def attach_port(self, port_item, net):
        node = self.node(net)
        p = port_item[0]
        nodes = p.find("Nodes")
        if nodes is None:
            nodes = ET.SubElement(p, "Nodes")
        xmlio.clear(nodes)
        nodes.append(ET.Element("Item", {"CiID": node.get("CiID")}))
        # remove port from any previous node's Ports list
        pid = port_item.get("CiID")
        for it in self.elements:
            if it.get("Class") == "CiNode" and it.get("CiID") != node.get("CiID"):
                pl = it[0].find("Ports")
                if pl is not None:
                    for x in list(pl):
                        if x.get("CiID") == pid:
                            pl.remove(x)
        node[0].find("Ports").append(ET.Element("Item", {"CiID": pid}))

    def attach_power(self, port_item, net):
        p = port_item[0]
        nodes = p.find("Nodes")
        existing = [x.get("CiID") for x in nodes if x.get("CiID")] if nodes is not None else []
        if existing:
            return existing[0]
        item = self.lib.struct("node_named.xml")
        xmlio.remap([item], self._idfn())
        it = item
        it.set("CiID", self.nid())
        ch = it[0]
        ch.set("LocalName", xmlio.asc(net))
        ch.set("Circuit", self.circuit_cid)
        xmlio.clear(ch.find("Ports"))
        children = list(self.elements)
        idx = children.index(self.circuit_item)
        self.elements.insert(idx, it)
        self.circuit.find("Nodes").append(ET.Element("Item", {"CiID": it.get("CiID")}))
        if nodes is None:
            nodes = ET.SubElement(p, "Nodes")
        xmlio.clear(nodes)
        nodes.append(ET.Element("Item", {"CiID": it.get("CiID")}))
        ch.find("Ports").append(ET.Element("Item", {"CiID": port_item.get("CiID")}))
        return it.get("CiID")

    def add_extpin(self, connector_id, x, y):
        item = self.lib.struct("extpin.xml")
        xmlio.remap([item], self._idfn())
        it = item
        it.set("ID", self.nid())
        ch = it[0]
        ch.set("CenterX", self._fmt(x))
        ch.set("CenterY", self._fmt(y))
        ch.find("ConnectList/Item").set("ID", str(connector_id))
        self.refs.append(it)
        return it

    def attach_pin(self, sym_item, connector_id, extpin_item):
        for conn_item in sym_item.iter("Item"):
            if conn_item.get("Class") == "CIITPinConnectorComp" and conn_item.get("ID") == str(connector_id):
                cc = conn_item[0]
                clist = cc.find("ConnectList")
                if clist is None:
                    clist = ET.SubElement(cc, "ConnectList")
                xmlio.clear(clist)
                clist.append(ET.Element("Item", {"ID": extpin_item.get("ID"), "Class": "CODPinComp"}))
                return True
        return False

    def add_tip(self, x, y):
        it = ET.Element("Item", {"ID": self.nid(), "Class": "CODPinComp"})
        ch = ET.SubElement(it, "CODPinComp", {
            "Class": "CODPinComp", "instID": "0", "Stretchable": "1", "Moveable": "1", "LabelSelectable": "1",
            "Selectable": "1", "LockedPenColor": "0", "LockedBrushColor": "0", "Layer": "511", "Text": "",
            "Internal": "0", "CenterX": "0", "CenterY": "0", "Mobility": "0", "PenColor": "255", "FgColor": "255",
            "Pen-Style": "0", "Pen-Width": "1", "Pen-Color": "255", "Transformer-M00": "1", "Transformer-M01": "0",
            "Transformer-M10": "0", "Transformer-M11": "1", "Transformer-M20": self._fmt(x),
            "Transformer-M21": self._fmt(y), "Hidden": "0"})
        eo = ET.SubElement(ch, "ElectricalObject", {"HiddenName": "0"})
        ET.SubElement(eo, "ModifierInfo")
        ET.SubElement(ch, "ConnectList")
        it = ET.Element("Item", {"ID": it.get("ID"), "Class": "CODPinComp"}) if False else it
        self.objects.append(it)
        self.refs.append(ET.Element("Item", {"ID": it.get("ID"), "Class": "CODPinComp"}))
        return it

    def add_wire(self, net, points, conn1, conn2, width=1, node_cid=None, plain=False):
        item = self.lib.struct("wire_named.xml")
        xmlio.remap([item], self._idfn())
        it = item
        it.set("ID", self.nid())
        w = it[0]
        w.set("Pen-Width", str(int(width)))
        w.set("Connect1", conn1)
        w.set("Connect2", conn2)
        w.set("Node", node_cid if node_cid else self.node(net).get("CiID"))
        pts = w.find("Points")
        xmlio.clear(pts)
        for px, py in points:
            pts.append(ET.Element("Item", {"X": self._fmt(px), "Y": self._fmt(py)}))
        mod = w.find("./ElectricalObject/ModifierInfo/Element")
        if not plain and ALIAS.get(net, net) is not None:
            mod.set("NetModifier", "&ASCNI_EWB_NET_NAME")
            mod.find("Item").set("Value", xmlio.asc(ALIAS.get(net, net)))
        else:
            mod.attrib.pop("NetModifier", None)
            for c in list(mod):
                mod.remove(c)
        self.objects.append(it)
        self.refs.append(ET.Element("Item", {"ID": it.get("ID"), "Class": "CIITLinkComp"}))
        self._wires_of_net.setdefault(net, []).append(it)
        return it

    def finish_labels(self):
        for net, wires in self._wires_of_net.items():
            if ALIAS.get(net, net) is None:
                continue
            text_item = self.lib.struct("nodetext.xml")
            xmlio.remap([text_item], self._idfn())
            t = text_item
            t.set("ID", self.nid())
            ch = t[0]
            ch.set("Output", xmlio.asc(ALIAS.get(net, net)))
            ch.set("Hidden", "0")
            # place label above the longest horizontal segment
            segs = []
            for it in wires:
                pts = [(float(p.get("X")), float(p.get("Y"))) for p in it[0].find("Points")]
                for a, b in zip(pts, pts[1:]):
                    if abs(a[1] - b[1]) < 1e-6 and abs(a[0] - b[0]) > 1e-6:
                        segs.append((a, b))
            if segs:
                a, b = max(segs, key=lambda s: abs(s[0][0] - s[1][0]))
                tx, ty = (a[0] + b[0]) / 2, a[1] - 12
                ch.set("Transformer-M20", self._fmt(tx))
                ch.set("Transformer-M21", self._fmt(ty))
            else:
                p0 = wires[0][0].find("Points")[0]
                p1 = wires[0][0].find("Points")[1]
                tx = float(p0.get("X")) + 9
                ty = (float(p0.get("Y")) + float(p1.get("Y"))) / 2
                ch.set("Transformer-M20", self._fmt(tx))
                ch.set("Transformer-M21", self._fmt(ty))
            for it in wires:
                it[0].set("NodeText", t.get("ID"))
            import copy
            self.objects.append(t)
            self.refs.append(copy.deepcopy(t))

    def set_page(self, w_px, h_px):
        self.diag.set("PageWidth", f"{w_px/96:.6f}")
        self.diag.set("PageHeight", f"{h_px/96:.6f}")
        for el in self.root.iter():
            if el.tag == "CIITCircuitPrefs":
                for s in el.find("Settings"):
                    k = xmlio.unasc(s.get("Key") or "")
                    if k == "Sheet Width":
                        s.find("Item").set("Value", xmlio.asc(str(int(w_px))))
                    elif k == "Sheet Height":
                        s.find("Item").set("Value", xmlio.asc(str(int(h_px))))
                    elif k == "Sheet Width In Inch":
                        s.find("Item").set("Value", xmlio.asc(str(round(w_px/96, 3))))
                    elif k == "Sheet Height In Inch":
                        s.find("Item").set("Value", xmlio.asc(str(round(h_px/96, 3))))
                break

    def save(self, path):
        xmlio.save(self.root, path, compress=str(path).lower().endswith(".ms14"))




