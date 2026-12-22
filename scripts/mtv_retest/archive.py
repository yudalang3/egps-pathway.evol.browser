from matrix import *
from zipfile import ZipFile,ZIP_DEFLATED
import shutil,hashlib,re,sys,subprocess,os,tempfile
from lxml import etree as E
from PIL import Image
import fitz
t=Path('temp/tool_tasks/20261221-retest')
scripts=Path('scripts/mtv_retest')
for file in t.glob('tool*20261221.pdf'):shutil.copy2(file,dst/file.name)
for file in [*b.glob('*-checked.tsv'),*b.glob('*-replay.tsv'),b/'text-cells.tsv',b/'limited-replays.tsv',b/'single-fields.tsv',b/'protocol.json',*b.glob('check-*.tsv'),b/'gg-checked.tsv',b/'yy-anchors.tsv',b/'yy-svg.tsv',b/'yy-targets.tsv',b/'negative-controls.tsv',b/'bird-validation.tsv',b/'mtv-reference-validation.tsv',b/'web/changes.tsv']:
    shutil.copy2(file,evi/file.name)
save('extensions.tsv','ID route outcome files',[
['X1','TreeViewer C#','627 cells / three complete SVG replays','desktop-check.json | treeviewer/cyp57-before.svg | treeviewer/cyp57-reopened{,2,3}.svg'],
['X2','ggtree custom path','3·2·2 based on model coordinates only','ggtree-device-anchors.tsv | ggtree-replay-1.tsv'],
['X3','ape and ggtree, included in R2T4','4/4','regular/ape.nwk | regular/gg-bird.svg'],
['X4','MTV simulated restoration','23 tips and 23 joins, maximum error 0.006329','mtv-reference-edited.nwk | mtv-reference-validation.tsv'],
['X5','TreeViewer calibrated restoration','23 tips and 23 joins, maximum error 0','treeviewer/bird-restored.nwk | bird-validation.tsv'],
['X6','external control','Heat-tree and tvBOT both displayed all 22 names','heat/control.svg | web/tv2-control.svg | check-labels.tsv']])
prev=Path('manuscripts/MTV_benchmark_20261221/evidence/matrix.tsv')
shutil.copy2(prev,evi/'v9-matrix.tsv')
with prev.open(encoding='utf-8-sig') as fh:
    old=list(csv.reader(fh,delimiter='\t'))[1:]
changes={
'R2T3':'Public companion layer | ggplot2 tag and ggforce Bezier. With a centred tag alone the result is 3·2·3.',
'R2T4':'Companion editor | ape 5.8-1 performed the edits and export. Standalone ggtree remains NE.',
'R4T1':'Native Labels | eleven NEXUS attributes in the same view, verified as text.',
'R5T2':'Partial evidence | manual SVG paths and three fresh guest contexts, no saved project.',
'R8T1':'Native Text map | eleven columns in one SVG.',
'R8T3':'Partial evidence | three changed values and portrait test, no three-mark baseline.',
'R9T2':'Partial evidence | three identical annotated SVG files, without free marks.'}
delta=[]
for j,(prior,current) in enumerate(zip(old,matrix,strict=True),1):
    for k,(p,n) in enumerate(zip(prior[1:],current[1:],strict=True),1):
        code=f'R{j}T{k}'
        assert (p!=n)==(code in changes)
        delta.append([code,prior[0],current[0],p,n,changes.get(code,'Unchanged outcome. See index.tsv for rerun evidence.')])
save('v9-v10.tsv','ID prior_route current_route v9 v10 explanation',delta)
readme="""# Figure 3d | source data and replication
Rerun on 21 December 2026. All nine workflows were retried. Eight produced outputs and one guest service was blocked. This is an exploratory comparison with post-test optimization on both sides, including new MTV features. Earlier MTV coordinate and drag controls are retained under baseline. Main results describe named workflows, not individual package capabilities. The ggtree row uses ggtreeExtra, ggplot2, ggforce and ape. Aligned native text columns qualify for T1. Table S4 and evidence/route-sensitivity.tsv preserve alternative routes. No manual comparison or overall ranking is implied. Use evidence/v9-v10.tsv for seven changed cells and 29 unchanged outcomes. Read evidence/matrix.tsv, evidence/index.tsv (36 IDs) and evidence/extensions.tsv. Paths in extensions.tsv are relative to logs/tool_tasks/20261221-retest. P is a verified subtask, NE an unresolved endpoint and B a blocked test. Results characterize these particular routes. No negative capability claims or pooled rankings are supported.

## Inspect archived outputs without network access
Extract in a fresh directory. From its root, use Python 3.13 with Biopython 1.89, matplotlib, lxml, Pillow and NumPy. Run the following on a working copy. SHA256SUMS covers the initial archive contents. The verifier regenerates derived TSV files. It does not launch web browsers, evaluate RDS files or run embedded C#.
 
    python scripts/mtv_retest/verify.py

The offline checks re-read 12 exported Newick trees and both restoration trees. Single-child lengths are added on matching descendant sets. Independent code verifies cell fills in the MTV, iTOL and ETE SVGs, the ETE annotation tables, PNG replays, ggplot2 SVG endpoints and saved TreeViewer SVGs. ggtree track colours were checked in the R build by compare_ggtree_task.R. That check is represented by its 12 trial records in the offline audit. It is not a second independent parsing of all ggplot2 SVG colours. scene.tsv counts literal text and hex strings only. Some outputs encode text as paths. Those counts must not be interpreted as missing marks.

## Development build and controls
The former 0.1.0 implementation was rerun with its original editor and drag protocol. The baseline folder preserves that result. The 21 December 0.1.0 development build adds start_anchor and end_anchor to free_line, free_arrow and free_bezier. A tip label resolves to the current displayed tip. Two labels resolve to their MRCA. This does not imply collision avoidance or an invariant curve shape. The new T4 driver opens the real menu action and supplies a string through the dialog hook. The separate TreeContextMenuRegressionTest also exercised the real Swing prompt. R1T3 uses SVG coordinates from yy-svg.tsv. Expected positions are obtained by selecting CYP46A1 and the CYP21A2 / CYP2C19 MRCA independently of the generated selector. All three repeats of each condition must agree. The extra smoke directory contains seven layouts for two leaf orders, rendered from the packaged software after RDS readback. See layout_smoke.R and release_check.py. These controls do not change the task denominators.

## Definitions
The 5,016 additional SVG text values cover TreeViewer and tvBOT across original, revised and available replay views. A separate 1,254 values from FigTree and Heat-tree were checked by vertical rank in individual views. These independent single-field exports do not establish concurrent tracks. Limited replays do not count as complete T2 results. The iTOL manual paths are uncalibrated and the three guest contexts tested an unsaved link only. The earlier documented viewer endpoint was tried with an 8 s timeout. No data were uploaded to Evolview.

T1 uses three categorical columns plus eight tissue columns for 57 names. Order within the aligned grid follows leaf order. iTOL is compared to its linear three-stop scale with an 8-bit per-channel tolerance of 3. The other tests use their respective plotting scales. For T2, compare RGB within the same renderer. The additional off-centre tag run had 311 unequal pixels per replay. T3 changes CYP1A1 and CYP2E1 Liver by +1 and -1 and CYP46A1 Brain by +1, independently of layout or canvas changes. Arrow and curve aim at CYP46A1 and the Clan 2 MRCA. Text uses normalized canvas position. For the original annotate route, the ggplot2 text anchor is from the device viewport. The tag, mid and bezier routes check the first glyph on the SVG canvas. Endpoints are read from SVG at 96 pixels per inch. The R device TSV text columns in these routes represent intended positions only. Use the checked TSVs for actual errors. The main R2 route uses the centred tag, ggforce 0.6.0 and ape 5.8-1. The other three R routes are sensitivity checks.

T4 checks the exported 22-tip subset, with all non-target branches preserved, Tinamiformes length 20.8, Newick parsing and a one-to-one group join. Group labels alternate A/B in original tip order. Numeric input now uses 1e-8 for all workflows. The former MTV drag result met one display pixel but fails this stricter check. The separate restoration test still uses its original drag tolerance. The FigTree selection and iTOL prune results each fail the length test. Neither establishes that other editing routes are unavailable. Restoration starts from the independent 21.8 template. External controls are excluded. Distinguish software-driven repetition from trials with human users.

## Live rerun in the project
The archive contains the audit, graphics sources, inputs, driver scripts and evidence. Live testing additionally requires the project checkout (base a0919897711582528ee0c781e5ce7957e5a7f4ad with the included development source overlay), local dependencies, vendor tools and, for web tools, a working service. Use a fresh project working directory for a new live run and keep the archived evidence separate. No service sessions, installed third-party binaries or unpublished manuscripts are included. Full Word regeneration uses the original v7 files in the author's workspace. The original Figure 3 PDF and SVG are included for figure.py.

On Windows use PowerShell 7, JDK 25, R 4.5.2 and the packages in ggtree-session.txt. Build the current bridge using scripts/replay_current_yytree_c1.ps1, supply its output directory as $build. FigTree 1.4.4 and TreeViewer 2.2.0 are expected in temp/tool_tasks/vendor. Use the TreeViewer CLI and R library paths in local.ps1. Put the archived calibration TSV and two native text command files in the paths used by that script and desktop.ps1.

    $w='temp/tool_tasks/20261221-retest'
    $l='logs/tool_tasks/20261221-retest'
    $s='scripts/mtv_retest'
    foreach($stage in 'prep','core','gg','fig','tv'){ & "$s/local.ps1" -Build $build -Stage $stage }
    & "$s/subset.ps1"
    & scripts/replay_treeviewer_tasks.ps1 -TreeViewerCommandLine './temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe' -LogDirectory "$l/tv"
    & "$s/desktop.ps1" -Build $build
    & C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla "$s/regular.R" regular $w $l
    & C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla "$s/measure.R" regular $w $l
    & "$s/reopen.ps1"
    foreach($route in 'tag','mid','bezier'){
        foreach($action in 'regular','gg-reopen1','gg-reopen2','gg-reopen3'){
            & C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla "$s/$route.R" $action $w $l
        }
    }
    & "$s/repeat.ps1"
    python "$s/single.py"
    python "$s/labels.py"
    foreach($k in 'base','data'){
        Get-Content "$l/treeviewer/columns-$k.txt" | & './temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe'
    }

The bezier route uses binary ggforce packages in a local library. Use dependencies.txt in the bezier folder to match the tested versions. Use the archived smoke results or run layout_smoke.R and release_check.py against the matching installed MTV development package.

Ubuntu 22.04 via WSL used Python 3.10, Qt offscreen, uv and isolated ETE targets. See packages.txt, pin.txt and setup_ete.sh. TreeProfiler used a separate ETE source tree, matched against 108 installed Python files. Its annotation run does not substitute for ETE graphical output.

    bash scripts/mtv_retest/setup_ete.sh
    source ~/.cache/mtv_20261220/bin/activate
    python scripts/mtv_retest/ete.py base data portrait circle
    bash scripts/mtv_retest/tp.sh
    bash scripts/mtv_retest/tp_test.sh

For the browser tests use Chrome, Playwright, and @grunwaldlab/heat-tree 0.3.1 in temp/tool_tasks/vendor/heat-node. heat.cjs reads the archived bird-groups.tsv. Only the public tree and track fixtures are used. sites.cjs uses an automated File object in place of the OS file picker in tvBOT. It does not modify the drawing model. Browser selectors may change. No sign-in is attempted. Evolview guest access was stopped before data import. Anonymous iTOL results do not test paid account persistence.

    node scripts/mtv_retest/heat.cjs
    node scripts/mtv_retest/single.cjs
    node scripts/mtv_retest/aligned.cjs base replay1 replay2 replay3 data portrait
    node scripts/mtv_retest/sites.cjs tvbot
    $env:MTV_CONTROL='yes'
    node scripts/mtv_retest/sites.cjs tvbot
    node scripts/mtv_retest/sites.cjs itol bird
    node scripts/mtv_retest/guest.cjs
    python scripts/compare_itol_heatmap.py "$l/web/cyp57.svg" "$l/web/updated.svg" "$l/web/changes.tsv"
    python scripts/compare_itol_heatmap.py "$l/web/cyp57.svg" "$l/web/updated.svg" "$l/web/changes.tsv"

Run svg_check.py after the MTV stage. After a complete run inspect the web evidence and access status before assigning partial or blocked outcomes. Run verify.py followed by figure.py in scripts/mtv_retest. The last step additionally requires PyMuPDF and Arial. Check the full Figure 3 against the original at 300 dpi. Negative controls test wrong names, missing data, excess displacement, annotation-only length and unpruned output.

## Web routes and provenance
[iTOL help](https://itol.embl.de/help.cgi) and [iTOL upload](https://itol.embl.de/upload.cgi), [tvBOT](https://www.chiplot.online/tvbot.html), [Evolview](https://www.evolgenius.info/evolview-v3/), [historical mirror listing](https://evolgenius.info/evolview-v3/helpsite/whatsNew.html) and [ETE compatibility source](https://github.com/etetoolkit/ete/tree/9fba76fa12e424241aeacbb95514115c8bb7543d). The software scores derive from the archived tests.
"""
(evi/'README.md').write_text(readme,encoding='utf8')
archive=dst/'Figure_3d_source.zip'
items={}
def add(p,key=None):
    assert p.is_file(),p
    items[key or p.as_posix()]=p.read_bytes()
for p in evi.iterdir():add(p,'evidence/'+p.name)
for p in b.rglob('*'):
    if not p.is_file():continue
    if p.parent==b/'web':
        if not (p.name.startswith(('tv2-','aligned-','anon')) or p.name in ['review.svg','it-reload.json','ev-initial.txt'] or p.name in ['itol-editor.png','itol-data.png','itol-circle.png','itol-pruned.png','pruned.nwk','prune.txt','cyp57.svg','updated.svg','changes.tsv','access.txt']):continue
    if p.suffix=='.log' and p.name not in ['aligned.log','bezier-regular.log','mid-regular.log','tag-regular.log','figure-source.log','figure-alignment.log','figure-collision.log','figure-text.log','measure.log','check.log','edit.log','regular2.log','tp-test.log','ete-final.log','heat.log']:continue
    if p.name in ['wsl.txt','packages.txt','pin.txt']:continue
    add(p)
items[(b/'pin.txt').as_posix()]=((b/'pin.txt').read_text().splitlines()[0]+'\n').encode()
items[(b/'packages.txt').as_posix()]=re.sub('treeprofiler @ file:.*','treeprofiler==2.0.4',(b/'packages.txt').read_text()).encode()
for p in scripts.iterdir():
    if p.is_file() and p.name not in ['prepare.py','layout.py','preview.py','inspect_inputs.py','words.py','marks.py','detail.py','archive.py','revision.py','targets.ps1','release.ps1']:add(p)
for n in ['compare_tool_tasks.R','compare_ggtree_task.R','compare_itol_heatmap.py','compare_png_pixels.py','check_desktop_tool_tasks.py','check_desktop_followup.py','compare_figtree_task.ps1','compare_treeviewer_task.ps1','replay_treeviewer_tasks.ps1','replay_treeviewer_followup.ps1','prepare_treeviewer_followup_sources.py','CompareToolTasks.java','FigTreeMemoryPreferences.java','ProbeFigTreeBirdEditing.java','render_curated_figures_20261215_v6.py','replay_current_yytree_c1.ps1']:add(Path('scripts')/n)
for p in Path('scripts').glob('TreeViewer*.cs'):add(p)
for f in ['tree.R','layers.R','runtime.R']:add(Path('rPackage/R')/f)
for f in ['human_cyp57_bionj.nwk','human_cyp57_categorical.tsv','human_cyp57_expression_log2tpm.tsv']:add(Path('data/case_study/human_cyp57')/f)
add(Path('src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk'))
for p in (t/'web').glob('*.txt'):add(p)
for f in ['bird-expected.nwk','bird-template-22.nwk','bird-reference-lengths.tsv']:add(t/f)
for p in t.glob('*.cs'):add(p)
add(Path('temp/tool_tasks/20261211-desktop-followup/bird-reference-lengths.tsv'))
for name in ['native-text-save','native-text-reopen']:add(Path('logs/tool_tasks/20261211-desktop-followup/treeviewer')/(name+'-commands.txt'))
for ext in ['svg','pdf']:add(src/'figures'/('figure_3.'+ext))
for p in dst.glob('figure_3d.*'):add(p,'panel/'+p.name)
for p in [*Path("rPackage/java/src/main/java/api/rpython/yytree").glob("Free*.java"),Path("rPackage/java/src/main/java/api/rpython/yytree/YyTreeBridge.java"),Path("rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java"),Path("src/module/evolview/gfamily/work/listener/TreeListener.java"),Path("src/module/evolview/gfamily/work/gui/tree/PhylogeneticTreePanel.java"),Path("src/module/evolview/moderntreeviewer/gui/CreativeModeTaskPanel.java"),Path("src/test/module/evolview/moderntreeviewer/TreeContextMenuRegressionTest.java"),Path("src/test/module/evolview/moderntreeviewer/CreativeModeRegressionTest.java"),Path("rPackage/tests/testthat/test-free-shape-editor.R")]:add(p)
for f in ['rPackage/man/free_bezier.Rd','rPackage/man/free_lines.Rd','scripts/test_yytree_free_shapes_replay.R','rPackage/tests/testthat/helper-free-shape-replay.R','rPackage/tests/testthat/fixtures/free-shape-roundtrip.json']:
    add(Path(f))
for f in ['anchor-tests.log','license.log','FreeShapeEditorTest.log','creative.log','context.log']:
    last=Path('logs/tool_tasks/20261221-regression')/f
    if f=='context.log':items[last.as_posix()]=(last.read_text(encoding='utf-8',errors='replace').splitlines()[-1]+'\n').encode()
    else:add(last)
add(dst/'software/SHA256.csv','evidence/software-SHA256.csv')
add(Path('rPackage/README.md'))
smokes=sorted((b/'smoke').glob('*.svg'))
assert len(smokes)==14
replay=json.loads(Path('logs/c1_replay/20261221-085326-472/replay.json').read_text(encoding='utf8'))
assert replay['all_passed']
items['evidence/replay-summary.json']=json.dumps({k:replay[k] for k in ['timestamp','git_commit','working_tree_dirty','r_version','java_version','thresholds','all_passed']},indent=2).encode()
for row in details:
    for file in row[-1].split(' | '):assert file in items,file
for name,data in items.items():
    if name.endswith(('.txt','.tsv','.svg','.json','.log','.nwk','.nex','.cs','.R','.py','.sh','.ps1','.cjs')):
        assert b'itol.embl.de/tree/' not in data and b'restoredb.com' not in data,name
items['README.md']=readme.encode()
items['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(items.items())).encode()
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for k,v in sorted(items.items()):z.writestr(k,v)
work=Path(tempfile.mkdtemp(dir=t,prefix='archive_test_'))
with ZipFile(archive) as z:
    assert z.testzip() is None
    z.extractall(work)
env=os.environ.copy()
env['PYTHONPATH']=str((t.parent/'20261220-matrix/pylib').resolve())
for name in ['verify.py','figure.py']:
    result=subprocess.run([sys.executable,'scripts/mtv_retest/'+name],cwd=work,env=env,capture_output=True)
    (b/('archive-'+name+'.log')).write_bytes(result.stdout+result.stderr)
    print(result.stdout.decode(errors='replace').splitlines()[-1:] ,result.stderr.decode(errors='replace')[-350:])
    result.check_returncode()
for f in dst.glob('*.docx'):
    with ZipFile(f) as z:
        if 'main' in f.name:assert z.read('word/media/image3.jpg')==(dst/'figure_3.jpg').read_bytes()
        if 'zh' in f.name:
            links=[e.get('Target') for e in E.fromstring(z.read('word/_rels/document.xml.rels')) if e.get('TargetMode')=='External']
            assert len(links)==4 and all((dst/link).exists() for link in links)
for f in (Path('orig_matrials/MTV_benchmark_20261221_v10')).glob('*'):
    assert f.read_bytes()==(src/('figures' if f.suffix!='.docx' else '')/f.name).read_bytes()
assert (work/dst/'figure_3.jpg').read_bytes()==(dst/'figure_3.jpg').read_bytes()
print('PASS',len(items),'files',archive.stat().st_size,'bytes',work)

