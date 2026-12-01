$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$classes = @(
    'module.evolview.pathwaybrowser.P3BoundaryTest',
    'module.evolview.pathwaybrowser.RemainingDataRegressionTest',
    'module.evolview.pathwaybrowser.FollowupExportTest',
    'module.evolview.pathwaybrowser.FollowupGeometryTest',
    'module.evolview.pathwaybrowser.gui.analysis.panel.RemainingGraphicsRegressionTest',
    'module.evolview.pathwaybrowser.gui.analysis.panel.RemainingCanvasLifecycleTest',
    'module.evolview.pathwaybrowser.RemainingImportLifecycleTest',
    'module.evolview.pathwaybrowser.PathwayReviewRegressionTest',
    'module.evolview.pathwaybrowser.gui.analysis.panel.AnalysisPanelDataPreparationTest',
    'test.module.evolview.pathwaybrowser.gui.analysis.panel.AbstractAnalysisPanelAsyncTest',
    'module.evolview.pathwaybrowser.gui.analysis.panel.AnalysisPanelLoadVersionTest',
    'module.evolview.pathwaybrowser.io.PathwayExampleDirectoryTest',
    'module.evolview.pathwaybrowser.io.PathwayBrowserExamplesTest',
    'module.evolview.pathwaybrowser.PathwayBrowserWorkflowTest'
)
New-Item -ItemType Directory -Force logs,temp | Out-Null
$output = [IO.Path]::GetFullPath((Join-Path (Get-Location) 'out/production/egps-pathway.evol.browser'))
if (!$output.StartsWith((Get-Location).Path + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe build output' }
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat *> logs/remaining-fix-build.log
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { throw 'Compilation failed' }
$testOutput = [IO.Path]::GetFullPath((Join-Path (Get-Location) 'out/test-classes/pathway-remaining-fixes'))
if (!$testOutput.StartsWith((Get-Location).Path + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output' }
if (Test-Path -LiteralPath $testOutput) { Remove-Item -LiteralPath $testOutput -Recurse -Force }
New-Item -ItemType Directory -Force $testOutput | Out-Null
$testSources = 'temp/remaining-fix-test-sources.txt'
$testSourcePaths = Get-ChildItem -Path src/test -Recurse -File -Filter *.java |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path (Get-Location) $testSources), [string[]]$testSourcePaths, [Text.UTF8Encoding]::new($false))
$mainClasspath = "$output;dependency-egps/*"
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & javac -encoding UTF-8 -d $testOutput -cp $mainClasspath "@$testSources" *> logs/remaining-fix-test-build.log
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { throw 'Test compilation failed. See logs/remaining-fix-test-build.log' }
$testClasspath = "$testOutput;$mainClasspath"
$results = @()
foreach ($class in $classes) {
    $name = $class.Split('.')[-1]
    $logPath = "logs/remaining-$name.log"
    $started = Get-Date
    $prevErrorAction = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & java '@eGPS.args' "-Duser.home=temp/acceptance-$name" -cp $testClasspath $class *> $logPath
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevErrorAction
    }
    $results += [pscustomobject]@{Test=$name;ExitCode=$code;Seconds=[math]::Round(((Get-Date)-$started).TotalSeconds,2);Log=$logPath}
    $results | ConvertTo-Json | Set-Content logs/remaining-test-results.json -Encoding utf8
    Write-Output "$name exit=$code"
    if ($code -ne 0) { throw "$name failed; see $logPath" }
}
