param([switch]$UpdateReference)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
Set-Location -LiteralPath $projectRoot
$buildTarget = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testTarget = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/advanced-parameters'))
if (-not $buildTarget.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Build output must stay inside the workspace.' }
if (-not $testTarget.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Test output must stay inside the workspace.' }
New-Item -ItemType Directory -Force (Join-Path $projectRoot 'temp'), (Join-Path $projectRoot 'logs') | Out-Null
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat *> logs/advanced-build.log
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { Get-Content logs/advanced-build.log; throw 'Production compilation failed.' }
if (Test-Path -LiteralPath $testTarget) { Remove-Item -LiteralPath $testTarget -Recurse -Force }
New-Item -ItemType Directory -Force $testTarget | Out-Null
$testSources = Get-ChildItem -LiteralPath 'src/test' -Recurse -File -Filter '*.java' |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/advanced-test-sources.txt'), [string[]]$testSources, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & javac '-J-Duser.language=en' -encoding UTF-8 -d $testTarget -cp "$buildTarget;dependency-egps/*" '@temp/advanced-test-sources.txt' *>> logs/advanced-build.log
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { Get-Content logs/advanced-build.log; throw 'Test compilation failed.' }
$testClasspath = "$testTarget;$buildTarget;dependency-egps/*"
$tests = @(
    'module.evolview.moderntreeviewer.TreeSettingsRegressionTest',
    'module.evolview.moderntreeviewer.TreeParameterAuditTest',
    'module.evolview.moderntreeviewer.CreativeModeRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeViewStateRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeLayoutControlsRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest'
    'test.module.evolview.phylotree.visualization.layout.LeafLabelStateInitializerTest'
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutCalculatorTest'
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutWorkerTest'
)
foreach ($test in $tests) {
    $testName = $test.Split('.')[-1]
    $headless = if ($testName -in @('TreeSettingsRegressionTest', 'TreeParameterAuditTest')) { 'false' } else { 'true' }
    & java "-Djava.awt.headless=$headless" -cp $testClasspath $test *> "logs/advanced-$testName.log"
    if ($LASTEXITCODE -ne 0) { Get-Content "logs/advanced-$testName.log" -Tail 25; throw "$testName failed." }
    Write-Output "$testName passed"
}
if ($UpdateReference) {
    & java '-Djava.awt.headless=true' -cp $testClasspath module.evolview.moderntreeviewer.TreeParameterAuditTest --write-docs
    if ($LASTEXITCODE -ne 0) { throw 'Parameter reference generation failed.' }
}
