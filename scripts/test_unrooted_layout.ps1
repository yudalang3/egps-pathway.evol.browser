$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
Set-Location -LiteralPath $projectRoot
New-Item -ItemType Directory -Force -Path 'temp', 'logs' | Out-Null
$javaCompiler = (Get-Command javac).Source
$javaRuntime = (Get-Command java).Source
$mainClasses = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testClasses = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/unrooted-layout'))
if (-not $testClasses.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output' }
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat 2>&1 | Tee-Object -FilePath 'logs/unrooted-build.log'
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
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/unrooted-test-sources.txt'), [string[]]$testSourcePaths, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & $javaCompiler -encoding UTF-8 -d $testClasses -cp "$mainClasses;dependency-egps/*" '@temp/unrooted-test-sources.txt' 2>&1 |
        Tee-Object -FilePath 'logs/unrooted-build.log' -Append
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { throw 'Test Java compilation failed' }
$tests = @(
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutCalculatorTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutWorkerTest',
    'test.module.evolview.phylotree.visualization.layout.LeafLabelStateInitializerTest',
    'test.api.rpython.ExternalLanguageApiStructureTest',
    'test.module.evoltreio.FormatAwareNewickParserTest',
    'test.module.evolview.model.tree.NodeUtilsTableTreeTest'
)
('Validation started: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')) | Set-Content -LiteralPath 'logs/unrooted-tests.log' -Encoding utf8
foreach ($test in $tests) {
    & $javaRuntime '-Djava.awt.headless=true' -cp "$testClasses;$mainClasses;dependency-egps/*" $test 2>&1 |
        Tee-Object -FilePath 'logs/unrooted-tests.log' -Append
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $test" }
}
