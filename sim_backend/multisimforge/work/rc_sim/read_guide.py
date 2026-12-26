# -*- coding: utf-8 -*-
import os
import sys
from docx import Document
sys.stdout.reconfigure(encoding='utf-8')
p = os.environ.get('GUIDE_DOCX', os.path.join(os.path.dirname(os.path.abspath(__file__)), '《电路分析实验》指导书.docx'))
d = Document(p)
print('paras', len(d.paragraphs), 'tables', len(d.tables), 'sections', len(d.sections))
for i, para in enumerate(d.paragraphs):
    t = para.text.strip()
    if t:
        print('P%-3d [%s] %s' % (i, para.style.name, t[:2000]))
for ti, tb in enumerate(d.tables):
    print('==== TABLE', ti, len(tb.rows), len(tb.columns))
    for r in tb.rows:
        print(' | '.join(c.text.replace('\n', ' / ')[:500] for c in r.cells))
