param([string]$Build,[string]$Id='20261221-retest',[string]$Stage='core')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$w="temp/tool_tasks/$Id"
$l="logs/tool_tasks/$Id"
$v="temp/tool_tasks/vendor"
$r='C:/R_envs/R-4.5.2/bin/Rscript.exe'
New-Item -ItemType Directory -Force $w,$l | Out-Null
function Invoke-StageR($Name) {
    & $r --vanilla scripts/compare_tool_tasks.R $Name $w $l *> "$l/r-$Name.log"
}
$cp="$w;$Build/yytree-bridge.jar;$Build/module;dependency-egps/*"
function Invoke-StageJava($Name) {
    java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp api.rpython.yytree.CompareToolTasks $Name $w $l *> "$l/$Name.log"
}
if ($Stage -eq 'prep'){
    foreach ($name in 'prepare','web-fixtures','treeviewer-tracks','figtree-fixtures') {Invoke-StageR $name}
}
if ($Stage -eq 'fig'){
    $jar="$v/FigTree/FigTree v1.4.4/lib/figtree.jar"
    New-Item -ItemType Directory -Force "$l/figtree" | Out-Null
    javac -encoding UTF-8 -cp $jar -d $w scripts/ProbeFigTreeBirdEditing.java scripts/FigTreeMemoryPreferences.java
    java '-Djava.util.prefs.PreferencesFactory=FigTreeMemoryPreferences' -cp "$w;$jar" ProbeFigTreeBirdEditing src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk "$l/figtree" *> "$l/figtree/edit.log"
    ./scripts/compare_figtree_task.ps1 -FigTreeJar $jar -LogDirectory $l -InMemoryPreferences
}
if ($Stage -eq 'core') {
    javac --release 25 -encoding UTF-8 -cp $cp -d $w scripts/CompareToolTasks.java rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java
    Invoke-StageJava editor
    foreach ($i in 1..3) {
        Invoke-StageR replay
        Invoke-StageJava yy-results
        python scripts/compare_png_pixels.py "$l/yy-editor.png" "$l/yy-reopened.png" > "$l/yy-$i.json"
        Copy-Item "$l/yy-reopened.png" "$l/yy-reopened-$i.png"
    }
    Invoke-StageJava mtv
    Invoke-StageJava reference
    Invoke-StageR verify-bird
    Invoke-StageJava annotated
    Invoke-StageR yy-data-audit
}
if ($Stage -eq 'gg'){
    Invoke-StageR ggtree
    foreach ($i in 1..3) {
        Invoke-StageR ggtree-reopen
        Copy-Item "$l/ggtree-replay.tsv" "$l/ggtree-replay-$i.tsv"
    }
    Invoke-StageR ggtree-geometry
}
if ($Stage -eq 'tv'){
    $exe="$v/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe"
    New-Item -ItemType Directory -Force "$l/treeviewer" | Out-Null
    Copy-Item temp/tool_tasks/20261211-desktop-followup/bird-reference-lengths.tsv $w
    Copy-Item "$l/cyp57-*.tsv" $w
    python scripts/prepare_treeviewer_followup_sources.py $w
    ./scripts/replay_treeviewer_followup.ps1 -TreeViewerCommandLine $exe -WorkDirectory $w -LogDirectory "$l/treeviewer"
}
