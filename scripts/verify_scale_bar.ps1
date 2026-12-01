$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
Set-Location -LiteralPath $projectRoot
$buildOutput = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testOutput = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/scale-bar'))
if (-not $testOutput.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output.' }
$temporaryOutput = Join-Path $projectRoot 'temp/scale-bar'
$logOutput = Join-Path $projectRoot 'logs'
New-Item -ItemType Directory -Force $temporaryOutput, $logOutput | Out-Null

$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & java -version 2>&1 | ForEach-Object { "$_" } | Tee-Object (Join-Path $logOutput 'scale-bar-java.log')
    & cmd /c compile.bat 2>&1 |
        ForEach-Object { "$_" } | Tee-Object (Join-Path $logOutput 'scale-bar-compile.log')
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { throw 'Production Java compilation failed.' }

if (Test-Path -LiteralPath $testOutput) { Remove-Item -LiteralPath $testOutput -Recurse -Force }
New-Item -ItemType Directory -Force $testOutput | Out-Null
$sourceList = Join-Path $temporaryOutput 'test-sources.txt'
$testSources = Get-ChildItem -LiteralPath 'src/test' -Recurse -File -Filter '*.java' |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines($sourceList, [string[]]$testSources, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & javac -encoding UTF-8 -d $testOutput -cp "$buildOutput;dependency-egps/*" "@$sourceList" 2>&1 |
        ForEach-Object { "$_" } | Tee-Object (Join-Path $logOutput 'scale-bar-compile.log') -Append
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { throw 'Test Java compilation failed.' }

$tests = @(
    'module.evolview.phylotree.visualization.layout.ScaleBarRegressionTest',
    'module.evolview.phylotree.visualization.layout.ReferenceAxisRegressionTest',
    'module.evolview.phylotree.visualization.layout.ScaleBarControlsRegressionTest',
    'module.evolview.moderntreeviewer.TreeParameterAuditTest',
    'test.module.evolview.phylotree.visualization.layout.TreeLayoutControlsRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutCalculatorTest',
    'test.module.evolview.phylotree.visualization.layout.UnrootedLayoutWorkerTest',
    'module.evolview.moderntreeviewer.CreativeModeRegressionTest'
)
$summary = Join-Path $logOutput 'scale-bar-verification.tsv'
"Test`tResult" | Set-Content -LiteralPath $summary -Encoding utf8
foreach ($test in $tests) {
    $testName = $test.Split('.')[-1]
    & java -cp "$testOutput;$buildOutput;dependency-egps/*" $test 2>&1 |
        ForEach-Object { "$_" } | Tee-Object (Join-Path $logOutput "scale-bar-$testName.log")
    $result = if ($LASTEXITCODE -eq 0) { 'PASS' } else { 'FAIL' }
    "$test`t$result" | Add-Content -LiteralPath $summary -Encoding utf8
    if ($result -eq 'FAIL') { throw "Regression failed: $test" }
}
Write-Output 'All 9 scale-bar and related regression entry points passed.'
