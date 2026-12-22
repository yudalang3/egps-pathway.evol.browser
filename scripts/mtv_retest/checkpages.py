from pathlib import Path
from PIL import Image
import fitz
p=Path('temp/tool_tasks/20261221-retest')
pages=[]
for f in sorted(p.glob('*20261221*.pdf')):
    doc=fitz.open(f)
    print(f.name,len(doc))
    for i,page in enumerate(doc):
        s=page.get_text()
        if ('supplement' in f.name and i>=len(doc)-4 or 'zh' in f.name or any(t in s for t in ['MTV, ggtree with','We compared nine','Fig. 3.','Results by workflow','Figure 3.', 'Full replays'])):
            print(i+1,len(s),s[:62].replace('\n',' '),s[-52:].replace('\n',' '))
            pm=page.get_pixmap(matrix=fitz.Matrix(.64,.64))
            pages.append(Image.frombytes('RGB',(pm.width,pm.height),pm.samples))
for n in range(0,len(pages),6):
    im=Image.new('RGB',(1164,1092),'#aaa')
    for j,x in enumerate(pages[n:n+6]):im.paste(x,(j%3*388,j//3*546))
    im.save(p/f'proof{n}.jpg',quality=90)
