import re

from src.graph.graph import build_graph, resistors_between

OPAMP_POSITIVE_PINS = {"VCC", "VDD", "V+", "+VS", "VS+", "VP"}
OPAMP_NEGATIVE_PINS = {"GND", "VSS", "V-", "-VS", "VS-", "VN"}
OPAMP_NONINV_PINS = {"IN+", "+", "NONINV", "NINV", "VIN+", "INP", "P+"}
OPAMP_INV_PINS = {"IN-", "-", "INV", "VIN-", "INN", "P-"}
OPAMP_OUT_PINS = {"OUT", "VOUT", "VO", "OUTPUT"}
DECODER_OUT_RE = re.compile(r"^Y[0-7]$")


def _reject(reason):
    return {"reject": True, "reason": reason}


def _norm(value):
    return str(value or "").strip().upper().replace(" ", "")


def _pin_entries(comp):
    details = comp.get("pin_details")
    if details:
        entries = []
        for pd in details:
            name = str(pd.get("name") or pd.get("num") or "").strip()
            entries.append({"num": str(pd.get("num") or ""), "name": name, "net": pd.get("net")})
        return entries
    return [
        {"num": str(index + 1), "name": str(net or ""), "net": net}
        for index, net in enumerate(comp.get("pins", []))
    ]


def _pin_net(comp, aliases):
    wanted = {_norm(alias) for alias in aliases}
    for entry in _pin_entries(comp):
        if _norm(entry["name"]) in wanted:
            return entry["net"]
    return None


def _other_nets(comp, known_net):
    nets = []
    for net in comp.get("pins", []):
        if net and net != known_net and net not in nets:
            nets.append(net)
    return nets


def _pair_led(components, output_net, vcc_net, gnd_net):
    matches = []
    for resistor in components:
        if resistor["type"] != "R" or vcc_net not in resistor.get("pins", []):
            continue
        for mid in _other_nets(resistor, vcc_net):
            if mid in (gnd_net, output_net):
                continue
            for led in components:
                if led["type"] != "LED" or mid not in led.get("pins", []):
                    continue
                if output_net in led.get("pins", []):
                    matches.append((resistor, led, "low"))
    if matches:
        return matches
    for resistor in components:
        if resistor["type"] != "R" or output_net not in resistor.get("pins", []):
            continue
        for mid in _other_nets(resistor, output_net):
            if mid in (gnd_net, vcc_net):
                continue
            for led in components:
                if led["type"] != "LED" or mid not in led.get("pins", []):
                    continue
                if gnd_net in led.get("pins", []):
                    matches.append((resistor, led, "high"))
    return matches


def _explain_opamp(components):
    opamp = next((c for c in components if c["type"] == "OPAMP"), None)
    if opamp is None:
        return None
    vcc_net = _pin_net(opamp, OPAMP_POSITIVE_PINS)
    gnd_net = _pin_net(opamp, OPAMP_NEGATIVE_PINS)
    in_plus = _pin_net(opamp, OPAMP_NONINV_PINS)
    in_minus = _pin_net(opamp, OPAMP_INV_PINS)
    out_net = _pin_net(opamp, OPAMP_OUT_PINS)
    reject_reason = "缺少运放供电与反馈网络，且输入网络未闭合，无法匹配任何已知拓扑，请人工检查。"
    if not (vcc_net and gnd_net and in_plus and in_minus and out_net):
        return _reject(reject_reason)
    feedback = resistors_between(components, out_net, in_minus)
    ground = resistors_between(components, in_minus, gnd_net)
    input_src = any(
        c is not opamp
        and c["type"] not in {"R", "C"}
        and in_plus in c.get("pins", [])
        and gnd_net in c.get("pins", [])
        for c in components
    )
    if not feedback or not ground or not input_src:
        return _reject(reject_reason)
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
            {"ref": vcc_net, "role": "电源正", "reason": "运放正电源引脚"},
            {"ref": gnd_net, "role": "电源地", "reason": "运放负电源/参考地"},
        ],
    }


def _explain_decoder(components):
    decoder = next((c for c in components if c["type"] == "74HC138"), None)
    if decoder is None:
        return None
    vcc_net = _pin_net(decoder, OPAMP_POSITIVE_PINS)
    gnd_net = _pin_net(decoder, OPAMP_NEGATIVE_PINS)
    if not (vcc_net and gnd_net):
        return _reject("译码器缺少供电与输出回路，无法匹配 74HC138 驱动 LED 拓扑，请人工检查。")
    output_pins = []
    for entry in _pin_entries(decoder):
        name_norm = _norm(entry["name"])
        if DECODER_OUT_RE.match(name_norm) and entry["net"]:
            output_pins.append((entry["name"], entry["net"]))
    pairs = []
    used_leds = set()
    for pin_name, output_net in output_pins:
        for resistor, led, mode in _pair_led(components, output_net, vcc_net, gnd_net):
            if led["ref"] in used_leds:
                continue
            used_leds.add(led["ref"])
            pairs.append((pin_name, resistor, led, mode))
    if not pairs:
        return _reject("译码器输出缺少限流电阻或 LED 回路，无法匹配已知拓扑，请人工检查。")
    limit = sorted({r["ref"]: r for _, r, _, _ in pairs}.values(), key=lambda c: c["ref"])
    leds = sorted({d["ref"]: (d, pin_name, mode) for pin_name, _, d, mode in pairs}.values(), key=lambda item: item[0]["ref"])
    comps = [
        {"ref": decoder["ref"], "role": "3-8 译码器", "reason": "A/B/C 选择输入，Y0~Y7 低有效输出"},
    ]
    for r in limit:
        comps.append({"ref": r["ref"], "role": "限流电阻", "reason": "限制 LED 电流，防止过流"})
    for led, pin_name, mode in leds:
        level = "低" if mode == "low" else "高"
        comps.append({"ref": led["ref"], "role": "输出指示 LED", "reason": f"{pin_name} 输出为{level}时点亮"})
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