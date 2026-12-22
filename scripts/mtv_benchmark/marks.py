from pathlib import Path
from lxml import etree as E
import re,math,csv
b=Path('logs/tool_tasks/20261221-final')
for v in ('base','circle','portrait'):
 r=E.parse(str(b/('regular/gg-'+v+'.svg')))
 for rec in csv.DictReader(open(b/'regular/ggtree-device-anchors.tsv'),delimiter='\t'):
  if rec['variant']!=v or rec['object']=='text':continue
  target=[float(rec[k]) for k in ('x','y')]
  for i,e in enumerate(r.iter('{*}path')):
   if not e.get('stroke-width'):continue
   vals=[float(x)/.75 for x in re.findall(r'-?\d+(?:\.\d+)?',e.get('d'))]
   if len(vals)>1 and min(math.dist(t,target) for t in zip(vals[::2],vals[1::2]))<2:
    print(v,rec['object'],i,e.get('stroke'),e.get('stroke-width'),e.get('d')[:43],e.get('d')[-34:])

