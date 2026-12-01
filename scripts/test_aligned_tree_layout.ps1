$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
Set-Location -LiteralPath $projectRoot
New-Item -ItemType Directory -Force -Path 'temp', 'logs', 'temp/scale-bar' | Out-Null
$mainClasses = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testClasses = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/aligned-tree-layout'))
if (-not $testClasses.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output' }
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat 2>&1 | Tee-Object -FilePath 'logs/aligned-tree-build.log'
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { throw 'Production Java compilation failed' }
if (Test-Path -LiteralPath $testClasses) { Remove-Item -LiteralPath $testClasses -Recurse -Force }
New-Item -ItemType Directory -Force -Path $testClasses | Out-Null
$testSourcePaths = Get-ChildItem -LiteralPath 'src/test' -Filter '*.java' -File -Recurse |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/aligned-tree-test-sources.txt'), [string[]]$testSourcePaths, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & javac -encoding UTF-8 -d $testClasses -cp "$mainClasses;dependency-egps/*" '@temp/aligned-tree-test-sources.txt' 2>&1 |
        Tee-Object -FilePath 'logs/aligned-tree-build.log' -Append
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { throw 'Test Java compilation failed' }
$tests = @(
    'module.evolview.phylotree.visualization.layout.CircularBoundaryRegressionTest',
    'module.evolview.phylotree.visualization.layout.CircularGeometryRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.AlignedTreeLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeLayoutControlsRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeViewStateRegressionTest',
    'test.module.evolview.gfamily.work.listener.TreeSelectionRegressionTest',
    'module.evolview.moderntreeviewer.TreeSettingsRegressionTest',
    'module.evolview.moderntreeviewer.TreeParameterAuditTest',
    'module.evolview.phylotree.visualization.layout.ScaleBarRegressionTest',
    'module.evolview.phylotree.visualization.layout.ReferenceAxisRegressionTest'
)
('Validation started: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')) | Set-Content -LiteralPath 'logs/aligned-tree-tests.log' -Encoding utf8
foreach ($test in $tests) {
    $headless = if ($test -like 'module.evolview.moderntreeviewer.*') { 'false' } else { 'true' }
    & java "-Djava.awt.headless=$headless" -cp "$testClasses;$mainClasses;dependency-egps/*" $test 2>&1 |
        Tee-Object -FilePath 'logs/aligned-tree-tests.log' -Append
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $test" }
}
