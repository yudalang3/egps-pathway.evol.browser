from pathlib import Path
from zipfile import ZipFile
import re,sys,collections
from lxml import etree as E
from PIL import Image,ImageChops
b=Path("logs/tool_tasks/20261221-final")
ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
for f in Path('manuscripts/ydl_curated_20261215').glob('MTV*.docx'):
    root=E.fromstring(ZipFile(f).read("word/document.xml"))
    print(f.name,len(root.findall('.//w:ins',ns)),len(root.findall('.//w:del',ns)))
    for i,p in enumerate(root.findall('.//w:body/w:p',ns)):
        s=''.join(p.xpath('.//w:t/text()',namespaces=ns))
        if re.search(r'3d|task[- ]based|T1[ ,–)]|cross-tool|task comparison|nine tools|untested|pending|verified|zero.pixel|nine-by-four',s,re.I):
            print(i,len(s),len(p.findall('.//w:instrText',ns)),s[:85],s[-170:])
for name in ['web/cyp57.svg','ete/base.svg','yy-reopened.svg','regular/gg-base.svg','regular/gg-circle.svg','regular/gg-portrait.svg']:
    root=E.parse(str(b/name)).getroot()
    print(name)
    if name.startswith('web'):
        for g in root.find(".//*[@id='datasetHolder']"):
            print(g.get('id'),len(g),str(g[0].attrib)[:124] if len(g) else '')
    elif name.startswith('ete'):
        print(collections.Counter((e.get('width'),e.get('height')) for e in root.iter('{*}rect')).most_common(4))
        for e in list(root.iter('{*}rect'))[5:7]:print(str(e.getparent().attrib)[:180])
    elif name.startswith('regular'):
        paths=[e.get("d","") for e in root.iter('{*}path') if 'stroke-width' in e.attrib]
        print(len(paths),[s[:65] for s in paths if " C " in s][-4:])
for name,other in [('ggtree-marks','ggtree-reopened'),('regular/gg-base','regular/gg-reopen1')]:
    x=ImageChops.difference(*[Image.open(b/(n+'.png')).convert("RGB") for n in (name,other)])
    print(name,x.getbbox(),sum(p!=(0,0,0) for p in x.getdata()),x.getextrema())
