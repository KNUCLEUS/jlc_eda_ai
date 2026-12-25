#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L1 structural check for a NI Multisim .ms14 file (read-only).

Usage: python verify_multisim.py FILE [--json]
Exit code 0 iff check_file(...).problems is empty. Warnings are printed/reported
unchanged; a warning-free file is NOT required and must not be claimed falsely.
"""
import argparse, json, os, sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
for _p in (_REPO / "sim_backend" / "multisimforge", os.environ.get("MULTISIMFORGE_PATH", "")):
    if _p and Path(_p).is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from multisimforge.check import check_file


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        d = check_file(a.file)
    except Exception as exc:
        print(json.dumps({"file": a.file, "error": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 2
    out = {"file": str(Path(a.file).resolve()), "problems": len(d["problems"]),
           "warnings": len(d["warnings"]), "crossings": d["crossings"], "nets": len(d["nets"]),
           "problem_messages": d["problems"][:50], "warning_messages": d["warnings"][:50]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("FILE", out["file"])
        print("problems", out["problems"], "warnings", out["warnings"],
              "crossings", out["crossings"], "nets", out["nets"])
        for x in out["problem_messages"]:
            print("  P", x)
        for x in out["warning_messages"]:
            print("  W", x)
    return 0 if not d["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
