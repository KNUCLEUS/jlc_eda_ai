# -*- coding: utf-8 -*-
"""Turn the auto-captured black-background scope screens into white-background versions
(same effect as the Multisim scope '反向' button); colored traces stay red/blue."""
from PIL import Image
import numpy as np, os, glob

SRC = os.environ.get('RC_SCOPE_DIR', os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SRC, 'white')
os.makedirs(OUT, exist_ok=True)

srcs = sorted(glob.glob(os.path.join(SRC, 'cap2_*', '*_XSC1.png')))
for s in srcs:
    a = np.array(Image.open(s).convert('RGB')).astype(np.int16)
    # find the black plot area start row (rows with a large dark fraction)
    dark = (a.max(axis=2) < 60)
    frac = dark.mean(axis=1)
    rows = np.nonzero(frac > 0.5)[0]
    y0 = int(rows.min())
    sub = a[y0:]
    mx = sub.max(axis=2); mn = sub.min(axis=2)
    sat = (mx - mn) > 35
    # gray pixels (background, grid, text in plot) -> invert ; colored traces keep
    out = sub.copy()
    gray = ~sat
    out[gray] = 255 - sub[gray]
    out = np.clip(out, 0, 255).astype(np.uint8)
    res = a.astype(np.uint8).copy()
    res[y0:] = out
    im = Image.fromarray(res)
    name = os.path.basename(s).replace('_XSC1.png', '_white_XSC1.png')
    im.save(os.path.join(OUT, name))
    print('saved', name, im.size, 'y0', y0)
