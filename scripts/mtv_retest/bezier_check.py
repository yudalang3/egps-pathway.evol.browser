from audit import *
marks=[]
for v in ['base','data','circle','portrait']:
    root=E.parse(str(b/f'bezier/gg-{v}.svg'))
    paths=list(root.iter('{*}path'))
    head,=[i for i,p in enumerate(paths) if p.get('fill')=='rgb(0%, 0%, 0%)' and p.get('stroke-linecap')=='butt' and p.get('stroke-width')=='1.066978' and ' Z ' in p.get('d')]
    def points(p):
        a=[float(x)/.75 for x in re.findall(r'-?\d+(?:\.\d+)?',p.get('d'))]
        return list(zip(a[::2],a[1::2]))
    glyphs,=[e for e in root.iter('{*}g') if e.get('fill')=='rgb(6.27451%, 16.078431%, 21.960784%)']
    assert len(glyphs)==12
    tip=points(paths[head-1])[-1]
    assert tip==points(paths[head])[1]
    xy={'text':[float(glyphs[0].get(k))/.75 for k in 'xy'],'arrow':tip,'curve':points(paths[head+1])[-1]}
    for row in rows('bezier/ggtree-device-anchors.tsv'):
        if row['variant']!=v:continue
        k=row['object']
        target=[float(row[f'expected_{a}']) for a in 'xy']
        err=math.dist(xy[k],target)
        marks.append([v,k,*xy[k],*target,err,int(err<=1)])
save('bezier-checked.tsv','variant object x y target_x target_y error_px retained',marks)
out=[]
for i in range(1,4):
    def rgb(file):return np.array(Image.open(b/'bezier'/file).convert('RGB'))
    out.append([i,int(np.any(rgb('gg-base.png')!=rgb(f'gg-reopen{i}.png'),axis=2).sum())])
save('bezier-replay.tsv','trial unequal_pixels',out)
print(out,[(v,k,round(err,3)) for v,k,*_,err,n in marks])


