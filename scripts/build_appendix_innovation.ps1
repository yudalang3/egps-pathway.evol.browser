# Run from a Windows checkout with JDK 25 on PATH.
param(
    [string]$Egps = '../../../eGPS_v2_windows_x64_selfTest',
    [string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe'
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $installation = (Resolve-Path -LiteralPath $Egps).Path
    $java = Join-Path $installation 'jre/bin/java.exe'
    $classes = 'temp/appendix-innovation/classes'
    $classpath = "$classes;rPackage/inst/java/yytree-bridge.jar;$installation/dependency-egps/*"
    & $Rscript --vanilla scripts/render_appendix_innovation.R $installation
    if ($LASTEXITCODE -ne 0) { throw 'The CYP data or the yytree render failed.' }

    & javac --release 25 -encoding UTF-8 -cp $classpath -d $classes scripts/CaptureAppendixInnovation.java
    if ($LASTEXITCODE -ne 0) { throw 'Could not compile the component capture driver.' }
    foreach ($mode in 'hover', 'settings') {
        & $java "@$installation/eGPS2.args" -cp $classpath api.rpython.yytree.CaptureAppendixInnovation $mode
        if ($LASTEXITCODE -ne 0) { throw "Failed to verify $mode." }
        Write-Output "Verified $mode."
    }
} finally {
    Pop-Location
}
