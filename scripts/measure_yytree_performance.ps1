param(
    [Parameter(Mandatory)][string]$ModuleBuild,
    [string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$module = (Resolve-Path -LiteralPath $ModuleBuild).Path
$run = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$work = "temp/c6_performance/$run"
$logs = "logs/c6_performance/$run"
$bridge = "$work/bridge"
$runner = "$work/runner"
New-Item -ItemType Directory -Path $work,$logs,$bridge,$runner,"$work/session-temp" | Out-Null
Write-Output "C6 run: $run"

$java = (Get-Command java).Source
$javac = Join-Path (Split-Path -Parent $java) 'javac.exe'
$jar = Join-Path (Split-Path -Parent $java) 'jar.exe'
$dependencies = "$module;dependency-egps/*"
$classpath = "$runner;$work/yytree-bridge.jar;$dependencies"
$testRoot = 'rPackage/java/src/test/java/api/rpython/yytree'
$bridgeSources = @(Get-ChildItem -LiteralPath 'rPackage/java/src/main/java' -Recurse -File -Filter '*.java' |
    ForEach-Object FullName)
$testSources = @('scripts/MeasureYyTreePerformance.java', "$testRoot/YyTreeHoverTest.java",
    "$testRoot/YyTreeCacheSchedulingTest.java")
$processor = Get-ItemPropertyValue -LiteralPath 'HKLM:/HARDWARE/DESCRIPTION/System/CentralProcessor/0' -Name ProcessorNameString
[ordered]@{
    timestamp = (Get-Date).ToString('o')
    git = (git rev-parse HEAD)
    os = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    cpu = $processor
    logicalProcessors = [Environment]::ProcessorCount
    java = (& $java -version 2>&1 | ForEach-Object { $_.ToString() })
    rscript = $Rscript
    moduleBuild = $module
    command = "pwsh -File scripts/measure_yytree_performance.ps1 -ModuleBuild '$ModuleBuild' -Rscript '$Rscript'"
    leaves = @(100,1000,5000)
    treeSeed = '20261210 + leaf count'
    layout = 'rect_align'
    canvas = @(1600,1000)
    viewport = @(1000,700)
    font = 'Arial 11'
    heatmapColumns = 20
    heatmapLimits = @(-3,3)
    rehearsalPerSize = 1
    trialsPerSize = 5
    warmProbeCount = 5
    wheelEvents = 4
    hoverEvents = 20
    stableCachePaints = 20
    workingSetSamplingTargetMs = 40
    jvmHeapLimit = '4g'
    jvmThreadStackSetting = '8m'
} | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/manifest.json"
git status --short | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/git-status.txt"

& $javac --release 25 -encoding UTF-8 -cp $dependencies -d $bridge $bridgeSources 2>&1 |
    Tee-Object -FilePath "$logs/bridge-build.log"
& $jar --create --file "$work/yytree-bridge.jar" -C $bridge .
& $javac --release 25 -encoding UTF-8 -cp $classpath -d $runner $testSources 2>&1 |
    Tee-Object -FilePath "$logs/runner-build.log"
& $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.YyTreeCacheSchedulingTest 2>&1 |
    Tee-Object -FilePath "$logs/cache-regression.log"

$env:LC_ALL = $env:LC_CTYPE = $env:LANG = 'C'
$env:TMPDIR = $env:TMP = $env:TEMP = (Resolve-Path -LiteralPath "$work/session-temp").Path
& $Rscript --vanilla scripts/measure_yytree_performance.R $work $logs $java $classpath 2>&1 |
    Tee-Object -FilePath "$logs/run.log"

$inputs = @('eGPS.args', "$work/yytree-bridge.jar", "$env:WINDIR/Fonts/arial.ttf",
    'rPackage/R/tree.R', 'rPackage/R/layers.R', 'rPackage/R/runtime.R',
    'scripts/measure_yytree_performance.ps1', 'scripts/measure_yytree_performance.R') + $testSources +
    @(Get-ChildItem -LiteralPath 'dependency-egps' -File -Filter '*.jar' | ForEach-Object FullName) +
    @(Get-ChildItem -LiteralPath $work -File -Filter '*.nwk' | ForEach-Object FullName) +
    @(Get-ChildItem -LiteralPath $work -File -Filter 'scene-*.json' | ForEach-Object FullName)
Get-FileHash -LiteralPath $inputs -Algorithm SHA256 |
    Export-Csv -LiteralPath "$logs/sha256.csv" -Encoding UTF8NoBOM
