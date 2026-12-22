from audit import *
from check_desktop_tool_tasks import normalized
before=normalized(b/'treeviewer/cyp57-before.svg')
for suffix in ('','2','3'):
    assert before==normalized(b/f'treeviewer/cyp57-reopened{suffix}.svg')
for tag in ('input','updated'):
    tp={d['name']:d for d in rows(f'tp-{tag}/human_cyp57_bionj_annotated.tsv')}
    assert len(tp)==113
    for a in rows('cyp57-'+tag+'.tsv'):
        for col in fields:
            out=tp[a['name']][col]
            assert out==a[col] if col in fields[:3] else float(out)==float(a[col])
for name in ['MTV','iTOL','ETE']:
    data=[{(g,c):obs for tool,tag,g,c,_,obs,*_ in cells if tool==name and tag==v} for v in ('base','data')]
    assert {key for key,v in data[0].items() if v!=data[1][key]}==set(fixed)
assert len(rows('ggtree-trials.tsv'))==12 and all(x['status']=='verified' for x in rows('ggtree-trials.tsv'))
anchors=[]
for variant in ['base','data','circle','portrait']:
    r=E.parse(str(b/('regular/gg-'+variant+'.svg')))
    paths=list(r.iter('{*}path'))
    head,=[i for i,p in enumerate(paths) if p.get('fill')=='rgb(0%, 0%, 0%)' and p.get('stroke-linecap')=='butt' and p.get('stroke-width')=='1.066978' and ' Z ' in p.get('d')]
    def points(p):
        a=[float(v)/.75 for v in re.findall(r'-?\d+(?:\.\d+)?',p.get('d'))]
        return list(zip(a[::2],a[1::2]))
    for rec in rows('regular/ggtree-device-anchors.tsv'):
        if rec['variant']!=variant:continue
        obj=rec['object']
        target=[float(rec[k]) for k in ('expected_x','expected_y')]
        if obj=='text':err=float(rec['error_px'])
        else:
            p=paths[head+(-1 if obj=='arrow' else 1)]
            assert p.get('stroke-width')=='1.066978' and p.get('stroke')=='rgb(0%, 0%, 0%)'
            xy=points(p)
            err=math.dist(xy[-1] if obj=='arrow' else xy[0],target)
            if obj=='arrow':assert points(paths[head])[1]==xy[-1]
        anchors.append([variant,obj,err,int(err<=1)])
print(anchors)
save('gg-checked.tsv','variant object error_px retained',anchors)
assert [sum(row[-1] for row in anchors if row[0]==v) for v in ('data','circle','portrait')]==[3,1,2]
controls=[]
def track_ok(values):return len(values)==57 and all(values.get(g)==v['Clan'] for g,v in tracks.items())
a={g:v['Clan'] for g,v in tracks.items()}
assert track_ok(a)
a['wrong']=a.pop('CYP51A1')
controls.append(['wrong_tip',not track_ok(a)])
controls.append(['missing_track',not track_ok({})])
controls.append(['shift_1.01_px',math.dist((0,0),(0,1.01))>1])
controls.append(['annotation_only',receipt[9][-1]==3])
controls.append(['unchanged_full_tree',assess(Phylo.read(bird,'newick'),1e-8)[-1]!=4])
assert all(r[1] for r in controls)
save('negative-controls.tsv','case rejected',controls)
scene=[]
for file in ['yy-reopened.svg','web/cyp57.svg','ete/base.svg','regular/gg-base.svg','figtree-base.svg','treeviewer/cyp57-tracks.svg','heat/base.svg','web/tv2-cyp.svg']:
    root=E.parse(str(b/file)).getroot()
    names=[''.join(e.itertext()).strip() for e in root.iter('{*}text')]
    xml=E.tostring(root,encoding='unicode').lower()
    cats=[row['label'] for row in rows('cyp57-colours.tsv') if row['group']!='Expression']
    scene.append([file,root.get('width'),root.get('height'),root.get('viewBox'),sum(any(d['name'] in v for v in names) for d in rows('clades.tsv')),sum(any(cat in v for v in names) for cat in cats),sum(c in xml for c in ['#dbe8fc','#fcefd6'])])
print(scene)
save('scene.tsv','file width height viewBox MRCA_text category_text range_hex',scene)

