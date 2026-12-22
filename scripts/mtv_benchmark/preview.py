import sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
files=[Path(p) for p in sys.argv[1:]]
result=Image.new("RGB",(1200,430*((len(files)+1)//2)),"white")
for i,p in enumerate(files):
    im=Image.open(p)
    im.thumbnail((595,402))
    x=i%2*600
    y=i//2*430
    result.paste(im,(x,y))
    ImageDraw.Draw(result).text((x,y+404),p.name,fill='black')
result.save("temp/tool_tasks/20261221-final/preview.jpg",quality=90)
