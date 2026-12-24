from collections import defaultdict

POWER_NETS = {"VCC", "GND", "+5V", "+3V3", "VDD", "VSS", "AGND", "DGND"}


def component_node_id(ref):
    return f"comp:{ref}"


def net_node_id(net):
    return f"net:{net}"


def build_graph(components):
    nets = defaultdict(list)
    for comp in components:
        for index, net in enumerate(comp["pins"]):
            if not net:
                continue
            nets[net].append({"ref": comp["ref"], "pin": index})
    nodes = []
    for comp in components:
        nodes.append({"id": component_node_id(comp["ref"]), "kind": "component", "ref": comp["ref"], "type": comp["type"]})
    for net in sorted(nets):
        nodes.append({"id": net_node_id(net), "kind": "net", "name": net, "power": net in POWER_NETS})
    edges = []
    for net, members in nets.items():
        for member in members:
            edges.append({"from": component_node_id(member["ref"]), "to": net_node_id(net)})
    return {
        "nodes": nodes,
        "edges": edges,
        "nets": dict(nets),
        "power_nets": sorted(n for n in nets if n in POWER_NETS),
    }


def neighbors(graph, net):
    return graph["nets"].get(net, [])


def component_by_ref(components):
    return {c["ref"]: c for c in components}


def resistors_between(components, net_a, net_b):
    result = []
    for comp in components:
        if comp["type"] != "R":
            continue
        pins = comp["pins"]
        if net_a in pins and net_b in pins:
            result.append(comp)
    return result