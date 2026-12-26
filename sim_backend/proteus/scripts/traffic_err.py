"""Run the traffic simulation and capture any Proteus error dialog text."""
import os, sys, pathlib, time, subprocess, ctypes as c
from ctypes import wintypes as w

VENDOR = pathlib.Path(__file__).resolve().parent.parent / "vendor"
sys.path.insert(0, str(VENDOR))
import proteus_native as native
from PIL import ImageGrab

PROTEUS_HOME = pathlib.Path(os.environ.get("PROTEUS_HOME", r"C:\Proteus 8 Professional"))
PDS = str(PROTEUS_HOME / "BIN" / "PDS.EXE")
PROJ = sys.argv[1]
OUT = sys.argv[2]

p = subprocess.Popen([PDS, PROJ])
stem = PROJ.split("\\")[-1].replace(".pdsprj", "")
main = None
for _ in range(150):
    for r in native.windows(p.pid):
        if native.u.GetMenu(r["hwnd"]) and r["title"].startswith(stem):
            main = r
    if main:
        break
    time.sleep(0.7)

items = [i for i in native.menus(native.u.GetMenu(main["hwnd"])) if i["path"] == "调试(D)/运行仿真"]
native.u.PostMessageW(main["hwnd"], 0x111, items[0]["command_id"], 0)
time.sleep(4)

for r in native.windows(p.pid):
    if r["cls"] == "#32770" or "错误" in r["title"] or "Error" in r["title"]:
        print("DIALOG:", r["title"])
        for ch in r["children"]:
            if ch["title"]:
                print("   ", ch["cls"], ch["control_id"], repr(ch["title"])[:300])

img = ImageGrab.grab(window=main["hwnd"])
img.save(OUT)
print("saved", OUT)
time.sleep(1)
p.terminate()
try:
    p.wait(timeout=10)
except Exception:
    p.kill()
