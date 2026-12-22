param([string]$Build)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$t='temp/tool_tasks/20261221-dynamic'
$l='logs/tool_tasks/20261221-dynamic'
$cp="$t;$Build/yytree-bridge.jar;$Build/module;dependency-egps/*"
javac --release 25 -encoding UTF-8 -cp $cp -d $t scripts/CompareToolTasks.java
java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp api.rpython.yytree.CompareToolTasks yy-results $t $l *> "$l/yy-results.log"
Get-Content "$l/yy-targets.tsv"
