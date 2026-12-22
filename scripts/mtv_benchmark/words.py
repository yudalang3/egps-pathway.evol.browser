from matrix import *
from zipfile import ZipFile
from lxml import etree as E
from docx.oxml.ns import qn
for name in ('main','supplement'):
 r=E.fromstring(ZipFile(next(src.glob('MTV*'+name+'*docx'))).read('word/document.xml'))
 for i,p in enumerate(r.find(qn('w:body')).findall(qn('w:p'))):
  s=''.join(t.text or '' for t in p.iter(qn('w:t')))
  if any(k in s for k in ['software','comparison','Table S','FigTree','Table 1','TreeViewer','tool task','iTOL','cross-tool','Table S1']):print(i,s[:109])
  if i in [35,82] and name=='main':
   print(E.tostring(p,encoding='unicode').split('<w:pPr>')[-1][:310])
 for a in r.iter(qn('wp:docPr')):
  if '3' in a.get('name','') and name=='main':print(str(a.attrib)[:220])

