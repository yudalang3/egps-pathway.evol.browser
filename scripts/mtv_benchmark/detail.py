from pathlib import Path
from lxml import etree as E
from zipfile import ZipFile
import json
b=Path("logs/tool_tasks/20261221-final")
for f in ['yy-reopened.svg','ete/base.svg','regular/gg-circle.svg','regular/gg-base.svg']:
 r=E.parse(str(b/f))
 for tag in ['text','rect','path'] if 'gg-' not in f else ['path']:
  a=[e for e in r.iter('{*}'+tag) if (tag!='text' or e.text=='CYP51A1') and (tag!='rect' or e.get('width')=='14') and (tag!='path' or e.get('stroke-width'))]
  for e in a[-3:] if tag=='path' else a[:1]: print(f,str(e.attrib)[:158],str(e.get('d'))[-49:],str(e.getparent().attrib)[-85:])
for f in Path('manuscripts/ydl_curated_20261215').glob('MTV*.docx'):
 r=E.fromstring(ZipFile(f).read('word/document.xml'))
 for i,p in enumerate(r.find('.//{*}body').findall('{*}p')):
  s=''.join(t.text or '' for t in p.iter('{*}t'))
  if ('main' in f.name and i in [35,82,147,148]) or ('supp' in f.name and ('Table' in s or 'table' in s or 'Fig. 3' in s)):print(i,s if i==147 else s[:100],len(list(p.iter('{*}ins'))))
print([(k,len(v['labels']),v['labels'][0]) for k,v in json.loads((b/'heat/observations.json').read_text()).items() if 'labels' in v and v['labels']])

