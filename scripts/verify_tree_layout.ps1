$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
Set-Location -LiteralPath $projectRoot
$buildDirectory = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testDirectory = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/tree-layout'))
if (-not $testDirectory.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output.' }
New-Item -ItemType Directory -Path 'temp', 'logs' -Force | Out-Null
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat *> logs/tree-layout-build.log
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { Get-Content logs/tree-layout-build.log; throw 'Production Java compilation failed.' }
if (Test-Path -LiteralPath $testDirectory) { Remove-Item -LiteralPath $testDirectory -Recurse -Force }
New-Item -ItemType Directory -Path $testDirectory -Force | Out-Null
$testSources = Get-ChildItem -LiteralPath 'src/test' -Recurse -File -Filter '*.java' |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/tree-layout-test-sources.txt'), [string[]]$testSources, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    javac -encoding UTF-8 -d $testDirectory -cp "$buildDirectory;dependency-egps/*" '@temp/tree-layout-test-sources.txt' *>> logs/tree-layout-build.log
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { Get-Content logs/tree-layout-build.log; throw 'Test Java compilation failed.' }

$tests = @(
    'TreeViewStateRegressionTest',
    'TreeLayoutControlsRegressionTest',
    'TreeTipLayoutRegressionTest',
    'LeafLabelStateInitializerTest',
    'UnrootedLayoutWorkerTest',
    'UnrootedLayoutCalculatorTest'
)
foreach ($test in $tests) {
    java '-Djava.awt.headless=true' -cp "$testDirectory;$buildDirectory;dependency-egps/*" "test.module.evolview.phylotree.visualization.layout.$test" |
        Tee-Object -FilePath "logs/$test.log"
    if ($LASTEXITCODE -ne 0) { throw "$test failed." }
}

$parserTests = @('FormatAwareNewickParserTest', 'NewickFormatExceptionTest', 'TestNewickParserErrorMessages')
foreach ($test in $parserTests) {
    java '-Djava.awt.headless=true' -cp "$testDirectory;$buildDirectory;dependency-egps/*" "test.module.evoltreio.$test" |
        Tee-Object -FilePath "logs/$test.log"
    if ($LASTEXITCODE -ne 0) { throw "$test failed." }
}
