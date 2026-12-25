#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L2 relationship audit for a native Multisim wiring graph (READ ONLY).

This goes beyond check_file(): it checks pin-anchor <-> connector reciprocity,
T-junction owner <-> member reciprocity/coordinates, unique wire consumption,
wire Node/NetModifier/GUID/NodeText bindings, one per-net text object with all
Links, and node/port back-links.

Usage: python audit_multisim.py FILE [--json]
Exit 0 only when all structural bad counts are zero.  This cannot replace L3
(actual open/move/undo/F5 in NI Multisim).
"""
import argparse, collections, hashlib, json, os, sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
for _p in (_REPO / "sim_backend" / "multisimforge", os.environ.get("MULTISIMFORGE_PATH", "")):
    if _p and Path(_p).is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from multisimforge import xmlio
from multisimforge.check import check_file


def _num_eq(a, b, eps=1e-7):
    try:
        return abs(float(a) - float(b)) <= eps
    except (TypeError, ValueError):
        return False


def audit(path):
    root = xmlio.load(path)
    diag = next(root.iter("CIITDiagram"))
    objs_el = diag.find("Components/CODComposite/Objects")
    refs_el = diag.find("Components/CODComposite/ReferencedComponents")
    objects = list(objs_el)
    refs = list(refs_el)
    obj_by_id = {o.get("ID"): o for o in objects if o.get("ID")}
    ref_by_id = {o.get("ID"): o for o in refs if o.get("ID")}
    all_items = {}
    for item in root.iter("Item"):
        if item.get("ID") and item.get("Class"):
            all_items.setdefault(item.get("ID"), item)
    errors = []

    anchors, members, unknown_pinrefs = [], [], []
    for r in refs:
        if r.get("Class") != "CODPinComp":
            continue
        ch = list(r)[0] if len(r) else None
        if ch is None or ch.tag != "CODPinComp":
            unknown_pinrefs.append(r.get("ID")); continue
        cl = ch.find("ConnectList")
        first = list(cl)[0] if cl is not None and len(cl) else None
        if first is None:
            errors.append("ref CODPinComp without ConnectList item: %s" % r.get("ID"))
        elif first.get("Class") == "CIITPinConnectorComp":
            anchors.append((r, ch, first))
        elif first.get("Class") == "CODPinComp":
            members.append((r, ch, first))
        else:
            unknown_pinrefs.append(r.get("ID"))
    owners = [o for o in objects if o.get("Class") == "CODPinComp"]
    wires = [o for o in objects if o.get("Class") == "CIITLinkComp"]
    texts = [o for o in objects if o.get("Class") == "CODNodeTextComp"]

    # 1) Pin anchors: one original connector each, both directions.
    anchor_conn_back_bad = 0
    used_connectors = collections.Counter()
    for r, ch, first in anchors:
        cl = ch.find("ConnectList")
        if len(cl) != 1 or len(list(ch)) < 1:
            anchor_conn_back_bad += 1; continue
        cid = first.get("ID")
        used_connectors[cid] += 1
        conn = all_items.get(cid)
        if conn is None or conn.get("Class") != "CIITPinConnectorComp":
            anchor_conn_back_bad += 1; continue
        cc = next((x for x in conn if x.get("Class") == "CIITPinConnectorComp"), None)
        if cc is None:
            anchor_conn_back_bad += 1; continue
        rcl = cc.find("ConnectList")
        if rcl is None or len(rcl) != 1 or rcl[0].get("ID") != r.get("ID") or rcl[0].get("Class") != "CODPinComp":
            anchor_conn_back_bad += 1

    # 2) Junction owners/members: one-way or two-way lists, coordinates, degree.
    member_to_owner = {}
    owner_degree = collections.Counter()
    coord_bad = back_bad = dup_member_bad = 0
    for o in owners:
        ch = o[0]
        cl = ch.find("ConnectList")
        owner_degree[len(cl) if cl is not None else 0] += 1
        if cl is None or len(cl) < 3:
            errors.append("junction owner %s has degree <3" % o.get("ID"))
        for mi in (list(cl) if cl is not None else []):
            mid = mi.get("ID")
            if mid in member_to_owner:
                dup_member_bad += 1
            else:
                member_to_owner[mid] = o.get("ID")
            m = ref_by_id.get(mid)
            if m is None:
                back_bad += 1; continue
            mch = m[0]
            mcl = mch.find("ConnectList")
            if mcl is None or len(mcl) != 1 or mcl[0].get("ID") != o.get("ID") or mcl[0].get("Class") != "CODPinComp":
                back_bad += 1
            if not (_num_eq(mch.get("CenterX"), ch.get("Transformer-M20")) and
                    _num_eq(mch.get("CenterY"), ch.get("Transformer-M21"))):
                coord_bad += 1
            if not _num_eq(ch.get("CenterX"), 0) or not _num_eq(ch.get("CenterY"), 0):
                errors.append("junction owner %s should have CenterX/Y=0" % o.get("ID"))
            if mch.get("Mobility") != "1" or ch.get("Mobility") != "0":
                errors.append("junction mobility mismatch at %s" % mid)
    classed_member_ids = {r.get("ID") for r, _, _ in members}
    unlisted_members = classed_member_ids - set(member_to_owner)
    bad_members = len(set(member_to_owner) - classed_member_ids)
    if unlisted_members: errors.append("members not listed by any owner: %d" % len(unlisted_members))
    if bad_members: errors.append("owner points to non-member CODPinComp refs: %d" % bad_members)

    anchor_ids = {r.get("ID") for r, _, _ in anchors}
    endpoint_ids = anchor_ids | classed_member_ids
    endpoint_use = collections.Counter()
    wire_bad = 0
    guids = []
    per_net = collections.defaultdict(list)
    wire_net = {}
    node_by_cid = {e.get("CiID"): e for e in diag.find("Elements") if e.get("Class") == "CiNode"}
    circuit = next(e for e in diag.find("Elements") if e.get("Class") == "CiCircuit")
    circuit_node_ids = {x.get("CiID") for x in circuit.find("CiCircuit/Nodes")}
    mod_named = 0
    for w in wires:
        ch = w[0]
        cs = []
        for k in ("Connect1", "Connect2"):
            v = ch.get(k); cs.append(v); endpoint_use[v] += 1
            if v not in ref_by_id: wire_bad += 1
            if v not in endpoint_ids: wire_bad += 1
        el = ch.find("ElectricalObject/ModifierInfo/Element")
        item = el.find("Item") if el is not None else None
        val = item.get("Value") if item is not None else None
        net = xmlio.unasc(val) if val else None
        if el is None or el.get("NetModifier") != "&ASCNI_EWB_NET_NAME": wire_bad += 1
        else: mod_named += 1
        guid = item.get("Guid") if item is not None else None
        if not guid: wire_bad += 1
        else: guids.append(guid)
        nd = node_by_cid.get(ch.get("Node"))
        if nd is None or net != xmlio.unasc(nd[0].get("LocalName")):
            wire_bad += 1
        else:
            if nd.get("CiID") not in circuit_node_ids:
                wire_bad += 1
            if str(nd[0].get("Circuit")) != str(circuit.get("CiID")):
                wire_bad += 1
        tx = obj_by_id.get(ch.get("NodeText"))
        if tx is None or tx.get("Class") != "CODNodeTextComp":
            wire_bad += 1
        else:
            if ch.get("NodeText") != tx.get("ID"):
                wire_bad += 1
        if net:
            per_net[net].append(w)
            wire_net[w.get("ID")] = net
        else:
            wire_net[w.get("ID")] = None
    bad_endpoint_usage = sum(1 for x in endpoint_use if x in endpoint_ids and endpoint_use[x] != 1)
    missing_endpoints = len(endpoint_ids - set(endpoint_use))
    outside_endpoints = sum(v for x, v in endpoint_use.items() if x not in endpoint_ids)

    # 3) Text objects: one per net, Links == wires of that net, NodeText reverse.
    text_bad = 0
    linked_wires = collections.Counter()
    for tx in texts:
        t = tx[0]
        links = t.find("Links")
        if links is None or len(links) == 0:
            text_bad += 1; continue
        nets = set()
        for li in links:
            wid = li.get("ID")
            if li.get("Class") != "CIITLinkComp" or wid not in wire_net:
                text_bad += 1; continue
            linked_wires[wid] += 1
            nets.add(wire_net[wid])
            w = obj_by_id.get(wid)
            if w is None or w[0].get("NodeText") != tx.get("ID"):
                text_bad += 1
        if len(nets) != 1:
            text_bad += 1
    wire_ids = {w.get("ID") for w in wires}
    text_links_missing = len(wire_ids - set(linked_wires))
    text_links_dup = sum(1 for w in wire_ids if linked_wires[w] != 1)
    # Isolated/unlinked text objects or duplicate per-net labels are flagged above.

    # 4) New wiring nodes: only those referenced by wires, every one port-backed.
    wire_node_ids = {w[0].get("Node") for w in wires}
    node_port_entries = 0
    node_back_bad = 0
    for nid in wire_node_ids:
        nd = node_by_cid.get(nid)
        if nd is None: node_back_bad += 1; continue
        ports_el = nd[0].find("Ports")
        ports = list(ports_el) if ports_el is not None else []
        node_port_entries += len(ports)
        for pitem in ports:
            pid = pitem.get("CiID")
            p = next((e for e in diag.find("Elements") if e.get("Class") == "CiPort" and e.get("CiID") == pid), None)
            if p is None or p[0].find("Nodes") is None or [x.get("CiID") for x in p[0].find("Nodes")] != [nid]:
                node_back_bad += 1
    other_nodes_with_ports = []
    for nid, nd in node_by_cid.items():
        if nid in wire_node_ids:
            continue
        pel = nd[0].find("Ports")
        if pel is not None and len(pel):
            other_nodes_with_ports.append(nid)

    checks = {
        "anchor_connector_reverse_bad": anchor_conn_back_bad,
        "anchor_total": len(anchors), "distinct_anchor_connectors": len(used_connectors),
        "junction_owner_total": len(owners), "junction_degree": dict(sorted(owner_degree.items())),
        "junction_member_total": len(members),
        "junction_member_backlink_bad": back_bad,
        "junction_member_coordinate_bad": coord_bad,
        "junction_member_duplicate_bad": dup_member_bad,
        "junction_unlisted_members": len(unlisted_members),
        "junction_owner_points_outside_member": bad_members,
        "wire_total": len(wires), "wire_endpoint_resources": len(endpoint_ids),
        "wire_endpoint_use_once": outside_endpoints == 0 and missing_endpoints == 0 and bad_endpoint_usage == 0,
        "wire_endpoint_outside": outside_endpoints,
        "wire_endpoint_missing": missing_endpoints,
        "wire_bad_Node_NetModifier_GUID_NodeText": wire_bad,
        "wire_named_modifiers": mod_named, "wire_unique_GUIDs": len(set(guids)),
        "network_text_objects": len(texts),
        "network_text_bad": text_bad,
        "wire_ids_missing_from_text_Links": text_links_missing,
        "wire_ids_linked_more_than_once": text_links_dup,
        "text_Links_total": sum(linked_wires.values()),
        "wired_network_count": len(per_net), "network_names": sorted(per_net),
        "wire_node_count": len(wire_node_ids), "node_Ports_entries": node_port_entries,
        "node_port_reverse_bad": node_back_bad,
        "other_nodes_with_ports": len(other_nodes_with_ports),
        "other_node_Ports_entries": sum(len(node_by_cid[n][0].find("Ports")) for n in other_nodes_with_ports),
    }
    bad = (anchor_conn_back_bad or back_bad or coord_bad or dup_member_bad or unlisted_members
           or bad_members or wire_bad or text_bad or text_links_missing or text_links_dup
           or node_back_bad or outside_endpoints or missing_endpoints or bad_endpoint_usage
           or len(used_connectors) != len(anchors))
    if bad:
        errors.append("one or more L2 relationship counts are non-zero")
    data = {"file": str(Path(path).resolve()), "size": Path(path).stat().st_size,
            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            "l2_ok": not bad, "counts": checks, "errors": errors}
    # Add L1 summary but never conflate it with L2.
    try:
        c = check_file(path)
        data["l1"] = {"problems": len(c["problems"]), "warnings": len(c["warnings"]),
                      "crossings": c["crossings"], "nets": len(c["nets"]),
                      "warning_messages": c["warnings"][:30], "problem_messages": c["problems"][:30]}
        data["net_members"] = c["nets"]
    except Exception as exc:
        data["l1"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    d = audit(a.file)
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        c = d["counts"]
        print("FILE", d["file"], "size", d["size"], "sha256", d["sha256"])
        print("L2", "OK" if d["l2_ok"] else "FAIL")
        print("anchors", c["anchor_total"], "owners", c["junction_owner_total"], "degrees", c["junction_degree"],
              "members", c["junction_member_total"], "wires", c["wire_total"], "texts", c["network_text_objects"],
              "wired nets", c["wired_network_count"], "wire nodes", c["wire_node_count"], "node ports", c["node_Ports_entries"])
        for k, v in c.items():
            if k.endswith("_bad") or k in ("junction_unlisted_members", "junction_owner_points_outside_member",
                                            "wire_endpoint_outside", "wire_endpoint_missing",
                                            "wire_ids_missing_from_text_Links", "wire_ids_linked_more_than_once"):
                print(" ", k, v)
        print("L1", d.get("l1", {}).get("problems"), "problems", d.get("l1", {}).get("warnings"),
              "warnings; crossings", d.get("l1", {}).get("crossings"), "; nets", d.get("l1", {}).get("nets"))
        for x in d["errors"]: print(" ERR", x)
    return 0 if d["l2_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
