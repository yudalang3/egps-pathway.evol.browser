param(
    [Parameter(Mandatory)][string]$ModuleBuild,
    [string]$Run = (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$build = (Resolve-Path -LiteralPath $ModuleBuild).Path
$work = "temp/figure_3/$Run"
$logs = "logs/figure_3/$Run"
New-Item -ItemType Directory -Force -Path $work,$logs,"$work/classes" | Out-Null
$java = (Get-Command java).Source
$javac = Join-Path (Split-Path -Parent $java) 'javac.exe'
$rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe'
$classpath = "$work/classes;$build;dependency-egps/*"
$sources = @(Get-ChildItem -LiteralPath 'rPackage/java/src/main/java' -Recurse -File -Filter '*.java' |
    ForEach-Object FullName) + @('scripts/CaptureFigure3.java',
    'rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java')

[ordered]@{
    timestamp = (Get-Date).ToString('o')
    commit = (git rev-parse HEAD)
    os = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    java = (& $java -version 2>&1 | ForEach-Object { $_.ToString() })
    moduleBuild = $build
    rscript = $rscript
    renderer = 'yytree Java2D/Batik, headless Swing'
} | ConvertTo-Json | Set-Content -Encoding UTF8NoBOM "$logs/environment.json"
$inputs = $sources + @(Get-ChildItem data/case_study/human_cyp57 -File -Filter 'human_cyp57_*' |
    ForEach-Object FullName) + @('scripts/build_figure_3.ps1', 'scripts/prepare_figure_3.R',
    'rPackage/R/tree.R', 'rPackage/R/layers.R', 'rPackage/R/runtime.R', "$env:WINDIR/Fonts/arial.ttf")
Get-FileHash -LiteralPath $inputs | Export-Csv -Encoding UTF8NoBOM "$logs/inputs-sha256.csv"

$env:LC_ALL = $env:LC_CTYPE = $env:LANG = 'C'
& $rscript --vanilla scripts/prepare_figure_3.R prepare $work $logs 2>&1 |
    Tee-Object "$logs/prepare.log"
& $javac --release 25 -encoding UTF-8 -cp $classpath -d "$work/classes" $sources 2>&1 |
    Tee-Object "$logs/build.log"
& $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.CaptureFigure3 capture $work $logs 2>&1 |
    Tee-Object "$logs/capture.log"
& $rscript --vanilla scripts/prepare_figure_3.R replay $work $logs 2>&1 |
    Tee-Object "$logs/replay.log"
& $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.CaptureFigure3 replay $work $logs 2>&1 |
    Tee-Object "$logs/render-replay.log"
python scripts/render_figure_3.py $Run
