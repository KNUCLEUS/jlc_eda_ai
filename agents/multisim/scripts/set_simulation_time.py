#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Set Multisim interactive simulator TMAX/TSTOP in a COPY, without touching wiring.

Usage: python set_simulation_time.py --src in.ms14 --out new.ms14 [--tmax 1e-04] [--tstop 600]
The source is read-only; --out must differ from --src. Re-run verify/audit after.
"""
import argparse, os, re, sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
for _p in (_REPO / "sim_backend" / "multisimforge", os.environ.get("MULTISIMFORGE_PATH", "")):
    if _p and Path(_p).is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from multisimforge import xmlio


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tmax", default="1e-04")
    ap.add_argument("--tstop", default="600")
    a = ap.parse_args()
    if Path(a.src).resolve() == Path(a.out).resolve():
        ap.error("--out must be a NEW file; never overwrite the validated source")
    root = xmlio.load(a.src)
    d = next(root.iter("CIITDiagram"))
    st = d.get("SimState") or ""
    n1 = st.count("TMAX:string{calculate}")
    st = st.replace("TMAX:string{calculate}", "TMAX:string{%s}" % a.tmax)
    head, sep, tail = st.partition("DEFAULT_INST_SETTINGS")
    tail, n2 = re.subn(r"TSTOP:double\{[^}]*\}", "TSTOP:double{%s}" % a.tstop, tail, count=1)
    if not sep or n2 != 1:
        raise SystemExit("could not locate DEFAULT_INST_SETTINGS/TSTOP; source unchanged")
    d.set("SimState", head + sep + tail)
    xmlio.save(root, a.out, compress=str(a.out).lower().endswith(".ms14"))
    print("TMAX replaced", n1, "TSTOP replaced", n2, "->", a.out)


if __name__ == "__main__":
    main()
