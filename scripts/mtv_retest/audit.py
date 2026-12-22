from pathlib import Path
import csv,sys,json,math,re
from collections import defaultdict
from lxml import etree as E
from PIL import Image, ImageColor
import numpy as np
sys.path[:0]=['scripts','temp/tool_tasks/20261220-matrix/pylib']
import compare_itol_heatmap as itol
from Bio import Phylo
from matplotlib.colors import LinearSegmentedColormap,Normalize,to_hex
b=Path("logs/tool_tasks/20261221-retest")
def rows(f):
    with (b/f).open(encoding='utf-8-sig') as h:return list(csv.DictReader(h,delimiter='\t'))
def save(f,header,items):
    with (b/f).open('w',newline='',encoding='utf8') as h:
        w=csv.writer(h,delimiter='\t',lineterminator='\n')
        w.writerow(header.split()); w.writerows(items)
bird=Path("src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk")
ref=Phylo.read(bird,'newick')
notes={n.name:'AB'[i%2] for i,n in enumerate(ref.get_terminals())}
save('bird-groups.tsv','taxon group',notes.items())
ref.prune('Ciconiiformes')
def branches(tree):
    d=defaultdict(float)
    for n in tree.find_clades():
        if n!=tree.root:d[tuple(sorted(x.name for x in n.get_terminals()))]+=n.branch_length
    return d
truth=branches(ref)
target=('Tinamiformes',)
def assess(tree,tol):
    z=branches(tree)
    tips=[n.name for n in tree.get_terminals()]
    intact=z.keys()==truth.keys() and len(set(tips))==len(tips)==22
    err=max([abs(z[k]-v) for k,v in truth.items() if k!=target]) if intact else None
    actual=z.get(target,0)
    matched=len(set(tips)&set(notes))
    checks=(intact and err<1e-8, abs(actual-20.8)<=tol, True, intact and matched==22)
    return [len(tips),actual,err,matched,*map(int,checks),sum(checks)]
assert assess(ref,1e-8)[-1]==3
assert assess(Phylo.read(bird,'newick'),1e-8)[-1]<4
receipt=[]
for f in [*(f'mtv-{i}.nwk' for i in range(1,4)),*(f'tv/t4-{i}/treeviewer-edited.nwk' for i in range(1,4)),*(f'ete/edit{i}.nwk' for i in range(3)),'combined/combined.nwk','web/pruned.nwk','regular/ape.nwk']:
    receipt.append([f,*assess(Phylo.read(b/f,'newick'),1e-8)])
    print(receipt[-1])
save('check-bird.tsv','file tips Tinamiformes max_other_error matched subset target reread join passed',receipt)
assert [row[-1] for row in receipt]==[4]*9+[3,3,4]
tracks={a.pop('gene'):a for a in rows('cyp57-tracks.tsv')}
fields=list(next(iter(tracks.values())))
cmap=LinearSegmentedColormap.from_list('heat',['#2166AC','#FFFFFF','#B2182B'])
norm=Normalize(0,12.2845)
cells=[]
def info(el,att):
    while el is not None:
        if el.get(att):return el.get(att)
        el=el.getparent()
def position(e,tool):
    if tool=='ETE':return tuple(map(float,info(e,'transform').strip('matrix()').split(',')[-2:]))
    return float(e.get('x')),float(e.get('y'))
for variant in ('base','data'):
    inputs={a.pop('name'):a for a in rows('cyp57-'+('input' if variant=='base' else 'updated')+'.tsv')}
    fixed={(a['gene'],a['tissue']):a['after'][:7] for a in rows('yy-exact-cell-changes.tsv')} if variant=='data' else {}
    for tool,src in [('MTV','yy-reopened.svg' if variant=='base' else 'yy-data-1.svg'),('ETE','ete/'+variant+'.svg'),('iTOL','web/'+('cyp57' if variant=='base' else 'updated')+'.svg')]:
        r=E.parse(str(b/src))
        if tool=='iTOL':
            actual=itol.heatmap_cells(b/src)
            names={float(itol.START.match(g.find('{*}path').get('d'))[2]):g.find('{*}text').text for g in r.find(".//*[@id='treeHolder']") if g.find('{*}text') is not None}
            for col,group in enumerate(list(r.find(".//*[@id='datasetHolder']"))[:3]):
                for e in group:
                    y=float(itol.START.match(e.get('d'))[2])-15
                    actual[names[y],fields[col]]=e.get('fill')
        else:
            labels=sorted((position(e,tool)[1],e.text) for e in r.iter('{*}text') if e.text in tracks)
            rects=defaultdict(list)
            for e in r.iter('{*}rect'):
                if e.get('width')=='14':
                    x,y=position(e,tool)
                    rects[y].append((x,info(e,'fill')))
            assert len(labels)==len(rects)==57
            actual={}
            for (_,gene),y in zip(labels,sorted(rects)):
                assert len(rects[y])==11
                for key,(_,color) in zip(fields,sorted(rects[y])):actual[gene,key]=color
        assert len(actual)==627
        delta=[]
        for (gene,key),color in sorted(actual.items()):
            expected=fixed.get((gene,key),tracks[gene][key][:7])
            if tool=='ETE' and key in fields[3:]:expected=to_hex(cmap(norm(float(inputs[gene][key]))))
            if tool=='iTOL' and key in fields[3:]:
                v=float(inputs[gene][key])/6.14225-1
                end=(33,102,172) if v<=0 else (178,24,43)
                expected='#%02x%02x%02x'%tuple(round(255+abs(v)*(x-255)) for x in end)
            err=max(abs(a-c) for a,c in zip(ImageColor.getrgb(expected),ImageColor.getrgb(color)))
            delta.append(err)
            cells.append([tool,variant,gene,key,expected,color,err,int(err<=(3 if tool=='iTOL' and key in fields[3:] else 0))])
        print(tool,variant,max(delta),sum(d>3 for d in delta))
save('check-cells.tsv','tool variant gene field expected observed max_channel_error pass',cells)
summary=[]
for name,v in json.loads((b/'heat/observations.json').read_text()).items():
    if 'labels' in v:summary.append(['Heat-tree',name,len({a[0] for a in v['labels']}&(notes.keys() if name in ['bird','control'] else tracks.keys()))])
    if name=='control':
        bygroup={k:{color for label,color,width in v['labels'] if notes.get(label)==k} for k in ['A','B']}
        print('Control colours',bygroup)
        assert bygroup['A'].isdisjoint(bygroup['B']) and all(len(g)==1 for g in bygroup.values())
for name,db in [('cyp',tracks),('bird',notes),('control',notes)]:
    r=E.parse(str(b/('web/tv2-'+name+'.svg')))
    summary.append(['tvBOT',name,len({''.join(e.itertext()) for e in r.iter('{*}text')}&db.keys())])
print(summary)
save('check-labels.tsv','tool variant matched',summary)
pixels=[]
for tool,base,fmt in [('MTV','yy-editor','yy-reopened-{}'),('ggtree','regular/gg-base','regular/gg-reopen{}')]:
    for i in range(1,4):
        a,c=[np.array(Image.open(b/(f+'.png')).convert('RGB'),dtype=int) for f in (base,fmt.format(i))]
        err=abs(a-c)
        pixels.append([tool,i,int((err.max(axis=2)>0).sum()),int(err.max()),a.shape[0]*a.shape[1]])
print(pixels)
save('check-pixels.tsv','tool trial unequal_pixels max_channel_error pixels',pixels)
assert all(x[-1] for x in cells)

