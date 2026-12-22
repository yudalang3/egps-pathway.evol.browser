from audit import *
from check_desktop_tool_tasks import normalized

def value(e):
    return ' '.join(''.join(e.itertext()).split())
def read_grid(f,tv):
    svg=E.parse(str(b/f))
    text=list(svg.iter('{*}text'))
    cols=defaultdict(list)
    if tv:
        assert len(text)==684
        for e in text:
            x,y=map(float,e.get('transform').strip('matrix()').split(',')[-2:])
            cols[round(x/10)*10].append((y,value(e)))
        order=sorted(cols)
        assert len(order)==12, [(k,len(cols[k])) for k in order]
        names=sorted(cols[order[0]])
        matrix=[sorted(cols[k]) for k in order[1:]]
    else:
        assert [value(e) for e in text if e.get('class')=='xAxis-tick-text-text-map-0']==fields
        names=[]
        for e in text:
            if e.get('class')=='leaves-text-style':
                y=float(e.getparent().getparent().get('transform').strip('translate()').split(',')[1])
                names.append((y,value(e)))
            elif e.get('class')=='text-circle-style-text-map-0':
                cols[float(e.get('x'))].append((float(e.get('y'))+float(e.getparent().get('transform').strip('translate()').split(',')[1]),value(e)))
        names.sort()
        matrix=[sorted(cols[x]) for x in sorted(cols)]
    assert len(names)==57 and {g for _,g in names}==set(tracks)
    assert len(matrix)==11
    result={}
    for key,values in zip(fields,matrix):
        for (y,g),(pos,v) in zip(names,values,strict=True):
            assert abs(y-pos)<2,(key,g,y,pos)
            result[g,key]=v
    return result
observations=[]
replays=[]
for tool,pattern,variants in [('TreeViewer','treeviewer/columns-{}.svg',['base','data']),('tvBOT','web/aligned-{}.svg',['base','data','portrait','replay1','replay2','replay3'])]:
    for v in variants:
        expected={r['name']:r for r in rows('cyp57-'+('updated' if v=='data' else 'input')+'.tsv')}
        actual=read_grid(pattern.format(v),tool=='TreeViewer')
        for (g,k),observed in actual.items():
            target=expected[g][k]
            good=observed==target if k in fields[:3] else float(observed)==float(target)
            observations.append([tool,v,g,k,target,observed,int(good)])
            assert good,observations[-1]
        if v=='base':ref=actual
        else:assert {k for k,val in ref.items() if actual[k]!=val}==(set(fixed) if v=='data' else set())
        if v.startswith('replay'):replays.append([tool,v,'name and column matched text values',627,627])
save('text-cells.tsv','tool variant gene field expected observed pass',observations)
for i in range(1,4):
    equal=np.all(np.array(Image.open(b/'figtree-base.png'))==np.array(Image.open(b/f'figtree/replay{i}.png')))
    assert equal
    replays.append(['FigTree',i,'Liver and MRCA raster matched',1,1])
    assert normalized(b/'treeviewer/native-text.svg')==normalized(b/f'treeviewer/native-text-{i}.svg')
    replays.append(['TreeViewer',i,'native label SVG after ID normalization',1,1])
    assert (b/'ete/base.svg').read_bytes()==(b/f'ete/replay{i}.svg').read_bytes()
    replays.append(['ETE',i,'annotated SVG identical',1,1])
    heat=json.loads((b/'heat/observations.json').read_text(encoding='utf8'))
    col=lambda key:{g:c for g,c,w in heat[key]['labels'] if g in tracks}
    assert len(col('base'))==57 and col('base')==col('reload'+str(i))
    replays.append(['Heat-tree',i,'tip names and colours',57,57])
    it=json.loads((b/'web/it-reload.json').read_text())[i-1]
    assert 'Create a dataset' in it and 'Review' not in it
    replays.append(['iTOL',i,'unsaved review dataset in a fresh guest view',0,1])
review=E.parse(str(b/'web/review.svg'))
label,=[e for e in review.iter('{*}text') if e.text=='CYP57 review']
assert all(label.getnext().getnext().get('d').find('l')>=0 for _ in [1]) and 'c' in label.getnext().get('d')
save('limited-replays.tsv','tool run check matched checked',replays)
print(len(observations),'text checks,',len(replays),'limited replay observations')
