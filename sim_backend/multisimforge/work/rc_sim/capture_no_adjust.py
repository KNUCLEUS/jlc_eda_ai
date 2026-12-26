# -*- coding: utf-8 -*-
"""Capture one Multisim run WITHOUT the automatic sim_time adjustment.
Usage: python capture_no_adjust.py <ms14> <outdir>
"""
import sys, json
from multisimforge import capture

src, outdir = sys.argv[1], sys.argv[2]
# The stock capture() retimes and reruns when the coloured-trace coverage is low.
# For impulse-like waveforms most of the trace sits on the zero line, so that
# heuristic fires and the second run shows only the tail.  For this one manual
# timing case we disable the heuristic and use exactly the sim_time in the file.
capture.scope_coverage = lambda img: 1.0
r = capture.capture(src, outdir, timeout=150)
print(json.dumps({k: r.get(k) for k in ['images', 'scope_coverage', 'sim_time_adjusted', 'run_id', 'status', 'warnings']}, ensure_ascii=True))
