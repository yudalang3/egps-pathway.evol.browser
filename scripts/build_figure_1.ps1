param(
    [Parameter(Mandatory)][string]$ModuleBuild,
    [Parameter(Mandatory)][string]$AuditScripts,
    [string]$Run = (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$module = (Resolve-Path -LiteralPath $ModuleBuild).Path
$work = "temp/figure_1/$Run"
$logs = "logs/figure_1/$Run"
New-Item -ItemType Directory -Force -Path $work,$logs,"$work/classes" | Out-Null
$cp = "$module;dependency-egps/*"
$env:LC_ALL = $env:LC_CTYPE = $env:LANG = 'C'
[ordered]@{
    timestamp = (Get-Date).ToString('o')
    commit = (git rev-parse HEAD)
    moduleBuild = $module
    os = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    java = (& java -version 2>&1 | ForEach-Object { $_.ToString() })
    python = (& python --version)
    node = (& node --version)
} | ConvertTo-Json | Set-Content -Encoding UTF8NoBOM "$logs/environment.json"

javac -encoding UTF-8 --release 25 -cp $cp -d "$work/classes" scripts/CaptureFigure1Trace.java
java '@eGPS.args' '-Djava.awt.headless=true' -cp "$work/classes;$cp" CaptureFigure1Trace $work $logs
& C:/R_envs/R-4.5.2/bin/Rscript.exe --vanilla scripts/check_figure_1_trace.R $logs
python scripts/render_figure_1.py $Run --audit-scripts $AuditScripts
