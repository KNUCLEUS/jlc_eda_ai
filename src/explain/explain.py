from src.graph.graph import build_graph, resistors_between


def _has_pin(comp, pin):
    return pin in comp["pins"]


def _reject(reason):
    return {"reject": True, "reason": reason}


def _explain_opamp(components):
    opamp = next((c for c in components if c["type"] == "OPAMP"), None)
    if opamp is None:
        return None
    if not (_has_pin(opamp, "VCC") and _has_pin(opamp, "GND")):
        return _reject("缺少运放供电与反馈网络，且输入网络未闭合，无法匹配任何已知拓扑，请人工检查。")
    feedback = resistors_between(components, "OUT", "IN-")
    ground = resistors_between(components, "IN-", "GND")
    input_src = any(c["type"] == "SOURCE" and "IN+" in c["pins"] for c in components)
    if not feedback or not ground or not input_src:
        return _reject("缺少运放供电与反馈网络，且输入网络未闭合，无法匹配任何已知拓扑，请人工检查。")
    r1 = feedback[0]
    r2 = ground[0]
    return {
        "reject": False,
        "circuit": "同相放大器",
        "modules": [
            {"name": "电源", "role": "为运放提供 +5V 与 GND"},
            {"name": "运放放大", "role": "同相放大输入信号，增益由 R1/R2 决定"},
        ],
        "components": [
            {"ref": opamp["ref"], "role": "运算放大器", "reason": "同相端接输入，反相端接反馈网络，输出驱动负载"},
            {"ref": r1["ref"], "role": "反馈电阻", "reason": "连接输出与反相输入端，与 R2 决定闭环增益 1+R1/R2"},
            {"ref": r2["ref"], "role": "接地电阻", "reason": "反相端到地，与 R1 组成反馈分压"},
            {"ref": "VCC", "role": "电源正", "reason": "运放正电源引脚"},
            {"ref": "GND", "role": "电源地", "reason": "运放负电源/参考地"},
        ],
    }


def _explain_decoder(components):
    decoder = next((c for c in components if c["type"] == "74HC138"), None)
    if decoder is None:
        return None
    if not (_has_pin(decoder, "VCC") and _has_pin(decoder, "GND")):
        return _reject("译码器缺少供电与输出回路，无法匹配 74HC138 驱动 LED 拓扑，请人工检查。")
    outputs = [pin for pin in decoder["pins"] if pin.startswith("Y")]
    limit = []
    leds = []
    for out in outputs:
        resistors = [c for c in components if c["type"] == "R" and "VCC" in c["pins"] and out in c["pins"]]
        diodes = [c for c in components if c["type"] == "LED" and out in c["pins"] and "GND" in c["pins"]]
        if resistors and diodes:
            limit.extend(resistors)
            leds.extend(diodes)
    if not limit or not leds:
        return _reject("译码器输出缺少限流电阻或 LED 回路，无法匹配已知拓扑，请人工检查。")
    limit.sort(key=lambda c: c["ref"])
    leds.sort(key=lambda c: c["ref"])
    comps = [
        {"ref": decoder["ref"], "role": "3-8 译码器", "reason": "A/B/C 选择输入，Y0~Y7 低有效输出"},
    ]
    for r in limit:
        comps.append({"ref": r["ref"], "role": "限流电阻", "reason": "限制 LED 电流，防止过流"})
    for d in leds:
        comps.append({"ref": d["ref"], "role": "输出指示 LED", "reason": "Y0 输出为低时点亮"})
    return {
        "reject": False,
        "circuit": "74HC138 译码器驱动 LED",
        "modules": [
            {"name": "电源", "role": "5V 供电与地去耦"},
            {"name": "译码", "role": "3-8 译码，低有效输出"},
            {"name": "LED 指示", "role": "用 LED 显示译码输出状态"},
        ],
        "components": comps,
    }


def explain(components):
    graph = build_graph(components)
    result = _explain_opamp(components)
    if result is not None:
        return result, graph
    result = _explain_decoder(components)
    if result is not None:
        return result, graph
    return _reject("缺少可匹配的已知拓扑与关键连接，无法确认电路功能，请人工检查。"), graph