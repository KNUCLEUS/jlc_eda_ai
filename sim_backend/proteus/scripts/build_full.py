"""整机：双方向四相位交通灯
状态机 74LS160 由 1Hz 时钟 + ENP 使能驱动（不依赖窄脉冲）。
预置数：主干 25/03/23/03   支干 28/03/20/03
装载：PL = AND(全0检测, 全1检测)  —— 两个低有效信号用与门
"""
import os, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vendor"))
import device_library
PROTEUS_HOME = pathlib.Path(os.environ.get("PROTEUS_HOME", r"C:\Proteus 8 Professional"))
REAL = PROTEUS_HOME / "DATA" / "LIBRARY"
device_library.LIBRARY_ROOT = REAL
device_library.Library.__init__.__defaults__ = (REAL,)
from proteus_automatic_api import Circuit

MM = 100_000
TPL = str(PROTEUS_HOME / "DATA" / "SAMPLES" / "Graph Based Simulation" / "Rescap.pdsprj")
OUT = str(HERE / "build" / "traffic_spaced.pdsprj")
pathlib.Path(OUT).parent.mkdir(parents=True, exist_ok=True)

c = Circuit(template_project=TPL)
for d in ("CLOCK", "74LS160", "74LS192", "74LS138", "74LS153", "74LS48",
          "74LS30", "74LS08", "74LS04", "74LS32", "74LS02", "7SEG-COM-CATHODE",
          "RESISTOR", "LED-RED", "LED-GREEN", "LED-YELLOW"):
    try:
        c.import_device(d)
    except Exception:
        pass


def place(ref, dev, val=None):
    c.add(dev, ref, val or dev, 0, 0)
    return ref


_seen = {}
def net(n, *ps):
    for x in ps:
        if x in _seen:
            print("DUP PIN", x, "nets:", _seen[x], "->", n, flush=True)
        _seen[x] = n
        pin = tuple(x.split("."))
        placed = False
        try:
            for pp in c.pins(pin[0]):
                if pp["name"] == pin[1]:
                    dx, dy = pp["direction"]
                    off = (2.0 + (len(_seen) % 2) * 1.6) * 1_000_000
                    pos = (pp["position"][0] + dx * off, pp["position"][1] + dy * off)
                    c.add_terminal("label", n, pin=pin, position=pos,
                                   rotation=180 if dx > 0 else 0)
                    placed = True
                    break
        except Exception:
            placed = False
        if not placed:
            c.add_terminal("label", n, pin=pin)


def vcc(*ps):
    for x in ps:
        c.add_terminal("power", "VCC", pin=tuple(x.split(".")))


def gnd(*ps):
    for x in ps:
        c.add_terminal("ground", "GND", pin=tuple(x.split(".")))


MODULES = {
    "M": dict(base=100, presets={"T0": [0, 0, 0, 0], "T1": [1, 0, 1, 0],
                                 "U0": [1, 1, 1, 1], "U1": [0, 1, 1, 1],
                                 "U2": [1, 0, 0, 0], "U3": [0, 0, 0, 0]}),
    "S": dict(base=200, presets={"T0": [0, 0, 0, 0], "T1": [1, 0, 1, 0],
                                 "U0": [0, 1, 0, 1], "U1": [0, 1, 0, 1],
                                 "U2": [0, 0, 0, 0], "U3": [1, 0, 0, 0]}),
}

# ================= 先把所有器件放好 =================
place("V1", "CLOCK", "1Hz")
place("U2", "74LS160")
place("U3", "74LS138")
place("U14", "74LS04")
place("U53", "74LS30")
for tag, cfg in MODULES.items():
    b = cfg["base"]
    for k in range(3):
        place(f"U{b + k}", "74LS153")
    place(f"U{b + 3}", "74LS192")
    place(f"U{b + 4}", "74LS192")
    for idx in range(2):
        place(f"U{b + 5 + idx}", "74LS48")
        place(f"DS{b + idx}", "7SEG-COM-CATHODE", "7SEG")
    for i in range(8):
        place(f"U{b + 10 + i}", "74LS04")
    place(f"U{b + 20}", "74LS30")
    place(f"U{b + 21}", "74LS30")
    place(f"U{b + 27}", "74LS30")
    place(f"U{b + 28}", "74LS08")



# ================= 公共：时钟 + 状态机 + 译码 =================
net("CLK", "V1.*", "U2.CLK")
vcc("U2.LOAD")
gnd("U2.D0", "U2.D1", "U2.D2", "U2.D3")
net("Q0", "U2.Q0", "U3.A")
net("Q1", "U2.Q1", "U3.B")
net("Q2", "U2.Q2", "U14.A")
net("MR2", "U14.Y", "U2.MR")
gnd("U3.C", "U3.E2", "U3.E3")
vcc("U3.E1")
for i in range(4):
    net(f"S{i}", f"U3.Y{i}")

# ================= 每个方向 =================
for tag, cfg in MODULES.items():
    b = cfg["base"]
    pre = cfg["presets"]
    bits = list(pre)

    for k in range(3):
        ref = f"U{b + k}"
        gnd(f"{ref}.1E", f"{ref}.2E")
        net("Q0", f"{ref}.A")
        net("Q1", f"{ref}.B")
        for ch in (1, 2):
            bit = bits[k * 2 + (ch - 1)]
            for st in range(4):
                (vcc if pre[bit][st] else gnd)(f"{ref}.{ch}X{st}")
            net(f"{tag}_{bit}", f"{ref}.{ch}Y")

    units, tens = f"U{b + 3}", f"U{b + 4}"
    net("CLK", f"{units}.DN")
    for i in range(4):
        net(f"{tag}_U{i}", f"{units}.D{i}")
    for i in range(2):
        net(f"{tag}_T{i}", f"{tens}.D{i}")
    gnd(f"{tens}.D2", f"{tens}.D3", f"{units}.MR", f"{tens}.MR")
    vcc(f"{units}.UP", f"{tens}.UP")
    net(f"{tag}_DN", f"{units}.TCD", f"{tens}.DN")

    for idx, (cref, sref, dref) in enumerate(((tens, f"DS{b}", f"U{b + 5}"),
                                              (units, f"DS{b + 1}", f"U{b + 6}"))):
        for i in range(4):
            net(f"{tag}_{cref}_Q{i}", f"{cref}.Q{i}", f"{dref}.{'ABCD'[i]}")
        vcc(f"{dref}.BI/RBO", f"{dref}.RBI", f"{dref}.LT")
        for seg in "ABCDEFG":
            net(f"{tag}_{dref}_{seg}", f"{dref}.Q{seg}", f"{sref}.{seg}")
        gnd(f"{sref}.COM")

    for ci, cref in enumerate((units, tens)):
        for i in range(4):
            inv = f"U{b + 10 + ci * 4 + i}"
            net(f"{tag}_{cref}_Q{i}", f"{inv}.A")
            net(f"n{tag}_{cref}_Q{i}", f"{inv}.Y")

    z0 = f"U{b + 20}"
    for i in range(4):
        net(f"n{tag}_{units}_Q{i}", f"{z0}.{'ABCD'[i]}")
        net(f"n{tag}_{tens}_Q{i}", f"{z0}.{'EFGH'[i]}")
    net(f"{tag}_Z0_L", f"{z0}.Y")

    o1 = f"U{b + 21}"
    net(f"{tag}_{units}_Q0", f"{o1}.A")
    net(f"n{tag}_{units}_Q1", f"{o1}.B")
    net(f"n{tag}_{units}_Q2", f"{o1}.C")
    net(f"n{tag}_{units}_Q3", f"{o1}.D")
    for i in range(4):
        net(f"n{tag}_{tens}_Q{i}", f"{o1}.{'EFGH'[i]}")
    net(f"{tag}_O1_L", f"{o1}.Y")

    a1 = f"U{b + 27}"
    for i in range(4):
        net(f"{tag}_{units}_Q{i}", f"{a1}.{'ABCD'[i]}")
        net(f"{tag}_{tens}_Q{i}", f"{a1}.{'EFGH'[i]}")
    net(f"{tag}_A1_L", f"{a1}.Y")

    andz = f"U{b + 28}"
    net(f"{tag}_Z0_L", f"{andz}.A")
    net(f"{tag}_A1_L", f"{andz}.B")
    net(f"{tag}_LD", f"{andz}.Y", f"{units}.PL", f"{tens}.PL")

# ================= 状态推进使能：任一方向到 01 =================
net("M_O1_L", "U53.A")
net("S_O1_L", "U53.B")
vcc("U53.C", "U53.D", "U53.E", "U53.F", "U53.G", "U53.H")
net("EN", "U53.Y", "U2.ENP", "U2.ENT")

# ================= 排版 =================
# ================= 六路三色灯 =================
place("U70", "74LS08")
net("S2", "U70.A")
net("S3", "U70.B")
net("REDM", "U70.Y")
place("U71", "74LS08")
net("S0", "U71.A")
net("S1", "U71.B")
net("REDS", "U71.Y")
for ref, sig, dev in (("HL1", "REDM", "LED-RED"), ("HL2", "S1", "LED-YELLOW"),
                      ("HL3", "S0", "LED-GREEN"), ("HL4", "REDS", "LED-RED"),
                      ("HL5", "S3", "LED-YELLOW"), ("HL6", "S2", "LED-GREEN")):
    place(ref, dev, dev)
    place(f"R{ref}", "RESISTOR", "330R")
    vcc(f"R{ref}.1")
    net(f"{ref}_A", f"R{ref}.2", f"{ref}.A")
    net(sig, f"{ref}.K")

# 按模块图布局：左→右 时钟/状态机/译码/灯驱动，下方 选择器/计数器/译码/数码管
POS = {
    "V1":  (-250, 150), "U2": (-205, 150), "U3": (-160, 150),
    "U14": (-120, 168), "U53": (-120, 132),
    "U70": (-75, 175), "U71": (-75, 140),
    "HL1": (-25, 195), "RHL1": (-25, 205),
    "HL2": (10, 195), "RHL2": (10, 205),
    "HL3": (45, 195), "RHL3": (45, 205),
    "HL4": (-25, 120), "RHL4": (-25, 130),
    "HL5": (10, 120), "RHL5": (10, 130),
    "HL6": (45, 120), "RHL6": (45, 130),
    "U100": (-250, 45), "U101": (-205, 45), "U102": (-160, 45),
    "U200": (-250, 5),  "U201": (-205, 5),  "U202": (-160, 5),
    "U103": (-110, 45), "U104": (-65, 45),
    "U203": (-110, 5),  "U204": (-65, 5),
    "U105": (-15, 45), "DS100": (55, 45), "U106": (-15, 5), "DS101": (55, 5),
    "U205": (-15, -35), "DS200": (55, -35), "U206": (-15, -75), "DS201": (55, -75),
    "U120": (-250, -60), "U121": (-205, -60), "U127": (-160, -60), "U128": (-115, -60),
    "U220": (-250, -120), "U221": (-205, -120), "U227": (-160, -120), "U228": (-115, -120),
}
for ref, (px, pyy) in POS.items():
    try:
        pins = c.pins(ref)
    except Exception:
        continue
    xs = [p["position"][0] for p in pins]
    ys = [p["position"][1] for p in pins]
    c.move(ref, int(px * MM - min(xs)), int(pyy * MM - max(ys)))
print("block layout applied")

# ================= 自检 =================
def has(pin, *others):
    for n in c.nets():
        if pin in n:
            return all(o in n for o in others)
    return False

checks = {
    "Q0 接 160 与 138": has(("U2", "Q0"), ("U3", "A")),
    "ENP 接步进门": has(("U2", "ENP"), ("U53", "Y")),
    "MR 接 Q2 反相": has(("U2", "MR"), ("U14", "Y")),
    "主干级联": has(("U103", "TCD"), ("U104", "DN")),
    "支干级联": has(("U203", "TCD"), ("U204", "DN")),
    "主干 PL": has(("U103", "PL"), ("U104", "PL")),
    "支干 PL": has(("U203", "PL"), ("U204", "PL")),
}
ok = True
for k, v in checks.items():
    print(("  OK  " if v else "  FAIL"), k)
    ok = ok and v
print("self-check:", "PASS" if ok else "FAIL")

c.save(OUT, title="Traffic Light Controller", overwrite=True)
print("saved", OUT, "parts:", len(c.components()))
