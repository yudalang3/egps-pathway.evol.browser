"""Measure actual exported endpoints against the independently selected tree nodes."""
from pathlib import Path
from lxml import etree as E
import math,re,csv
out=Path('logs/tool_tasks/20261221-retest')
def coords(e):
    return list(map(float,re.findall(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?',e.get('d'))))
def measure(r,targets):
    text,=[t for t in r.iter('{*}text') if t.text=='CYP57 review']
    tg=text.getparent()
    arrow=tg.getnext()
    curve=arrow.getnext()
    assert tg.get('font-size')=='18px' and arrow.get('stroke-width')=='2' and curve.get('stroke-width','1')=='1'
    assert arrow[1].get('d').endswith('Z') and 'C' in curve[0].get('d')
    marks=[(float(text.get('x')),float(text.get('y'))),coords(arrow[1])[2:4],coords(curve[0])[-2:]]
    return [math.dist(pt,[float(targets[k+'_'+axis]) for axis in 'xy']) for k,pt in zip(['text','tip','mrca'],marks)]
with (out/'yy-targets.tsv').open() as h:
    targets=list(csv.DictReader(h,delimiter='\t'))
data=[]
for target in targets:
    v=target['variant']
    for i in (1,2,3):
        file=f'yy-{v}-{i}.svg' if v!='base' else ('yy-reopened.svg' if i==1 else 'yy-editor.svg')
        if v=='base' and i==3:continue
        err=measure(E.parse(str(out/file)),target)
        data.append([v,file,*err,sum(e<=1 for e in err)])
assert len(data)==11 and all(row[-1]==3 for row in data)
with (out/'yy-svg.tsv').open('w',newline='') as h:
    w=csv.writer(h,delimiter='\t',lineterminator='\n')
    w.writerow(['variant','file','text_px','arrow_px','curve_px','retained'])
    w.writerows(data)
print('SVG checks',len(data),'maximum error',max(max(r[2:5]) for r in data))

