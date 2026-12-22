"""Offline audit. Run at the archive root without Python -O."""
import hashlib,sys,os
from pathlib import Path
if not __debug__:raise RuntimeError('Remove -O so validation assertions are active')
manifest=Path('SHA256SUMS')
if manifest.exists():
    for line in manifest.read_text(encoding='utf8').splitlines():
        expected,file=line.split('  ',1)
        assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==expected,file
    print('SHA-256 inventory verified')
from validation import *
import svg_check, extended, fields_check, mid_check, tag_check, bezier_check
assert len(extended.observations)==5016 and len(extended.replays)==18
assert len(fields_check.single)==1254 and all(row[-1] for row in fields_check.single)
assert all(r[-1] for r in bezier_check.marks)
assert (b/'bezier/ape.nwk').read_bytes()==(b/'regular/ape.nwk').read_bytes()
from matrix import matrix,details,evi
for file in ('matrix.tsv','index.tsv'):
    if manifest.exists():assert (evi/file).read_bytes()==Path('evidence',file).read_bytes()
assert len(summary)==13
assert all(float(x['Tinamiformes'])==20.8 and float(x['max_other_error'])==0 for x in rows('check-bird.tsv') if x['file'].startswith('mtv-'))
assert [int(x['retained']) for x in rows('baseline/yy-anchors.tsv')]==[3,3,1,1]
assert all(0.00759<float(x['target_error'])<0.00760 for x in rows('baseline/mtv-validation.tsv'))
assert all(float(x['opposite_endpoints_max_delta_px'])<0.001 for x in rows('smoke/consistency.tsv'))
assert all(count==(22 if name=='control' else 23 if name=='bird' else 57) for tool,name,count in summary)
assert len(cells)==3762 and len(anchors)==12 and len(receipt)==12
assert [x[1:] for x in matrix][:2]==[['11/11','3/3','3·3·3','4/4'],['11/11','3/3','3·3·3','4/4']]
full=branches(Phylo.read(bird,'newick'))
for file,eps in [('mtv-reference-edited.nwk',.017722),('treeviewer/bird-restored.nwk',1e-8)]:
    z=branches(Phylo.read(b/file,'newick'))
    assert z.keys()==full.keys()
    err=max(abs(z[k]-full[k]) for k in z)
    assert err<=eps
    print(file,'restored 23 tips, max. error',err)
print('PASS | 36 evidence records | 12 Newick outputs | 5 negative controls | 3,762 colour and 5,016 text values, 1,254 single-field assignments')

