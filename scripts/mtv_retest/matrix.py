from pathlib import Path
import json,csv
b=Path('logs/tool_tasks/20261221-retest')
dst=Path('manuscripts/MTV_benchmark_20261221_v10')
src=Path('manuscripts/ydl_curated_20261215')
evi=dst/'evidence'
evi.mkdir(exist_ok=True,parents=True)
def rows(f):
    with (b/f).open(encoding='utf-8-sig') as h:return list(csv.DictReader(h,delimiter='\t'))
def save(f,header,data):
    with (evi/f).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.writer(h,delimiter='\t',lineterminator='\n')
        w.writerow(header.split());w.writerows(data)
assert 'No data submitted' in (b/'web/ev-initial.txt').read_text()
(b/'web/access.txt').write_text('21 December 2026 | Evolview v3 | anonymous access. Guest workspace checked again after 26 seconds. Repeated third-party recovery messages. No data submitted. Historical Wuhan mirror timed out after 8 s. No inference about software capability. Contact details withheld.\n',encoding='utf8')
def literal(tool):
    data=[row for row in rows('text-cells.tsv') if row['tool']==tool and row['variant']=='base']
    assert len(data)==627 and all(row['pass']=='1' for row in data)
    return '11/11'
def retained(route):
    return '·'.join(str(sum(int(r['retained']) for r in rows(route+'-checked.tsv') if r['variant']==v)) for v in ['data','circle','portrait'])
def reruns(route):
    rr=rows(route+'-replay.tsv')
    assert len(rr)==3
    return str(sum(int(row['unequal_pixels'])==0 for row in rr))+'/3'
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
('ggtree stack*','4.0.1 + Extra 1.20.1',['11/11',reruns('bezier'),retained('bezier'),t4('regular/')],[
('Validated 171 categories and 456 continuous fills in built layers. Two highlights, two MRCA labels and legends.','ggtree-trials.tsv bezier/gg-base.png'),
('ggplot2 plot tag and arrow with ggforce 0.6.0 geom_bezier. Three fresh sessions.','bezier/gg.rds bezier-replay.tsv bezier/dependencies.txt'),
('Public ggforce curve with four controls. Standard annotate and plot-tag alternatives retained separately.','bezier-checked.tsv bezier/gg-circle.svg bezier/gg-portrait.svg mid-checked.tsv gg-checked.tsv'),
('ape 5.8-1 edited and wrote the tree. Standalone ggtree remains NE.','regular/ggtree-api.txt regular/ape.nwk check-bird.tsv')]),
('FigTree','1.4.4',['P','P','P',t4('combined')],[
('Liver and two MRCA labels. All eleven attributes matched across eleven separate views, not jointly.','figtree-base.svg single-fields.tsv'),
('Three NEXUS redraws matched the limited reference raster.','limited-replays.tsv figtree-base.nex'),
('Revised, radial and portrait exports without the mark set.','figtree-data.png figtree-circle.png figtree-portrait.png'),
('Selected subset after Length annotation. Export retained 21.8. Full tree retained 23 tips.','combined/combined.nwk combined/check.log combined/after-selection-full.nwk check-bird.tsv')]),
('TreeViewer†','2.2.0 / CLI 1.3.1',[literal('TreeViewer'),'P','P',t4('tv/')],[
('Native Labels on eleven separately bound NEXUS attributes. Verified 627 values in SVG.','treeviewer/columns-base.svg treeviewer/columns-base.txt text-cells.tsv'),
('Native text reopened three times. Three marks verified separately via C#.','treeviewer/native-text-reopened.svg limited-replays.tsv'),
('Three value changes verified. Separate circular tree without a three-mark baseline.','tv/treeviewer-cyp57-circular.svg treeviewer/columns-data.svg'),
('Three CLI exports with exact target and 22 matched names.','tv/treeviewer-t4-validation.tsv tv/t4-1/treeviewer-edited.nwk check-bird.tsv')]),
('iTOL','web / guest',[t1('iTOL'),'P','P',t4('web/')],[
('SVG matched all tracks, two ranges, both MRCA labels and legends.','web/cyp57.svg check-cells.tsv'),
('Manual text and two paths exported. Unsaved layers absent in three new guest contexts. Saved project untested.','web/review.svg web/it-reload.json limited-replays.tsv'),
('Three changed cells, circular view. No calibrated mark triplet.','web/changes.tsv web/updated.svg web/itol-circle.png'),
('PRUNE and Newick export. Length still 21.8. No structural length write established.','web/prune.txt web/pruned.nwk check-bird.tsv')]),
('Heat-tree','0.3.1',['P','P','P','NE'],[
('All eleven single-field views matched by vertical rank. Concurrent tracks unresolved.','heat/base.svg check-labels.tsv single-fields.tsv'),
('Three fresh pages retained labels without target marks.','heat/observations.json'),
('Liver, data, circular and portrait views rendered.','heat/Liver.svg heat/data.svg heat/circle.svg heat/portrait.svg'),
('Rendered 23 tips. External 22-tip control matched both groups by colour. No qualifying edited Newick obtained.','heat/bird.svg heat/control.svg check-labels.tsv')]),
('Evolview v3','web / guest',['B']*4,[('Abnormal guest workspace. No data submitted.','web/access.txt')]*4),
('tvBOT†','2.6.1 / web',[literal('tvBOT'),'P','P','NE'],[
('Text map exported 627 joined values in eleven labelled columns.','web/aligned-base.svg text-cells.tsv'),
('Reopened JSON in three new browser contexts. All 627 values retained without review marks.','web/aligned-base.json web/aligned-replay1.svg limited-replays.tsv'),
('Data change and portrait condition verified for 627 text values without the marks.','web/aligned-data.svg web/aligned-portrait.svg text-cells.tsv'),
('23-tip SVG verified. External 22-tip control rendered. No edited Newick verified.','web/tv2-bird.svg web/tv2-control.svg check-labels.tsv')]),
('ETE 4 / TreeProfiler','4.4.0 / 2.0.4',[t1('ETE'),'P','P',t4('ete/')],[
('ETE RectFace and TextFace, legends and two clade backgrounds. TreeProfiler separately checked the annotated table.','ete/base.svg check-cells.tsv tp-input/human_cyp57_bionj_annotated.tsv'),
('Three fresh script processes recreated the annotated SVG byte for byte without free marks.','ete/base.svg ete/replay1.svg limited-replays.tsv'),
('Three values changed, circle and portrait rendered. No three-mark baseline.','ete/data.svg ete/circle.svg ete/portrait.svg'),
('ETE prune with preserved lengths and dist assignment. Three serializations in one process.','ete/edit0.nwk ete/edit1.nwk ete/edit2.nwk check-bird.tsv')])]
matrix=[]
details=[]
for i,(name,version,values,notes) in enumerate(tools,1):
    matrix.append([name,*values])
    for j,(val,(reason,paths)) in enumerate(zip(values,notes,strict=True),1):
        for file in paths.split():assert (b/file).is_file(),file
        details.append([f'R{i}T{j}',name,version,'T'+str(j),val,reason,' | '.join('logs/tool_tasks/20261221-retest/'+f for f in paths.split())])
assert len(details)==36
save('index.tsv','ID workflow version task result observation archive_paths',details)
save('matrix.tsv','workflow T1 T2 T3 T4',matrix)
save('route-sensitivity.tsv','route T1 T2 T3 T4',[
['ggtree + ggtreeExtra with ggplot2 annotate','11/11',t2('ggtree'),t3(True),'NE'],
['ggtree with off-centre plot tag','11/11',reruns('tag'),retained('tag'),'NE'],
['ggtree with centred plot tag','11/11',reruns('mid'),retained('mid'),'NE'],
['ggtree with centred tag, ggforce and ape',*matrix[1][1:]],
['TreeViewer Labels without custom code',*matrix[3][1:]],
['TreeViewer C# module','11/11','3/3','NE','NA'],
['tvBOT native Text map',*matrix[7][1:]]])

