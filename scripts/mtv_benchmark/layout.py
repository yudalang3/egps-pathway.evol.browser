from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import fitz
from PIL import Image
import io
src=Path("manuscripts/ydl_curated_20261215")
f=src/'figures/figure_3'
root=E.parse(str(f.with_suffix('.svg')))
for g in root.iter('{*}g'):
 if g.get('id','').startswith('axes'):print(g.get('id'),''.join(g.itertext()).strip()[:66])
doc=fitz.open(f.with_suffix('.pdf'))
p=doc[0]
print(p.rect,p.get_text(clip=fitz.Rect(275,235,510,560)))
z=ZipFile(next(src.glob('MTV*main*docx')))
for n in z.namelist():
 if n.startswith('word/media/'):print(n,len(z.read(n)),z.read(n)==f.with_suffix('.jpg').read_bytes())
for file in src.glob('MTV*docx'):
 r=E.fromstring(ZipFile(file).read("word/document.xml"))
 print(file.name,[e.attrib for e in r.find('.//{*}body/{*}sectPr')][:4])
 for i,p in enumerate(r.find('.//{*}body').findall('{*}p')):
  if 'main' in file.name and i in [35,82,147,148]:
   print(i,[t.text[:17] for t in p.iter('{*}t')][-13:])
   if i==82:print(''.join(t.text for t in p.iter('{*}t')))
  if 'supp' in file.name and (i<7 or i>len(r.find('.//{*}body').findall('{*}p'))-5):print(i,''.join(t.text or '' for t in p.iter('{*}t'))[:140])

