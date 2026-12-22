"""Prepare v9 from the saved v8 drivers, retaining the historical comparison data."""
from pathlib import Path
import shutil,zipfile,hashlib
s=Path('scripts/mtv_benchmark')
backup=Path('temp/tool_tasks/20261221-final/v8-original')
if not backup.exists():shutil.copytree(s,backup)
b=Path('logs/tool_tasks/20261221-final')
t=Path('temp/tool_tasks/20261221-final')
old=Path('manuscripts/MTV_benchmark_20261220')
with zipfile.ZipFile(old/'Figure_3d_source.zip') as z:
    hashes={k:v for v,k in (line.split('  ',1) for line in z.read('SHA256SUMS').decode().splitlines())}
    for name,sha in hashes.items():
        if not name.startswith('logs/tool_tasks/20261220-matrix/'):continue
        rel=name.split('/',3)[3]
        if rel.startswith(('yy-','mtv-','check-','negative-controls','scene.tsv','gg-checked')):continue
        content=z.read(name)
        assert hashlib.sha256(content).hexdigest()==sha
        path=b/rel
        if path.exists():
            if rel.startswith('cyp57-'):assert path.read_bytes()==content
            continue
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(content)
for f in ['yy-anchors.tsv','mtv-validation.tsv','mtv-1.nwk','yy-editor-code.R']:
    (b/'baseline').mkdir(exist_ok=True)
    shutil.copy2(b.parent/'20261221-baseline'/f,b/'baseline'/f)
for f in ['bird-reference-lengths.tsv','TreeViewerBirdReferenceImage.cs','TreeViewerCyp57Tracks.cs','TreeViewerRestoreBird.cs']:
    shutil.copy2(t.parent/'20261220-matrix'/f,t/f)
for f in backup.iterdir():
    if not f.is_file() or f.name in ['revision.py','targets.ps1']:continue
    body=f.read_text(encoding='utf8')
    body=body.replace('20261220-matrix','20261221-final').replace('MTV_benchmark_20261220','MTV_benchmark_20261221').replace('_20261220_v8','_20261221_v9').replace('MTV_v8_','MTV_v9_').replace('comparison_zh_20261220','comparison_zh_20261221').replace('tool*20261220.pdf','tool*20261221.pdf').replace('*20261220*.pdf','*20261221*.pdf')
    if f.name in ('audit.py','archive.py'):body=body.replace("20261221-final/pylib","20261220-matrix/pylib").replace("(t/'pylib')","(t.parent/'20261220-matrix/pylib')")
    if f.name=='audit.py':
        body=body.replace(".017722 if f.startswith('mtv') else 1e-8","1e-8")
    if f.name=='verify.py':
        body=body.replace('from validation import *','from validation import *\nimport svg_check').replace('3·1·1','3·3·3')
    if f.name=='matrix.py':
        body=body.replace("'0.1.0',[t1","'0.1.0 dev (21 Dec)',[t1")
        body=body.replace('Relative canvas positions. Only text retained on circle and portrait.','Canvas text plus a tip and MRCA binding. All three marks retained.').replace("'yy-anchors.tsv yy-exact","'yy-svg.tsv yy-targets.tsv yy-anchors.tsv baseline/yy-anchors.tsv yy-exact")
        body=body.replace('Drag tolerance 0.017722. All three exports joined 22 tips.','Numeric entry wrote 20.8 in all three trials and joined 22 tips.').replace("'mtv-validation.tsv check-bird","'mtv-validation.tsv baseline/mtv-validation.tsv check-bird")
        body=body.replace("else 'yy-anchors.tsv'","else 'yy-svg.tsv'").replace("if x['variant']==v","if x['variant']==v and (gg or x['file'].endswith('-1.svg'))")
    if f.name=='figure.py':
        body=body.replace("if '·' in v:","if '·' in v and v!='3·3·3':")
        body=body.replace('B     Access blocked      See Supplementary Table S1','B     Access blocked      4/4 includes length 20.8')
    if f.name=='docs.py':
        a=body.index('            edit(35,0,')
        z=body.index("            next(x for x",a)
        body=body[:a]+"""            edit(35,0,'MTV, ggtree with ggtreeExtra, iTOL and ETE 4 matched all 11 tracks on the 57-tip CYP tree (Fig. 3d and Supplementary Table S1). MTV and ggtree each reproduced the annotated plot in three fresh sessions. Both retained all three marks after a data update. With node anchoring enabled, MTV also retained all three marks in the circular and portrait views. With the same gestures in the earlier coordinate-only build, only the text retained its position in either view. The standard ggtree layers retained the arrow in the circular view and both node-directed marks in the portrait view. MTV, TreeViewer and ETE 4 exported the requested branch length of 20.8 and matched all 22 remaining tips to their metadata. FigTree selection and iTOL pruning exports retained the original length of 21.8.')
            edit(82,0,'We compared nine workflows using fixed inputs and distinguished public plotting layers from custom geometry and external editors (Supplementary Tables S1–S3). T1 required all 57 assignments in each track to match. T2 compared each of three fresh sessions with its own reference rendering. T3 independently changed three expression values, selected a circular layout or resized the canvas from 1,600 × 1,400 to 1,400 × 1,600 pixels. We checked canvas-relative text and the arrow and curve endpoints within one logical pixel. MTV records a snapped endpoint as a tip name or a pair of descendant names and resolves the tip or most recent common ancestor after layout. T4 tested removal of Ciconiiformes from bird.orders, a change in Tinamiformes terminal length from 21.8 to 20.8, Newick readback and a 22-tip metadata join. We used numeric entry for MTV and assessed all exports at a tolerance of 10⁻⁸. We repeated the original drag and coordinate-only tests as controls. Reference-image restoration was evaluated separately.')
            edit(147,-1,' Results by workflow. T1 counts tracks matched at all 57 tips. T2 counts complete replays. T3 gives retained marks after a data update, circular layout and portrait resize, respectively. T4 counts checks on a single exported tree. All three 4/4 exports contained the target length of 20.8. P denotes a partial test, NE insufficient evidence and B blocked access. Supplementary Tables S1–S3 describe the tested versions, control runs and extensions.')
            edit(148,-1,' A nine-species tree with aligned tracks, nine drawing primitives on a CYP subtree, hover cards for CYP11B1 and Mammals, and a nine-row task matrix. MTV retained all three marks after each revision. Three workflows exported the exact target length and passed all four transfer checks.')
"""+body[z:]
        body=body.replace('The matrix reports observations from 20–21 December 2026.', 'We retested MTV on 21 December 2026 after implementing the two features suggested by the original tasks. We rechecked the archived outputs for the eight comparison workflows from 20–21 December 2026.')
        body=body.replace("('MTV','Circular','<0.01','566.40','517.71','1/3'),('MTV','Portrait','<0.01','78.08','4.85','1/3'),","('MTV','Circular','<0.01','<0.01','<0.01','3/3'),('MTV','Portrait','<0.01','<0.01','<0.01','3/3'),\n('MTV fixed','Circular','<0.01','566.40','517.71','1/3'),('MTV fixed','Portrait','<0.01','78.08','4.85','1/3'),")
        body=body.replace('The data-only update retained all three marks in both workflows.', 'MTV fixed denotes the prior build with canvas coordinates alone. All three marks survived the data update. The new MTV SVGs had a maximum error below 0.0001 px.')
        body=body.replace('Numerical tolerance was 10⁻⁸ for programmatic edits and one pixel (0.017722 branch units) for the MTV drag. With the stricter numerical tolerance applied to all routes, MTV would pass three of four checks.','All routes used the same numerical tolerance of 10⁻⁸. The prior drag met the original one-pixel criterion (0.017722 units) but failed this numerical criterion.')
        body=body.replace("('MTV drag','22','20.807595','0.007595','22','4/4')","('MTV numeric','22','20.8','0','22','4/4'),('MTV drag control','22','20.807595','0.007595','22','3/4')")
        body=body.replace('FigTree exported selected taxa after the Length annotation.', 'The MTV driver supplied 20.8 to the creative menu action in three trials. A separate Swing test exercised the real dialog. FigTree exported selected taxa after the Length annotation.')
    if f.name=='zh.py':
        def replacepara(prefix,txt):
            global body
            i=body.index("para('"+prefix)
            j=body.index("'",i+6)
            body=body[:i]+"para('"+txt+body[j:]
        replacepara('在同一棵','本次针对初测暴露的两个问题修改了 MTV，并用同一组输入和操作重测。圆形和竖幅均从保留 1 个图元提高到 3 个。三次读回的枝长均为 20.8。其他八组沿用前次实测输出并重新核验，未重新访问在线服务。')
        body=body.replace("('MTV','圆形','<0.01','566.40','517.71','1/3'),('MTV','竖幅','<0.01','78.08','4.85','1/3'),","('MTV 新版','圆形','<0.01','<0.01','<0.01','3/3'),('MTV 新版','竖幅','<0.01','<0.01','<0.01','3/3'),('MTV 旧版','圆形','<0.01','566.40','517.71','1/3'),('MTV 旧版','竖幅','<0.01','78.08','4.85','1/3'),")
        body=body.replace("('MTV 模拟拖动','22','20.807595','0.007595','22/22','4/4')","('MTV 数值输入','22','20.8','0','22/22','4/4'),('旧版拖动对照','22','20.807595','0.007595','22/22','3/4')")
        body=body.replace('MTV 的拖动容差为 1 像素，对应 0.017722 个枝长单位。若所有路径均要求数值误差不超过 10⁻⁸，MTV 此处为 3/4。','本次统一要求误差不超过 10⁻⁸。旧版拖动符合原来的一像素容差，但不满足这次数值标准。另用真实 Swing 对话框核验了输入。')
        replacepara('实际出图时','使用时同时勾选 Snap To Point 和 Follow snapped nodes，将直线、箭头或三次 Bézier 曲线端点拖至叶或分叉节点。新版 SVG 的最大位置误差低于 0.0001 像素。编辑枝长时，在 Creative mode 中右键单击非根节点，选择 Set branch length…，以小数点输入数值。')
    if f.name=='archive.py':
        body=body.replace("b/'yy-anchors.tsv',","b/'yy-anchors.tsv',b/'yy-svg.tsv',b/'yy-targets.tsv',")
        body=body.replace('The run identifier records the start date.', 'The 21 December development build of MTV was tested after the initial results motivated the two features. Only MTV was rerun. Comparator evidence is from the archived 20–21 December tests and was rechecked offline.')
        body=body.replace('The drag tolerance is one display pixel. Exact numerical editing uses 1e-8.', 'Numeric input now uses 1e-8 for all workflows. The former MTV drag result met one display pixel but fails this stricter check. The separate restoration test still uses its original drag tolerance.')
        body=body.replace("for p in scripts.iterdir():","for p in scripts.iterdir():").replace("'archive.py']:","'archive.py','revision.py','targets.ps1','release.ps1']:")
        body=body.replace('base a0919897711582528ee0c781e5ce7957e5a7f4ad','base a0919897711582528ee0c781e5ce7957e5a7f4ad with the included development source overlay')
        body=body.replace('After a complete run inspect','Run svg_check.py after the MTV stage. After a complete run inspect')
        body=body.replace('for row in details:', '''for p in [*Path("rPackage/java/src/main/java/api/rpython/yytree").glob("Free*.java"),Path("rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java"),Path("rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java"),Path("src/module/evolview/gfamily/work/listener/TreeListener.java"),Path("src/module/evolview/gfamily/work/gui/tree/PhylogeneticTreePanel.java"),Path("src/module/evolview/moderntreeviewer/gui/CreativeModeTaskPanel.java"),Path("src/test/module/evolview/moderntreeviewer/TreeContextMenuRegressionTest.java"),Path("src/test/module/evolview/moderntreeviewer/CreativeModeRegressionTest.java"),Path("rPackage/tests/testthat/test-free-shape-editor.R")]:add(p)
for row in details:''')
    if body!=f.read_text(encoding='utf8'):(s/f.name).write_text(body,encoding='utf8')

