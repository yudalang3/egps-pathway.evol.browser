from pathlib import Path
import os, csv, sys
os.environ['QT_QPA_PLATFORM']='offscreen'
import ete4
from ete4 import Tree
from ete4.treeview import RectFace,TextFace,TreeStyle
from matplotlib.colors import LinearSegmentedColormap,to_hex,Normalize
base=Path('logs/tool_tasks/20261221-retest')
dest=base/'ete'
dest.mkdir(exist_ok=True)
bird=Path('src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk')
print(ete4.__version__,flush=True)
for i in range(3 if 'base' in sys.argv else 0):
    t=Tree(bird.read_text().strip(),parser=1)
    t.prune([n for n in t.leaf_names() if n!='Ciconiiformes'], preserve_branch_length=True)
    assert len(t)==22 and t['Tinamiformes'].dist==21.8
    t['Tinamiformes'].dist=20.8
    (dest/f'edit{i}.nwk').write_text(t.write(parser=1))
def read(f):
    with (base/f).open() as h:return list(csv.DictReader(h,delimiter='\t'))
palette={(row['group'],row['label']):row['colour'][:7] for row in read('cyp57-colours.tsv') if row['group']!='Expression'}
cmap=LinearSegmentedColormap.from_list('heat',['#2166AC','#FFFFFF','#B2182B'])
normalize=Normalize(0,12.2845)
for variant in sys.argv[1:]:
    t=Tree(Path('data/case_study/human_cyp57/human_cyp57_bionj.nwk').read_text().strip(),parser=1)
    records={row['name']:row for row in read('cyp57-updated.tsv' if variant=='data' else 'cyp57-input.tsv')}
    fields=list(next(iter(records.values())))[1:]
    style=TreeStyle()
    style.mode='c' if variant=='circle' else 'r'
    for n in t.leaves():
        for i,key in enumerate(fields):
            v=records[n.name][key]
            color=palette[key,v] if i<3 else to_hex(cmap(normalize(float(v))))
            n.add_face(RectFace(14,14,color,color),column=i,position='aligned')
    for i,key in enumerate(fields):
        head=TextFace(key,fsize=8)
        head.rotation=90
        style.aligned_header.add_face(head,i)
    for row,bg in zip(read('clades.tsv'),['#DBE8FC','#FCEFD6']):
        n=t.common_ancestor([row['first'],row['last']])
        assert len(n)==int(row['count'])
        n.img_style['bgcolor']=bg
        n.add_face(TextFace(row['name']),0,position='branch-top')
    for (field,key),color in palette.items():
        style.legend.add_face(TextFace(field+' '+key,fgcolor=color),0)
    for val in [0,6.14225,12.2845]:
        style.legend.add_face(TextFace('GTEx '+str(val),fgcolor=to_hex(cmap(normalize(val)))),1)
    w,h=(1400,1600) if variant=='portrait' else (1600,1400)
    t.render(str(dest/(variant+'.svg')),w=w,h=h,units='px',tree_style=style)
    print(variant,len(t),flush=True)
