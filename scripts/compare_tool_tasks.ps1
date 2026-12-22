param(
    [Parameter(Mandatory)][string]$BridgeBuild,
    [string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe'
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$build = (Resolve-Path -LiteralPath $BridgeBuild).Path
$id = Get-Date -Format yyyyMMdd-HHmmss-fff
$work = "temp/tool_tasks/$id"
$logs = "logs/tool_tasks/$id"
New-Item -ItemType Directory -Path $work,$logs | Out-Null
$classpath = "$work;$build/yytree-bridge.jar;$build/module;dependency-egps/*"
Write-Output "Technical trial: $id"

function Invoke-TaskR([string]$Stage) {
    & $Rscript --vanilla scripts/compare_tool_tasks.R $Stage $work $logs 2>&1 |
        Tee-Object -FilePath "$logs/r-$Stage.log"
}

function Invoke-TaskJava([string]$Stage) {
    & java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.CompareToolTasks $Stage $work $logs 2>&1 |
        Tee-Object -FilePath "$logs/java-$Stage.log"
}

Invoke-TaskR prepare
$sources = @('scripts/CompareToolTasks.java', 'rPackage/java/src/test/java/api/rpython/yytree/FreeShapeEditorTest.java')
& javac --release 25 -encoding UTF-8 -cp $classpath -d $work $sources
Invoke-TaskJava editor
Invoke-TaskR replay
Invoke-TaskJava yy-results
& python scripts/compare_png_pixels.py "$logs/yy-editor.png" "$logs/yy-reopened.png" |
    Tee-Object -FilePath "$logs/yy-pixel-check.json"
Invoke-TaskJava mtv
Invoke-TaskJava reference
Invoke-TaskR verify-bird
Invoke-TaskJava annotated
Invoke-TaskR ggtree
Invoke-TaskR ggtree-reopen
