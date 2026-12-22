from pathlib import Path
import csv,hashlib,tarfile,zipfile,re,math
from lxml import etree as E
from shutil import copy2
sw=Path('manuscripts/MTV_benchmark_20261221_v10/software')
temp=Path('temp/tool_tasks/20261221-retest/smoke')
evidence=Path('logs/tool_tasks/20261221-retest/smoke')
evidence.mkdir(exist_ok=True)
with tarfile.open(sw/'yytree_0.1.0.tar.gz') as tar:
    bridge=tar.extractfile('yytree/inst/java/yytree-bridge.jar').read()
assert bridge==Path('rPackage/inst/java/yytree-bridge.jar').read_bytes()
for row in csv.DictReader((sw/'SHA256.csv').open(encoding='utf-8-sig')):
    assert hashlib.sha256(bridge if row['File']=='yytree-bridge.jar' else (sw/row['File']).read_bytes()).hexdigest().upper()==row['Hash']
with zipfile.ZipFile(sw/'egps-pathway.browser-0.0.1.jar') as z:
    for file in ['module/evolview/gfamily/work/listener/TreeListener.class','module/evolview/gfamily/work/gui/tree/PhylogeneticTreePanel.class','module/evolview/moderntreeviewer/gui/CreativeModeTaskPanel.class']:
        assert z.read(file)==(Path('out/production/egps-pathway.evol.browser')/file).read_bytes()
cases=[]
for f in sorted(temp.glob('*.svg')):
    root=E.parse(str(f))
    path=list(root.iter('{*}path'))[-1]
    c=[float(v) for v in re.findall(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?',path.get('d'))]
    line=list(root.iter('{*}line'))[-2]
    err=max(math.dist(pair,[float(line.get(axis+str(i))) for axis in 'xy']) for pair,i in [(c[:2],2),(c[-2:],1)])
    assert len(c)==8 and c[2:6]==[150,200,340,130] and err<.001
    cases.append([f.name,err])
    copy2(f,evidence/f.name)
assert len(cases)==14
with (evidence/'consistency.tsv').open('w',newline='') as h:
    w=csv.writer(h,delimiter='\t',lineterminator='\n')
    w.writerow(['case','opposite_endpoints_max_delta_px'])
    w.writerows(cases)
print('Module, R tarball and bridge hashes match. All 14 exported line/curve pairs share the same two anchors.')


