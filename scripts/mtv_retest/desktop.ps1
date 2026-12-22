param([string]$Build='temp/c1_replay/20261221-085326-472',[string]$Id='20261221-retest')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$w="temp/tool_tasks/$Id"
$l="logs/tool_tasks/$Id"
$r='C:/R_envs/R-4.5.2/bin/Rscript.exe'
$cp="$w;$Build/yytree-bridge.jar;$Build/module;dependency-egps/*"
$tv='./temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe'
$old='logs/tool_tasks/20261211-desktop-followup/treeviewer'
foreach ($mode in 'native-text-save','native-text-reopen'){
    $commands=(Get-Content "$old/$mode-commands.txt").Replace($old,"$l/treeviewer")
    $commands | Set-Content "$l/treeviewer/$mode.txt"
    $commands | & $tv *> "$l/treeviewer/$mode.log"
}
& $r --vanilla scripts/compare_tool_tasks.R verify-treeviewer $w "$l/tv" *> "$l/tv-verify.log"
java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp api.rpython.yytree.CompareToolTasks treeviewer-annotated $w "$l/tv"
& $r --vanilla scripts/compare_tool_tasks.R verify-desktop-followup $w $l *> "$l/followup.log"
java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp api.rpython.yytree.CompareToolTasks treeviewer-reference-annotated $w $l
python scripts/check_desktop_followup.py $w $l > "$l/desktop-check.json"

