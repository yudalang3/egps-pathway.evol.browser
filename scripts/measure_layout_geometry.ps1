param(
    [string]$Rscript = 'C:/R_envs/R-4.5.2/bin/Rscript.exe',
    [string]$Jdk = $env:JAVA_HOME
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$java = if ($Jdk) { Join-Path $Jdk 'bin/java.exe' } else { (Get-Command java).Source }
$javac = Join-Path (Split-Path $java) 'javac.exe'
$jar = Join-Path (Split-Path $java) 'jar.exe'
$runId = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$work = "temp/layout_geometry/$runId"
$logs = "logs/layout_geometry/$runId"
$module = "$work/module"
$bridge = "$work/bridge"
$tests = "$work/runner"
$bridgeJar = "$work/yytree-bridge.jar"
New-Item -ItemType Directory -Path $work,$logs,$module,$bridge,$tests | Out-Null
Write-Output "Artifacts: $logs and $work"

try {
    & $Rscript --vanilla scripts/measure_layout_geometry.R prepare $work $logs 2>&1 |
        Tee-Object -FilePath "$logs/prepare.txt"
    $moduleSources = Get-ChildItem src/api,src/module -Recurse -File -Filter '*.java' |
        ForEach-Object { '"' + $_.FullName.Replace('\','/') + '"' }
    $moduleSources | Set-Content -Encoding UTF8NoBOM -LiteralPath "$work/module-sources.txt"
    & $javac --release 25 -encoding UTF-8 -cp 'dependency-egps/*' -d $module "@$work/module-sources.txt" 2>&1 |
        Tee-Object -FilePath "$logs/module-build.txt"
    $bridgeSources = Get-ChildItem rPackage/java/src/main/java -Recurse -File -Filter '*.java' |
        ForEach-Object FullName
    & $javac --release 25 -encoding UTF-8 -cp "$module;dependency-egps/*" -d $bridge $bridgeSources 2>&1 |
        Tee-Object -FilePath "$logs/bridge-build.txt"
    & $jar --create --file $bridgeJar -C $bridge .
    $classpath = "$tests;$bridgeJar;$module;dependency-egps/*"
    $testSources = @('scripts/MeasureLayoutGeometry.java', 'rPackage/java/src/test/java/api/rpython/yytree/YyTreeGeometryTest.java')
    & $javac --release 25 -encoding UTF-8 -cp $classpath -d $tests $testSources 2>&1 |
        Tee-Object -FilePath "$logs/runner-build.txt"

    $inputs = (Import-Csv -Delimiter ([char]9) "$logs/tree-inputs.tsv").path
    $fingerprintPaths = @($inputs) + @(Get-ChildItem dependency-egps -File -Filter '*.jar' | ForEach-Object FullName) +
        @(Get-ChildItem $logs -File -Filter 'annotations-*.tsv' | ForEach-Object FullName) +
        @(Get-ChildItem $work -File -Filter '*.json' | ForEach-Object FullName) +
        @($bridgeJar, 'scripts/MeasureLayoutGeometry.java', 'scripts/measure_layout_geometry.R',
          'scripts/measure_layout_geometry.ps1', 'eGPS.args', "$env:WINDIR/Fonts/arial.ttf")
    Get-FileHash -LiteralPath $fingerprintPaths -Algorithm SHA256 |
        Export-Csv -NoTypeInformation -Encoding UTF8NoBOM -LiteralPath "$logs/sha256.csv"
    git status --short | Set-Content -LiteralPath "$logs/git-status.txt"
    git diff --binary | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/git-diff.patch"
    [ordered]@{
        timezone = (Get-TimeZone).Id
        timestamp = (Get-Date).ToString('o')
        commit = (git rev-parse HEAD)
        os = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
        architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
        rscript = $Rscript
        java = $java
        javaVersion = (& $java -version 2>&1 | ForEach-Object { $_.ToString() })
        command = "pwsh -File scripts/measure_layout_geometry.ps1 -Rscript '$Rscript' -Jdk '$(Split-Path (Split-Path $java))'"
        trees = @(23,57,193)
        layouts = @('arch','arch_align','rect','rect_align','circ','circ_align','fan180')
        circleStartDegrees = 0
        circleExtentDegrees = 360
        fanExtentDegrees = 180
        canvasFactors = @{ wide = @(16,9); square = @(12,12); tall = @(9,16) }
        baseScale = 100
        search = @{ start = 16; step = 4; end = 384 }
        margin = 24
        font = 'Arial Regular'
        fontSize = 12
        labelGap = 6
        labelAlign = 'left'
        tracks = @{ columns = @('Group','Value'); width = 16; gap = 4; limits = @(0,1) }
        areaTolerancePx2 = 0.25
        curveFlatnessPx = 0.01
        nonhorizontalThresholdDegrees = 1
    } | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8NoBOM -LiteralPath "$logs/manifest.json"

    & $java '@eGPS.args' '-Djava.awt.headless=true' -cp $classpath api.rpython.yytree.YyTreeGeometryTest 2>&1 |
        Tee-Object -FilePath "$logs/regression.txt"
    & $java '@eGPS.args' '-Djava.awt.headless=true' -Xmx2g -cp $classpath api.rpython.yytree.MeasureLayoutGeometry $work $logs 2>&1 |
        Tee-Object -FilePath "$logs/run.txt"
    & $Rscript --vanilla scripts/measure_layout_geometry.R verify $work $logs 2>&1 |
        Tee-Object -FilePath "$logs/verification.txt"
} catch {
    $_ | Out-String | Set-Content -LiteralPath "$logs/failure.txt"
    throw
}
