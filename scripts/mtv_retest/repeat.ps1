$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$b='logs/tool_tasks/20261221-retest'
$t='temp/tool_tasks/20261221-retest'
$jar='temp/tool_tasks/vendor/FigTree/FigTree v1.4.4/lib/figtree.jar'
$tv='./temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe'
@('open data/case_study/human_cyp57/human_cyp57_bionj.nwk','y','module list installed','module enable Branches','module enable Labels','option list','exit') | & $tv *> "$b/treeviewer/options.log"
foreach ($i in 1..3) {
    java '-Djava.awt.headless=true' '-Djava.util.prefs.PreferencesFactory=FigTreeMemoryPreferences' -cp "$t;$jar" figtree.application.FigTreeApplication -graphic PNG -width 1600 -height 1400 "$b/figtree-base.nex" "$b/figtree/replay$i.png" *> "$b/figtree/replay$i.log"
    (Get-Content "$b/treeviewer/native-text-reopen.txt").Replace('native-text-reopened.svg',"native-text-$i.svg") | & $tv *> "$b/treeviewer/native-text-$i.log"
    wsl -d Ubuntu-22.04 -- bash -lc "source ~/.cache/mtv_20261220/bin/activate; python scripts/mtv_retest/ete.py replay$i" *> "$b/ete/replay$i.log"
}
