import csv,re,sys
from pathlib import Path
b=Path("logs/tool_tasks/20261221-retest")
for variant,kind in [('base','input'),('data','updated')]:
    with (b/f'cyp57-{kind}.tsv').open() as h:
        rr=csv.DictReader(h,delimiter='\t')
        tab={r.pop('name'):r for r in rr}
    def tags(m):
        return m[1]+'[&'+','.join(k+'="'+v+'"' for k,v in tab[m[1]].items())+']'
    s=re.sub(r'(\w+)\[&Liver=[^\]]+\]',tags,(b/f'figtree-{variant}.nex').read_text().split('begin figtree;')[0])
    out=b/'treeviewer'
    (out/f'{variant}-attributes.nex').write_text(s)
    cmds=[f'open {out}/{variant}-attributes.nex','y','module enable Branches']
    for i,k in enumerate(['Name']+list(rr.fieldnames[1:])):
        cmds+=['module enable Labels','option select Anchor','option set Origin','option select Position','option set '+str(1250+([0,74,180,315][i] if i<=3 else 475+55*(i-4)))+' 0','option select Attribute','option set '+k]
        if i and 'probe' in sys.argv:break
    name='probe' if 'probe' in sys.argv else 'columns-'+variant
    cmds+=['update',f'svg {out}/{name}.svg','exit']
    (out/f'{name}.txt').write_text('\n'.join(cmds)+'\n')
    if name=='probe':break
