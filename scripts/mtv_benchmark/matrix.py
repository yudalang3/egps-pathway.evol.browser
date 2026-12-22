from pathlib import Path
import json,csv
b=Path('logs/tool_tasks/20261221-final')
dst=Path('manuscripts/MTV_benchmark_20261221')
src=Path('manuscripts/ydl_curated_20261215')
evi=dst/'evidence'
evi.mkdir(exist_ok=True,parents=True)
def rows(f):
    with (b/f).open(encoding='utf-8-sig') as h:return list(csv.DictReader(h,delimiter='\t'))
def save(f,header,data):
    with (evi/f).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.writer(h,delimiter='\t',lineterminator='\n')
        w.writerow(header.split());w.writerows(data)
if (b/'web/guest.json').exists():
    guest=json.loads((b/'web/guest.json').read_text(encoding='utf-8'))
    assert 'restoredb' in guest['body'].lower()
    (b/'web/access.txt').write_text('20 Dec 2026 | Evolview v3 | Anonymous guest workspace\nUnexpected repeated third-party recovery messages in project and tree fields. No uploads. The historical Wuhan mirror did not respond within 6 s. All tasks blocked. Contact information withheld.\n',encoding='utf8')
assert (b/'web/access.txt').exists()
def t1(tool):
    a=[x for x in rows('check-cells.tsv') if x['tool']==tool and x['variant']=='base']
    assert len(a)==627
    return str(sum(sum(int(x['pass']) for x in a if x['field']==k)==57 for k in {x['field'] for x in a}))+'/11'
def t2(tool):
    return str(sum(x['tool']==tool and x['unequal_pixels']=='0' for x in rows('check-pixels.tsv')))+'/3'
def t3(gg=False):
    return '·'.join(str(sum(int(x['retained']) for x in rows('gg-checked.tsv' if gg else 'yy-svg.tsv') if x['variant']==v and (gg or x['file'].endswith('-1.svg')))) for v in ('data','circle','portrait'))
def t4(prefix):
    result,={x['passed'] for x in rows('check-bird.tsv') if x['file'].startswith(prefix)}
    return result+'/4'
assert all(x['status']=='verified' for x in rows('ggtree-trials.tsv')) and len(rows('ggtree-trials.tsv'))==12
tools=[
('MTV-yytree / GUI','0.1.0 dev (21 Dec)',[t1('MTV'),t2('MTV'),t3(),t4('mtv')],[
('627 cells, two shaded clades, two MRCA labels and legends.','yy-reopened.svg check-cells.tsv'),
('Swing text fixture plus pointer events for arrow and curve. Generated R replayed in fresh sessions.','yy-editor-code.R yy-editor.tsv check-pixels.tsv'),
('Canvas text plus a tip and MRCA binding. All three marks retained.','yy-svg.tsv yy-targets.tsv yy-anchors.tsv baseline/yy-anchors.tsv yy-exact-cell-changes.tsv yy-circle-1.png yy-portrait-1.png'),
('Numeric entry wrote 20.8 in all three trials and joined 22 tips.','mtv-validation.tsv baseline/mtv-validation.tsv check-bird.tsv mtv-1.nwk')]),
('ggtree + ggtreeExtra','4.0.1 + 1.20.1',['11/11',t2('ggtree'),t3(True),'NE'],[
('Validated 171 categories and 456 continuous fills in built layers. Two highlights, two MRCA labels and legends.','ggtree-trials.tsv regular/gg-base.png'),
('ggplot2 4.0.1 annotate layers in RDS. Three new R processes.','regular/gg.rds check-pixels.tsv'),
('Rebuilt from same commands. Circular curve displaced despite correct model coordinates.','gg-checked.tsv measure.log regular/gg-circle.svg regular/gg-portrait.svg'),
('No standalone edit and write route established. Companion ape result excluded.','regular/ggtree-api.txt regular/ape.nwk check-bird.tsv')]),
('FigTree','1.4.4',['P','P','P',t4('combined')],[
('Liver branch colour and both MRCA labels. No complete aligned tracks verified.','figtree-base.svg'),
('One NEXUS redraw matched the base raster without three marks.','figtree-replay.json figtree-base.nex'),
('Revised, radial and portrait exports without the mark set.','figtree-data.png figtree-circle.png figtree-portrait.png'),
('Selected subset after Length annotation. Export retained 21.8. Full tree retained 23 tips.','combined/combined.nwk combined/check.log combined/after-selection-full.nwk check-bird.tsv')]),
('TreeViewer','2.2.0 / CLI 1.3.1',['P','P','P',t4('tv/')],[
('Base rendering verified. Eleven tracks required the tested C# extension.','tv/treeviewer-cyp57-rectangular.svg'),
('Native text reopened. Three-mark route requires custom module.','treeviewer/native-text-reopened.svg'),
('Circular tree exported without a standard three-mark baseline.','tv/treeviewer-cyp57-circular.svg'),
('Three CLI exports with exact target and 22 matched names.','tv/treeviewer-t4-validation.tsv tv/t4-1/treeviewer-edited.nwk check-bird.tsv')]),
('iTOL','web / guest',[t1('iTOL'),'NE','P',t4('web/')],[
('SVG matched all tracks, two ranges, both MRCA labels and legends.','web/cyp57.svg check-cells.tsv'),
('Anonymous reload did not establish a saved annotated three-mark project.','web/itol-editor.png web/itol-data.png'),
('Three changed cells, circular view. No calibrated mark triplet.','web/changes.tsv web/updated.svg web/itol-circle.png'),
('PRUNE and Newick export. Length still 21.8. No structural length write established.','web/prune.txt web/pruned.nwk check-bird.tsv')]),
('Heat-tree','0.3.1',['P','P','P','NE'],[
('Clan colour on 57 labels. No eleven aligned tracks verified.','heat/base.svg check-labels.tsv'),
('Three fresh pages retained labels without target marks.','heat/observations.json'),
('Liver, data, circular and portrait views rendered.','heat/Liver.svg heat/data.svg heat/circle.svg heat/portrait.svg'),
('Rendered 23 tips. External 22-tip control matched both groups by colour. No qualifying edited Newick obtained.','heat/bird.svg heat/control.svg check-labels.tsv')]),
('Evolview v3','web / guest',['B']*4,[('Abnormal guest workspace. No data submitted.','web/access.txt')]*4),
('tvBOT','2.6.1 / web',['P','P','NE','NE'],[
('57 names in the normal-layout SVG. No complete track set verified.','web/tv2-cyp.svg check-labels.tsv'),
('Drawing state saved and reloaded without target marks.','web/tv2-cyp.json web/tv2-reopen-cyp.png'),
('No calibrated triple available for the three revisions.','web/tv2-branches-cyp.png'),
('23-tip SVG and JSON restored. External 22-tip control rendered. No edited Newick verified.','web/tv2-bird.svg web/tv2-reopen-bird.png web/tv2-control.svg check-labels.tsv')]),
('ETE 4 / TreeProfiler','4.4.0 / 2.0.4',[t1('ETE'),'NE','P',t4('ete/')],[
('ETE RectFace and TextFace, legends and two clade backgrounds. TreeProfiler separately checked the annotated table.','ete/base.svg check-cells.tsv tp-input/human_cyp57_bionj_annotated.tsv'),
('No saved tree-independent three-mark composition verified.','ete/base.svg'),
('Three values changed, circle and portrait rendered. No three-mark baseline.','ete/data.svg ete/circle.svg ete/portrait.svg'),
('ETE prune with preserved lengths and dist assignment. Three serializations in one process.','ete/edit0.nwk ete/edit1.nwk ete/edit2.nwk check-bird.tsv')])]
matrix=[]
details=[]
for i,(name,version,values,notes) in enumerate(tools,1):
    matrix.append([name,*values])
    for j,(val,(reason,paths)) in enumerate(zip(values,notes,strict=True),1):
        for file in paths.split():assert (b/file).is_file(),file
        details.append([f'R{i}T{j}',name,version,'T'+str(j),val,reason,' | '.join('logs/tool_tasks/20261221-final/'+f for f in paths.split())])
assert len(details)==36
save('index.tsv','ID workflow version task result observation archive_paths',details)
save('matrix.tsv','workflow T1 T2 T3 T4',matrix)

