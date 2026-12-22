from pathlib import Path
import shutil,hashlib,json,datetime
d=Path('scripts/mtv_retest')
b=Path('logs/tool_tasks/20261221-retest')
t=Path('temp/tool_tasks/20261221-retest')
for p in (b,t,b/'web',b/'tv'):p.mkdir(exist_ok=True,parents=True)
for name in 'local.ps1 desktop.ps1 subset.ps1 reopen.ps1 regular.R measure.R ete.py tp_test.sh heat.cjs sites.cjs audit.py validation.py verify.py svg_check.py matrix.py docs.py zh.py figure.py archive.py deliver.py render.ps1 checkpages.py'.split():
    src=Path('scripts/mtv_benchmark')/name
    v=src.read_text(encoding='utf8').replace('20261221-final','20261221-retest').replace('MTV_benchmark_20261221','MTV_benchmark_20261221_v10').replace('scripts/mtv_benchmark','scripts/mtv_retest').replace('_v9','_v10').replace('20261220-221207-675','20261221-085326-472')
    if not (d/name).exists():(d/name).write_text(v,encoding='utf8',newline='\n')
if not (b/'protocol.json').exists():
    protocol=dict(start=datetime.datetime.now().astimezone().isoformat(),design='Fixed v9 tasks and inputs. Rerun every available tool. Additional primary routes require standard features. Preserve default-route failures. Score only complete evidence. External editors, custom drawing modules and externally edited trees separately.',T1='57 correct values per aligned track, three categorical and eight expression',T2='all three marks on complete scene, 3 independent restarts',T3='data, circle, portrait each vs original, 1 px, no manual adjustment',T4='22 tips, intact topology and other distances, 20.8 within 1e-8, independent Newick readback and joined metadata',inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*Path('data/case_study/human_cyp57').glob('human_cyp57_*'),Path('src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk')] if p.is_file()})
    (b/'protocol.json').write_text(json.dumps(protocol,indent=2))
shutil.copy2('logs/tool_tasks/20261221-final/bird-groups.tsv',b/'bird-groups.tsv')
shutil.copytree('logs/tool_tasks/20261221-final/baseline',b/'baseline',dirs_exist_ok=True)

