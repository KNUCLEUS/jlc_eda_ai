"""Open the paper-size dialog, dump its controls, optionally pick a size and save."""
import os, sys, pathlib, time, subprocess, ctypes as c
from ctypes import wintypes as w

VENDOR = pathlib.Path(__file__).resolve().parent.parent / "vendor"
sys.path.insert(0, str(VENDOR))
import proteus_native as native
from PIL import ImageGrab

PROTEUS_HOME = pathlib.Path(os.environ.get("PROTEUS_HOME", r"C:\Proteus 8 Professional"))
PDS = str(PROTEUS_HOME / "BIN" / "PDS.EXE")
PROJ = sys.argv[1]
CHOICE = sys.argv[2] if len(sys.argv) > 2 else ""
SHOT = sys.argv[3] if len(sys.argv) > 3 else ""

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


def menu(path, wait=1.5):
    items = [i for i in native.menus(native.u.GetMenu(main["hwnd"])) if i["path"] == path]
    native.u.PostMessageW(main["hwnd"], 0x111, items[0]["command_id"], 0)
    time.sleep(wait)


menu("系统(Y)/设置纸张大小(S)", 2.0)
dlg = [r for r in native.windows(p.pid) if r["cls"] == "#32770"]
if not dlg:
    print("no dialog")
    sys.exit(0)
d = dlg[0]
for ch in d["children"]:
    if ch["title"] or ch["cls"] in ("Button", "ComboBox", "Edit"):
        print(f"  {ch['cls']:10s} id={ch['control_id']:<6} {ch['title']!r}")

if CHOICE:
    target = [ch for ch in d["children"]
              if ch["cls"] == "Button" and ch["title"].strip().upper() == CHOICE.upper()]
    if target:
        native.u.PostMessageW(target[0]["hwnd"], 0x00F5, 0, 0)   # BM_CLICK
        time.sleep(0.6)
        print("picked", CHOICE)
    native.u.PostMessageW(d["hwnd"], 0x111, 1, 0)                  # OK
    time.sleep(1.5)
    menu("视图(V)/查看全图", 2.0)
    if SHOT:
        ImageGrab.grab(window=main["hwnd"]).save(SHOT)
        print("shot", SHOT)
    menu("文件(F)/保存工程(S)", 1.5)

p.terminate()
try:
    p.wait(timeout=10)
except Exception:
    p.kill()
