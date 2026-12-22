param([string]$Build)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$l='logs/tool_tasks/20261221-regression'
& C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla scripts/mtv_benchmark/regression.R "$Build/library" *> "$l/anchor-tests.log"
$t='temp/tool_tasks/20261221-regression'
$cp="$t;$Build/yytree-bridge.jar;$Build/module;src;dependency-egps/*"
$tests=Get-ChildItem rPackage/java/src/test/java -Filter '*.java' -Recurse | ForEach-Object FullName
javac --release 25 -encoding UTF-8 -cp $cp -d $t $tests
foreach ($suite in 'YyTreeGeometryTest','YyTreeCacheSchedulingTest','YyTreeInteractionTest','YyTreePreviewFitTest','YyTreeHoverTest','YyTreeScaleControlTest','YyTreeParameterDialogTest','FreeShapeEditorTest','PdfExportTest','PptxExportTest'){
    java '@eGPS.args' '-Djava.awt.headless=true' -cp $cp "api.rpython.yytree.$suite" *> "$l/$suite.log"
    Write-Output "$suite OK"
}
