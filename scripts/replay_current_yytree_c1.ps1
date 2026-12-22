param([string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe')

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$project = Split-Path -Parent $PSScriptRoot
Set-Location $project
$run = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$work = Join-Path $project "temp/c1_replay/$run"
$logs = Join-Path $project "logs/c1_replay/$run"
$source = "$work/source/yytree"
$library = "$work/library"
$runtime = "$work/egps"
$module = "$work/module"
$bridge = "$work/bridge"
$bridgeJar = "$work/yytree-bridge.jar"
$r = Join-Path (Split-Path $Rscript) 'R.exe'
New-Item -ItemType Directory -Path $logs,$source,$library,$module,"$bridge/META-INF","$work/classes","$runtime/dependency-egps" -Force | Out-Null
Write-Output "C1 run: $run"
$moduleSources = @(Get-ChildItem src/api,src/module -Recurse -File -Filter '*.java' | ForEach-Object FullName)
$bridgeSources = @(Get-ChildItem rPackage/java/src/main/java -Recurse -File -Filter '*.java' | ForEach-Object FullName)
$moduleSources | ForEach-Object { '"' + $_.Replace('\','/') + '"' } |
    Set-Content -Encoding UTF8NoBOM "$work/module-sources.txt"
javac --release 25 -encoding UTF-8 -cp 'dependency-egps/*' -d $module "@$work/module-sources.txt"
javac --release 25 -encoding UTF-8 -cp "$module;dependency-egps/*" -d $bridge $bridgeSources
Copy-Item LICENSE "$bridge/META-INF/LICENSE"
Copy-Item rPackage/inst/licenses/NOTICE "$bridge/META-INF/NOTICE"
jar --create --file $bridgeJar -C $bridge .

Copy-Item dependency-egps/*.jar "$runtime/dependency-egps/"
Copy-Item eGPS.args "$runtime/eGPS2.args"
jar --create --file "$runtime/dependency-egps/mtv-current.jar" -C $module .
$env:JAVA_HOME = Split-Path (Split-Path (Get-Command java).Source)
# Exercise UTF-8 replay even under the non-Unicode C locale.
$env:LC_ALL = $env:LC_CTYPE = $env:LANG = 'C'

Copy-Item rPackage/DESCRIPTION,rPackage/NAMESPACE,rPackage/R,rPackage/man,rPackage/inst,rPackage/tests $source -Recurse
Copy-Item $bridgeJar "$source/inst/java/yytree-bridge.jar" -Force
Push-Location $work
try {
    & $r CMD build --no-build-vignettes source/yytree
} finally {
    Pop-Location
}
$package = "$work/yytree_0.1.0.tar.gz"
& $r CMD INSTALL "--library=$library" $package
Get-FileHash -LiteralPath @($package, $bridgeJar, "$runtime/dependency-egps/mtv-current.jar") |
    Export-Csv -Encoding UTF8NoBOM "$logs/build-sha256.csv"
$inputs = $moduleSources + $bridgeSources + @(
    Get-ChildItem 'rPackage/R/*.R','dependency-egps/*.jar' -File | ForEach-Object FullName
) + @('scripts/replay_current_yytree_c1.ps1', 'scripts/test_yytree_free_shapes_replay.R',
      'rPackage/tests/testthat/test-free-shape-editor.R', 'rPackage/tests/testthat/helper-free-shape-replay.R',
      'rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java')
Get-FileHash -LiteralPath $inputs | Export-Csv -Encoding UTF8NoBOM "$logs/input-sha256.csv"

$classpath = "$work/classes;$bridgeJar;$module;$project/dependency-egps/*"
javac --release 25 -encoding UTF-8 -cp $classpath -d "$work/classes" rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java
Push-Location $work
try {
    java "@$project/eGPS.args" '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.FreeShapeEditorTest
} finally {
    Pop-Location
}
& $Rscript --vanilla scripts/test_yytree_free_shapes_replay.R $runtime $library python "$work/temp/yytree-free-shapes/roundtrip.json" "$logs/replay"
Write-Output "Current package and three-layer C1 replay: $work and $logs"
