from audit import *
def field(f,heat):
    elems=E.parse(str(b/f)).iter('{*}text')
    result=[]
    for e in elems:
        if heat:
            if e.get('class')!='tip-label' or 'display: none' in e.get('style',''):continue
            pos=float(e.getparent().get('transform').split(',')[1].split(')')[0])
        else:
            if e.get('y')!='10' or e.get('x')!='0':continue
            pos=float((e.get('transform') or e.getparent().get('transform')).split(',')[-1].split(')')[0])
        result.append((pos,''.join(e.itertext()).strip()))
    return sorted(result)
single=[]
tab={r.pop('name'):r for r in rows('cyp57-input.tsv')}
for tool,base,fmt in [('FigTree','figtree-base.svg','figtree/{}.svg'),('Heat-tree','heat/field-node_id.svg','heat/field-{}.svg')]:
    heat=tool=='Heat-tree'
    base=field(base,heat)
    print(tool,len(base),base[:2])
    assert len(base)==57 and set(g for y,g in base)==set(tab)
    for k in fields:
        items=field(fmt.format(k),heat)
        assert len(items)==57,(k,len(items))
        for (y,g),(yy,actual) in zip(base,items):
            expected=tab[g][k]
            good=(actual==expected if k in fields[:3] else float(actual)==float(expected))
            single.append([tool,g,k,y,yy,expected,actual,int(good)])
        print(k,sum(o[-1] for o in single[-57:]))
save('single-fields.tsv','tool gene field name_y value_y expected actual pass',single)
