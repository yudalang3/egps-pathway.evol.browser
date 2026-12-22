param([string]$route,[string]$build='temp/c1_replay/20261221-085326-472')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$b='logs/tool_tasks/20261221-retest'
$t='temp/tool_tasks/20261221-retest'
$s='scripts/mtv_retest'
$r='C:/R_envs/R-4.5.2/bin/Rscript.exe'
Get-Date -Format o | Set-Content "$b/$route.start"
switch ($route) {
'mtv' { & "$s/local.ps1" -Stage core -Build $build; python "$s/svg_check.py" }
'fig' { & "$s/local.ps1" -Stage fig -Build $build; & "$s/subset.ps1" }
'gg' {
 & "$s/local.ps1" -Stage gg -Build $build
 & $r --vanilla "$s/regular.R" regular $t $b *> "$b/regular2.log"
 & $r --vanilla "$s/measure.R" regular $t $b *> "$b/measure.log"
}
'tv' {
 & "$s/local.ps1" -Stage tv -Build $build
 ./scripts/replay_treeviewer_tasks.ps1 -TreeViewerCommandLine './temp/tool_tasks/vendor/TreeViewer/TreeViewer-Win-x64/TreeViewerCommandLine.exe' -LogDirectory "$b/tv" *> "$b/tv-run.log"
}
'check' { & "$s/desktop.ps1" -Build $build; & "$s/reopen.ps1" }
'ete' { wsl -d Ubuntu-22.04 -- bash -lc 'source ~/.cache/mtv_20261220/bin/activate; python scripts/mtv_retest/ete.py base data circle portrait && bash scripts/mtv_retest/tp_test.sh' *> "$b/tp-test.log" }
}
Get-Date -Format o | Set-Content "$b/$route.end"
