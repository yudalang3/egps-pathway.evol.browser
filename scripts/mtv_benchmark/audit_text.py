from pathlib import Path
from zipfile import ZipFile
import re
from lxml import etree as E
dst=Path('manuscripts/MTV_benchmark_20261221')
for f in dst.glob('*v9.docx'):
    root=E.fromstring(ZipFile(f).read('word/document.xml'))
    for i,p in enumerate(root.iter('{*}p')):
        s=''.join(t.text or '' for t in p.iter('{*}t'))
        if 'supplement' in f.name and 'Table S1.' in s:break
        if 'main' in f.name and i in [29,37,66,70]:print(i,len(list(p.iter('{*}instrText'))),[t.text[:18] for t in p.iter('{*}t')],s)
        for m in []:
            print(f.name[15:20],i,s[max(0,m.start()-24):m.start()+123])

