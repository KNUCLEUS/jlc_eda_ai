# -*- coding: utf-8 -*-
import sys
from docx import Document
sys.stdout.reconfigure(encoding='utf-8')
p = r'C:\Users\KUNCLEUS\xwechat_files\wxid_5b27fkxrq8pq22_c8f8\msg\file\2026-12\《电路分析实验》指导书.docx'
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
