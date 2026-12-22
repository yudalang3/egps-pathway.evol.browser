from zipfile import ZipFile
from pathlib import Path
from urllib.request import urlretrieve
import hashlib
dest=Path('temp/tool_tasks/20261221-retest/ete4_treeprofiler.zip')
urlretrieve('https://github.com/etetoolkit/ete/archive/refs/heads/ete4_treeprofiler.zip',dest)
z=ZipFile(dest)
work=Path.home()/'.cache/mtv_20261220/tp'
n=0
for f in z.namelist():
    p=work/f.partition('/')[2]
    if f.endswith('.py') and p.is_file() and '/ete4/' in f:
        assert p.read_bytes()==z.read(f), f
        n+=1
assert n>10
print(z.comment.decode(),n,'installed Python sources match',hashlib.sha256(dest.read_bytes()).hexdigest())

