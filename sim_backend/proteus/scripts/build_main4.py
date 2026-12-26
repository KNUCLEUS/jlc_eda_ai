"""主干道单方向三状态：25 -> 03 -> 23 -> 25
状态机改用 74LS160：CLK = 1Hz 时钟，ENP/ENT = "计数==01" 的电平（电平而非窄脉冲）。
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
OUT = str(HERE / "build" / "t_states4.pdsprj")
pathlib.Path(OUT).parent.mkdir(parents=True, exist_ok=True)

c = Circuit(template_project=TPL)
for d in ("CLOCK", "74LS160", "74LS192", "74LS138", "74LS153", "74LS48",
          "74LS30", "74LS08", "74LS04", "7SEG-COM-CATHODE"):
    try:
        c.import_device(d)
    except Exception:
        pass


def place(ref, dev, val=None):
    c.add(dev, ref, val or dev, 0, 0)


def net(n, *ps):
    for x in ps:
        c.add_terminal("label", n, pin=tuple(x.split(".")))


def vcc(*ps):
    for x in ps:
        c.add_terminal("power", "VCC", pin=tuple(x.split(".")))


def gnd(*ps):
    for x in ps:
        c.add_terminal("ground", "GND", pin=tuple(x.split(".")))


place("V1", "CLOCK", "2Hz")

# ---- 状态机 74LS160：时钟 2Hz，ENP 使能，三状态（0,1,2）----
place("U2", "74LS160")
place("U14", "74LS04")     # Q0&Q1 → 取反 → MR
place("U15", "74LS08")
place("U17", "74LS04")     # ==01 取反 → ENP/ENT
net("CLK", "V1.*", "U2.CLK")
vcc("U2.LOAD")
gnd("U2.D0", "U2.D1", "U2.D2", "U2.D3")
net("Q0", "U2.Q0", "U3.A")
net("Q1", "U2.Q1", "U3.B")
net("Q2", "U2.Q2", "U14.A")
net("MR2", "U14.Y", "U2.MR")        # 计到 4 时清零（四状态）

# ---- 译码 ----
place("U3", "74LS138")
gnd("U3.C", "U3.E2", "U3.E3")
vcc("U3.E1")
for i in range(4):
    net(f"S{i}", f"U3.Y{i}")

# ---- 预置数：S0=25 S1=03 S2=23 ----
PRE = {"T0": [0, 0, 0, 0], "T1": [1, 0, 1, 0],
       "U0": [1, 1, 1, 0], "U1": [0, 1, 1, 0],
       "U2": [1, 0, 0, 0], "U3": [0, 0, 0, 0]}
bits = list(PRE)
for k in range(3):
    ref = f"U{4 + k}"
    place(ref, "74LS153")
    gnd(f"{ref}.1E", f"{ref}.2E")
    net("Q0", f"{ref}.A")
    net("Q1", f"{ref}.B")
    for ch in (1, 2):
        bit = bits[k * 2 + (ch - 1)]
        for st in range(4):
            (vcc if PRE[bit][st] else gnd)(f"{ref}.{ch}X{st}")
        net(f"B_{bit}", f"{ref}.{ch}Y")

# ---- 倒计时 ----
place("U7", "74LS192")
place("U8", "74LS192")
net("CLK", "U7.DN")
for i in range(4):
    net(f"B_U{i}", f"U7.D{i}")
for i in range(2):
    net(f"B_T{i}", f"U8.D{i}")
gnd("U8.D2", "U8.D3", "U7.MR", "U8.MR")
vcc("U7.UP", "U8.UP")
net("DN", "U7.TCD", "U8.DN")

# ---- 显示 ----
for cref, sref, dref in (("U8", "DS1", "U9"), ("U7", "DS2", "U10")):
    place(dref, "74LS48")
    place(sref, "7SEG-COM-CATHODE", "7SEG")
    for i in range(4):
        net(f"{cref}_Q{i}", f"{cref}.Q{i}", f"{dref}.{'ABCD'[i]}")
    vcc(f"{dref}.BI/RBO", f"{dref}.RBI", f"{dref}.LT")
    for seg in "ABCDEFG":
        net(f"{dref}_{seg}", f"{dref}.Q{seg}", f"{sref}.{seg}")
    gnd(f"{sref}.COM")

# 状态号显示
place("U16", "74LS48")
place("DS3", "7SEG-COM-CATHODE", "7SEG")
net("Q0", "U16.A")
net("Q1", "U16.B")
gnd("U16.C", "U16.D")
vcc("U16.BI/RBO", "U16.RBI", "U16.LT")
for seg in "ABCDEFG":
    net(f"U16_{seg}", f"U16.Q{seg}", f"DS3.{seg}")
gnd("DS3.COM")

# ---- 检测 ----
for ci, cref in enumerate(("U7", "U8")):
    for i in range(4):
        inv = f"U2{ci * 4 + i}"
        place(inv, "74LS04")
        net(f"{cref}_Q{i}", f"{inv}.A")
        net(f"n{cref}_Q{i}", f"{inv}.Y")

place("U11", "74LS30")      # 全零
for i in range(4):
    net(f"nU7_Q{i}", f"U11.{'ABCD'[i]}")
    net(f"nU8_Q{i}", f"U11.{'EFGH'[i]}")
net("Z0_L", "U11.Y")

place("U12", "74LS30")      # ==01
net("U7_Q0", "U12.A")
net("nU7_Q1", "U12.B")
net("nU7_Q2", "U12.C")
net("nU7_Q3", "U12.D")
for i in range(4):
    net(f"nU8_Q{i}", f"U12.{'EFGH'[i]}")

# ==01 取反 → ENP/ENT（在 01 那一拍允许状态机前进）
net("EN", "U12.Y", "U17.A")
net("EN2", "U17.Y", "U2.ENP", "U2.ENT")

# ---- 装载 ----
place("U13", "74LS08")
net("Z0_L", "U13.A")
vcc("U13.B")
net("PL", "U13.Y", "U7.PL", "U8.PL")

# ---- 排版 ----
slots = []
for part in c.components():
    pins = c.pins(part["ref"])
    xs = [p["position"][0] for p in pins]
    ys = [p["position"][1] for p in pins]
    slots.append([part["ref"], max(xs) - min(xs) + 1_500_000,
                  max(ys) - min(ys) + 4 * MM, min(xs), max(ys)])
slots.sort(key=lambda s: -s[1])
x, y, row_h = -160 * MM, 95 * MM, 0
for ref, w, h, minx, maxy in slots:
    if x + w > 160 * MM:
        x = -160 * MM
        y -= row_h + 8 * MM
        row_h = 0
    c.move(ref, int(x - minx), int(y - maxy))
    x += w + 6 * MM
    row_h = max(row_h, h)

c.save(OUT, title="main 3-state clocked", overwrite=True)
print("saved", OUT, "parts:", len(c.components()))
