"""嘉立创EDA 专业版 `.eprj3` 工程解析（只读）。

`.eprj3` 是一个“文件夹工程”：顶层是 JSON 索引，原理图在
`sch/<schematic>/<sheet>.esch2`（文本记录流，每行 `head||body|`）。
本模块把它还原成与现有 `parse_netlist()` 相同的最小模型：

    components: [{ref, type, value, pins:[net名...], pin_details:[...]}]
    nets:       {net名: [{ref, pin, name}]}

连接规则（与客户端一致，参考社区 eprj3 工具的实现）：
  * 导线 LINE 的两端端点相连；
  * 引脚在“端点坐标”处与导线相连（T 型接点也支持：点在导线上）；
  * 同名网络（WIRE 的 NET 属性 / `_NETLABEL_` 网络标签）视为同一网络；
  * 电源符号（Global Net Name）把所在坐标注入该网络名。

只读：不修改任何工程文件。
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

EPS = 0.01
POWER_NETS = {"VCC", "GND", "+5V", "+3V3", "VDD", "VSS"}


# --------------------------------------------------------------------------
# 记录流解析
# --------------------------------------------------------------------------
def _read_records(path):
    """读取一个 .esch2/.epcb2 文本记录流，产出 (head, body) 列表。"""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    records = []
    for line in text.splitlines():
        line = line.strip()
        if not line or "||" not in line:
            continue
        head_src, body_src = line.split("||", 1)
        try:
            head = json.loads(head_src)
        except Exception:
            continue
        if not isinstance(head, dict) or not head.get("type"):
            continue
        body_src = body_src.rstrip().rstrip("|")
        try:
            body = json.loads(body_src) if body_src.strip() else {}
        except Exception:
            body = {}
        records.append((head, body if isinstance(body, dict) else {}))
    return records


def _split_docs(path):
    """按 DOCHEAD 切分一个 .esch2 容器里的多个文档（SYMBOL / SCH_PAGE ...）。"""
    docs = []
    cur = None
    for head, body in _read_records(path):
        if head.get("type") == "DOCHEAD":
            cur = {
                "docType": body.get("docType"),
                "uuid": body.get("uuid"),
                "records": [],
            }
            docs.append(cur)
        elif cur is not None:
            cur["records"].append((head, body))
    return docs


# --------------------------------------------------------------------------
# 几何
# --------------------------------------------------------------------------
def _num(v, default=0.0):
    try:
        return float(v)
    except Exception:
        return default


def _round(v):
    return round(_num(v), 3)


def _key(x, y):
    return f"{_round(x)},{_round(y)}"


def _rotate(x, y, deg):
    d = deg % 360
    if d == 0:
        return x, y
    if d == 90:
        return -y, x
    if d == 180:
        return -x, -y
    if d == 270:
        return y, -x
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return x * c - y * s, x * s + y * c


def _point_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _attach_points_to_segments(segments, uf, point_coords, connected_points):
    for s in segments:
        min_x, max_x = sorted((s["x1"], s["x2"]))
        min_y, max_y = sorted((s["y1"], s["y2"]))
        for key, (px, py) in point_coords.items():
            if px < min_x - EPS or px > max_x + EPS or py < min_y - EPS or py > max_y + EPS:
                continue
            if _point_seg_dist(px, py, s["x1"], s["y1"], s["x2"], s["y2"]) < EPS:
                uf.union(key, s["a"])
                connected_points.add(key)


class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, a):
        if a not in self.parent:
            self.parent[a] = a
        root = a
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[a] != root:
            nxt = self.parent[a]
            self.parent[a] = root
            a = nxt
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


# --------------------------------------------------------------------------
# 符号 / 器件类型
# --------------------------------------------------------------------------
def _parse_symbol_records(records):
    """从一个 SYMBOL 文档提取引脚（符号坐标系）与标题。"""
    pins = []
    by_id = {}
    title = ""
    for head, body in records:
        t = head.get("type")
        if t == "PIN":
            pin = {
                "elemId": head.get("id"),
                "num": "",
                "name": "",
                "x": _num(body.get("x")),
                "y": _num(body.get("y")),
                "length": _num(body.get("length")),
                "rotation": _num(body.get("rotation")),
                "partId": body.get("partId") or "",
            }
            pins.append(pin)
            by_id[pin["elemId"]] = pin
        elif t == "META":
            title = body.get("title") or body.get("name") or title
    for head, body in records:
        if head.get("type") != "ATTR":
            continue
        pin = by_id.get(body.get("parentId"))
        if pin is None:
            continue
        key = body.get("key")
        val = body.get("value")
        if key == "Pin Number" and val is not None:
            pin["num"] = str(val)
        elif key == "Pin Name" and val is not None:
            pin["name"] = str(val)
    for i, pin in enumerate(pins):
        if not pin["num"]:
            pin["num"] = pin["name"] or str(i + 1)
        if not pin["name"]:
            pin["name"] = pin["num"]
    return {"title": title, "pins": pins}


def classify_type(device_name, symbol_title, ref):
    text = f"{device_name or ''} {symbol_title or ''}".upper()
    if "74HC138" in text or "74LS138" in text:
        return "74HC138"
    if "74HC160" in text or "74LS160" in text or "74HC161" in text:
        return "74HC160"
    if "74HC48" in text or "74LS48" in text:
        return "74HC48"
    if any(k in text for k in ("LM324", "LM358", "LM393", "OPAMP", "OP-AMP", "OP AMP", "运放")):
        return "OPAMP" if "LM393" not in text else "COMPARATOR"
    if "LED" in text or "发光二极管" in text:
        return "LED"
    if "CRYSTAL" in text or "晶振" in text:
        return "CRYSTAL"
    r = (ref or "").upper()
    if r.startswith(("CN", "J", "P")):
        return "J"
    if r.startswith(("SW", "KEY", "K")):
        return "SW"
    if r.startswith("R"):
        return "R"
    if r.startswith("C"):
        return "C"
    if r.startswith("D"):
        return "D"
    if r.startswith("Q"):
        return "Q"
    if r.startswith("U"):
        return "U"
    if r.startswith("S"):
        return "SW"
    if r.startswith(("Y", "X")):
        return "CRYSTAL"
    if r.startswith("V"):
        return "SOURCE"
    return "UNKNOWN"


# --------------------------------------------------------------------------
# 单页原理图解析
# --------------------------------------------------------------------------
def parse_schematic(path):
    """解析一个 .esch2 文件，返回 components / nets / unconnected 等。"""
    docs = _split_docs(path)
    symbols = {}
    for d in docs:
        if d["docType"] == "SYMBOL":
            symbols[d["uuid"]] = _parse_symbol_records(d["records"])

    main = next((d for d in docs if d["docType"] == "SCH_PAGE"), None)
    if main is None:
        main = docs[-1] if docs else {"records": []}
    recs = main["records"]

    # --- 组件与属性 -------------------------------------------------------
    attrs_by_parent = defaultdict(list)
    for head, body in recs:
        if head.get("type") == "ATTR" and body.get("parentId"):
            attrs_by_parent[body.get("parentId")].append((head, body))

    components = []
    power_nodes = []  # (key, net, x, y)
    for head, body in recs:
        if head.get("type") != "COMPONENT":
            continue
        cid = head.get("id")
        attrs = {b.get("key"): b.get("value") for _, b in attrs_by_parent.get(cid, [])}
        ref = str(attrs.get("Designator") or "").strip()
        device = {}
        try:
            device = json.loads(body.get("attrs", {}).get("DeviceName") or "{}")
        except Exception:
            device = {}
        device_name = device.get("name") or ""
        sym_uuid = attrs.get("Symbol") or ""
        sym = symbols.get(sym_uuid, {"title": "", "pins": []})
        if not ref:
            ref = device_name or f"?{len(components) + 1}"
        # 图框/标题栏（Drawing-Symbol_A4 之类）不是电气器件，跳过
        if "Drawing-Symbol" in device_name or ref.startswith("Drawing-") or "Drawing-Symbol" in sym["title"]:
            continue

        x, y, rot = _num(body.get("x")), _num(body.get("y")), _num(body.get("rotation"))
        part_id = body.get("partId") or ""
        pins_def = sym["pins"]
        if part_id and any(p["partId"] for p in pins_def):
            part_pins = [p for p in pins_def if p["partId"] == part_id]
            if part_pins:
                pins_def = part_pins

        pin_details = []
        for p in pins_def:
            rx, ry = _rotate(p["x"], p["y"], rot)
            px, py = _round(x + rx), _round(y + ry)
            pin_details.append(
                {
                    "num": p["num"],
                    "name": p["name"],
                    "x": px,
                    "y": py,
                    "net": None,
                }
            )

        value_text = attrs.get("Value") or attrs.get("Name") or attrs.get("Comment") or attrs.get("Part Value")
        value_text = str(value_text).strip() if value_text is not None else ""
        footprint = body.get("attrs", {}).get("FootprintName") or attrs.get("Footprint") or ""
        footprint = str(footprint).strip()
        if footprint.lower() in {"none", "null"}:
            footprint = ""
        global_net = attrs.get("Global Net Name")
        comp = {
            "uid": cid,
            "ref": ref,
            "part_id": part_id,
            "type": classify_type(device_name, sym["title"], ref),
            "value": value_text or device_name or sym["title"] or "",
            "device": device_name,
            "symbol": sym["title"],
            "footprint": footprint,
            "x": _round(x),
            "y": _round(y),
            "rotation": rot,
            "pins": [],  # 稍后填入网络名（按引脚顺序）
            "pin_details": pin_details,
        }
        if global_net:
            comp["type"] = "POWER"
            comp["power_net"] = str(global_net)
            power_nodes.append((_key(x, y), str(global_net), x, y))
        components.append(comp)

    # --- 导线 -------------------------------------------------------------
    wire_ids = {head.get("id") for head, _ in recs if head.get("type") == "WIRE"}
    segments = []
    uf = _UnionFind()
    for head, body in recs:
        if head.get("type") != "LINE":
            continue
        if body.get("lineGroup") not in wire_ids:
            continue
        x1, y1 = _num(body.get("startX")), _num(body.get("startY"))
        x2, y2 = _num(body.get("endX")), _num(body.get("endY"))
        a, c = _key(x1, y1), _key(x2, y2)
        uf.union(a, c)
        segments.append(
            {"a": a, "c": c, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "wire": body.get("lineGroup")}
        )

    wire_nets = []  # (wire_id, net_name)
    for head, body in recs:
        if head.get("type") != "ATTR":
            continue
        key, val = body.get("key"), body.get("value")
        if key == "NET" and body.get("parentId") in wire_ids and val:
            wire_nets.append((body.get("parentId"), str(val)))
        elif key == "_NETLABEL_" and val:
            x, y = body.get("x"), body.get("y")
            if x is None or y is None:
                continue
            for s in segments:
                if _point_seg_dist(_num(x), _num(y), s["x1"], s["y1"], s["x2"], s["y2"]) < EPS:
                    wire_nets.append((s["wire"], str(val)))
                    break

    # --- 连接点与 T 接 -----------------------------------------------------
    point_coords = {}
    for s in segments:
        point_coords.setdefault(s["a"], (_num(s["x1"]), _num(s["y1"])))
        point_coords.setdefault(s["c"], (_num(s["x2"]), _num(s["y2"])))
    for comp in components:
        for pd in comp["pin_details"]:
            point_coords.setdefault(_key(pd["x"], pd["y"]), (_num(pd["x"]), _num(pd["y"])))
    for k, net, x, y in power_nodes:
        point_coords.setdefault(k, (_num(x), _num(y)))

    connected_points = set()
    for s in segments:
        connected_points.add(s["a"])
        connected_points.add(s["c"])
    for k, net, x, y in power_nodes:
        connected_points.add(k)
    _attach_points_to_segments(segments, uf, point_coords, connected_points)

    for k, net, x, y in power_nodes:
        uf.union(k, f"net:{net}")

    # 同名网络合并
    name_roots = defaultdict(list)
    for wire, net in wire_nets:
        segs = [s for s in segments if s["wire"] == wire]
        if not segs:
            continue
        name_roots[net].append(uf.find(segs[0]["a"]))
    for net, roots in name_roots.items():
        for r in roots[1:]:
            uf.union(roots[0], r)

    # --- 给根节点命名 -----------------------------------------------------
    root_name = {}

    def _name_root(root, name):
        if root not in root_name:
            root_name[root] = name

    for wire, net in wire_nets:
        segs = [s for s in segments if s["wire"] == wire]
        if segs:
            _name_root(uf.find(segs[0]["a"]), net)
    for net in name_roots:
        segs = [s for s in segments if s["wire"] in {w for w, n in wire_nets if n == net}]
        if segs:
            _name_root(uf.find(segs[0]["a"]), net)
    for k, net, x, y in power_nodes:
        _name_root(uf.find(k), net)
        _name_root(uf.find(f"net:{net}"), net)

    auto_index = 0
    nets = defaultdict(list)
    unconnected = []
    for comp in components:
        if comp["type"] == "POWER":
            continue  # 电源符号只用来给网络命名，不作为器件成员输出
        for pd in comp["pin_details"]:
            k = _key(pd["x"], pd["y"])
            is_connected = k in connected_points
            if not is_connected:
                pd["net"] = None
                comp["pins"].append(None)
                if comp["type"] != "POWER":
                    unconnected.append({"ref": comp["ref"], "pin": pd["num"], "name": pd["name"], "x": pd["x"], "y": pd["y"]})
                continue
            root = uf.find(k)
            name = root_name.get(root)
            if name is None:
                auto_index += 1
                name = f"$N{auto_index}"
                root_name[root] = name
            pd["net"] = name
            comp["pins"].append(name)
            nets[name].append({"ref": comp["ref"], "pin": pd["num"], "name": pd["name"]})

    return {
        "source": str(path),
        "components": components,
        "nets": dict(nets),
        "unconnected": unconnected,
        "stats": {
            "components": len([c for c in components if c["type"] != "POWER"]),
            "power_symbols": len([c for c in components if c["type"] == "POWER"]),
            "nets": len(nets),
            "wires": len(wire_ids),
            "segments": len(segments),
        },
    }


# --------------------------------------------------------------------------
# 工程级入口
# --------------------------------------------------------------------------
def _find_project_file(path: Path) -> Path:
    if path.is_file():
        return path
    candidates = sorted(path.glob("*.eprj3"))
    if not candidates:
        raise FileNotFoundError(f"目录下没有 .eprj3 工程文件: {path}")
    return candidates[0]


def parse_eprj3(path) -> dict:
    """解析一个 `.eprj3` 工程（文件或目录），返回项目级结构化网表。"""
    path = Path(path)
    project_file = _find_project_file(path)
    root = project_file.parent
    index = json.loads(project_file.read_text(encoding="utf-8-sig"))
    profile = index.get("profile") or {}

    sheets_meta = profile.get("sheets") or {}
    schematics_meta = profile.get("schematics") or {}

    sheet_files = sorted(root.joinpath("sch").rglob("*.esch2")) if (root / "sch").exists() else []
    sheets = []
    for sf in sheet_files:
        try:
            parsed = parse_schematic(sf)
        except Exception as exc:  # 单页失败不影响其它页
            sheets.append({"source": str(sf), "error": str(exc), "components": [], "nets": {}, "unconnected": [], "stats": {}})
            continue
        rel = sf.relative_to(root).as_posix()
        title = next((m.get("title") for m in sheets_meta.values() if str(m.get("uuid")) in sf.name or m.get("title") in sf.name), None)
        parsed["file"] = rel
        parsed["title"] = title or sf.stem
        sheets.append(parsed)

    # 项目级合并（同名网络跨页合并，同 Designator 多部件聚合为一个器件）
    merged = {}
    order = []
    nets = defaultdict(list)
    unconnected = []
    for sheet in sheets:
        for c in sheet["components"]:
            if c["type"] == "POWER":
                continue
            ref = c["ref"]
            if ref not in merged:
                merged[ref] = {
                    **c,
                    "pins": [],
                    "pin_details": [],
                    "units": [],
                }
                order.append(ref)
            target = merged[ref]
            unit_index = len(target["units"]) + 1
            target["units"].append(
                {
                    "uid": c.get("uid"),
                    "part_id": c.get("part_id") or "",
                    "symbol": c.get("symbol") or "",
                    "x": c.get("x"),
                    "y": c.get("y"),
                    "rotation": c.get("rotation"),
                    "pins": list(c.get("pins", [])),
                    "pin_details": c.get("pin_details", []),
                }
            )
            existing = {(pd.get("num"), pd.get("name")): pd for pd in target["pin_details"]}
            for pd in c.get("pin_details", []):
                item = dict(pd)
                item["unit"] = unit_index
                key = (item.get("num"), item.get("name"))
                if key in existing:
                    old = existing[key]
                    if old.get("net") is None and item.get("net") is not None:
                        old["net"] = item["net"]
                    elif old.get("net") is not None and item.get("net") is not None and old["net"] != item["net"]:
                        target.setdefault("pin_conflicts", []).append(
                            {"pin": item.get("num"), "name": item.get("name"), "nets": [old["net"], item["net"]]}
                        )
                    continue
                target["pin_details"].append(item)
                existing[key] = item
        for net, members in sheet["nets"].items():
            nets[net].extend(members)
        unconnected.extend(sheet["unconnected"])

    components = []
    for ref in order:
        comp = merged[ref]
        comp["pins"] = [pd.get("net") for pd in comp["pin_details"]]
        components.append(comp)

    return {
        "source": str(project_file),
        "format": "eprj3",
        "name": index.get("name") or project_file.stem,
        "schematics": [
            {"uuid": k, "name": v.get("name")} for k, v in schematics_meta.items()
        ],
        "sheets": sheets,
        "components": components,
        "nets": dict(nets),
        "unconnected": unconnected,
        "stats": {
            "sheets": len(sheets),
            "components": len(components),
            "component_units": sum(len(c.get("units", [])) for c in components),
            "nets": len(nets),
            "power_symbols": sum(s["stats"].get("power_symbols", 0) for s in sheets),
            "wires": sum(s["stats"].get("wires", 0) for s in sheets),
        },
    }


def summarize(data: dict) -> dict:
    """给 CLI / 测试用的精简摘要。"""
    from collections import Counter

    types = Counter(c["type"] for c in data["components"])
    return {
        "name": data.get("name"),
        "sheets": data["stats"]["sheets"],
        "components": data["stats"]["components"],
        "component_units": data["stats"].get("component_units", data["stats"]["components"]),
        "nets": data["stats"]["nets"],
        "power_symbols": data["stats"].get("power_symbols", 0),
        "types": dict(types.most_common()),
    }


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "."
    result = parse_eprj3(target)
    out = summarize(result)
    out["refs"] = [c["ref"] for c in result["components"]]
    out["net_names"] = sorted(result["nets"].keys())[:40]
    print(json.dumps(out, ensure_ascii=False, indent=2))
