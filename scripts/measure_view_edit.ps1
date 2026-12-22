param(
    [Parameter(Mandatory)][string]$ModuleBuild,
    [string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$build = (Resolve-Path -LiteralPath $ModuleBuild).Path
$run = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$work = "temp/c5_view_edit/$run"
$logs = "logs/c5_view_edit/$run"
$bridge = "$work/bridge"
$tests = "$work/tests"
New-Item -ItemType Directory -Path $work,$logs,$bridge,$tests | Out-Null
Write-Output "C5 run: $run"

$java = (Get-Command java).Source
$javac = Join-Path (Split-Path -Parent $java) 'javac.exe'
$jar = Join-Path (Split-Path -Parent $java) 'jar.exe'
$jars = "$build;dependency-egps/*"
$classpath = "$tests;$work/yytree-bridge.jar;$jars"
$testRoot = 'rPackage/java/src/test/java/api/rpython/yytree'
$regressions = @('YyTreeInteractionTest','YyTreeScaleControlTest')
$bridgeSources = @(Get-ChildItem -LiteralPath 'rPackage/java/src/main/java' -Recurse -File -Filter '*.java' |
    ForEach-Object FullName)
$testSources = @($regressions | ForEach-Object { "$testRoot/$_.java" }) + 'scripts/MeasureViewEdit.java'

[ordered]@{
    timestamp = (Get-Date).ToString('o')
    commit = (git rev-parse HEAD)
    os = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    java = (& $java -version 2>&1 | ForEach-Object { $_.ToString() })
    rscript = $Rscript
    moduleBuild = $build
    command = "pwsh -File scripts/measure_view_edit.ps1 -ModuleBuild '$ModuleBuild' -Rscript '$Rscript'"
    inputNewick = '((A:1,B:1.2):1,(C:2,D:5):2);'
    layout = 'rect'
    font = 'Arial 12'
    canvas = @(1000,800)
    viewport = @(860,620)
    logicalZoom = @(1.0,1.25,1.5)
    panOffsets = @(@(0,0),@(48,36),@(96,72))
    snapRadiusViewPixels = 12
    snapToleranceLogicalPixels = 1e-9
    geometryToleranceLogicalPixels = 1e-12
    pixelTolerance = @{ meanNormalizedRgb = 1e-4; maxChannel = 2 }
} | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/manifest.json"
git status --short | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/git-status.txt"

$env:LC_ALL = $env:LC_CTYPE = $env:LANG = 'C'
& $Rscript --vanilla scripts/measure_view_edit.R prepare $work $logs 2>&1 |
    Tee-Object -FilePath "$logs/prepare.log"
& $javac --release 25 -encoding UTF-8 -cp $jars -d $bridge $bridgeSources 2>&1 |
    Tee-Object -FilePath "$logs/bridge-build.log"
& $jar --create --file "$work/yytree-bridge.jar" -C $bridge .
& $javac --release 25 -encoding UTF-8 -cp $classpath -d $tests $testSources 2>&1 |
    Tee-Object -FilePath "$logs/tests-build.log"
$inputs = @('eGPS.args', "$work/base.json", "$work/yytree-bridge.jar", "$env:WINDIR/Fonts/arial.ttf",
    'rPackage/R/tree.R', 'rPackage/R/layers.R', 'rPackage/R/runtime.R',
    'scripts/measure_view_edit.ps1', 'scripts/measure_view_edit.R') + $testSources +
    @(Get-ChildItem -LiteralPath 'dependency-egps' -File -Filter '*.jar' | ForEach-Object FullName)
Get-FileHash -LiteralPath $inputs -Algorithm SHA256 |
    Export-Csv -LiteralPath "$logs/sha256.csv" -Encoding UTF8NoBOM

foreach ($regression in $regressions) {
    & $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath "api.rpython.yytree.$regression" 2>&1 |
        Tee-Object -FilePath "$logs/$regression.log"
}
& $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.MeasureViewEdit capture $work $logs 2>&1 |
    Tee-Object -FilePath "$logs/java-capture.log"
& $Rscript --vanilla scripts/measure_view_edit.R replay $work $logs 2>&1 |
    Tee-Object -FilePath "$logs/r-replay.log"
& $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.MeasureViewEdit verify $work $logs 2>&1 |
    Tee-Object -FilePath "$logs/java-verify.log"
