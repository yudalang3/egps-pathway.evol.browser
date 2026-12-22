$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$b='logs/tool_tasks/20261221-final'
$tv='./temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe'
foreach($i in 2,3){
  (Get-Content "$b/treeviewer/cyp57-reopen-commands.txt").Replace('reopened.svg',"reopened$i.svg") | & $tv *> "$b/treeviewer/reopen$i.log"
}
foreach($i in 1..3){
  & C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla scripts/mtv_benchmark/regular.R "gg-reopen$i" temp/tool_tasks/20261221-final $b *> "$b/gg-reopen$i.log"
}
