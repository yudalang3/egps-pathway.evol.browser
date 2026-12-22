param([string]$Build)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$l='logs/tool_tasks/20261221-regression'
$t='temp/tool_tasks/20261221-regression'
$cp="$t;$Build/yytree-bridge.jar;$Build/module;src;dependency-egps/*"
$tests='src/test/module/evolview/moderntreeviewer'
javac --release 25 -encoding UTF-8 -sourcepath src/test -cp $cp -d $t "$tests/TreeContextMenuRegressionTest.java" "$tests/CreativeModeRegressionTest.java" rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java
java '@eGPS.args' -cp $cp module.evolview.moderntreeviewer.TreeContextMenuRegressionTest --gui *> "$l/context.log"
java '@eGPS.args' -cp $cp module.evolview.moderntreeviewer.CreativeModeRegressionTest *> "$l/creative.log"
java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp api.rpython.yytree.FreeShapeEditorTest *> "$l/editor-regression.log"
& C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla scripts/mtv_benchmark/regression.R "$Build/library" *> "$l/anchor-tests.log"
