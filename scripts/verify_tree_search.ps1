#requires -Version 7.0
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
Set-Location -LiteralPath $projectRoot
$buildTarget = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/production/egps-pathway.evol.browser'))
$testTarget = [IO.Path]::GetFullPath((Join-Path $projectRoot 'out/test-classes/tree-search'))
if (-not $testTarget.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unsafe test output.' }
New-Item -ItemType Directory -Force 'temp/tree-search', 'logs' | Out-Null
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & cmd /c compile.bat *> logs/tree-search-build.log
    $buildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($buildExitCode -ne 0) { Get-Content logs/tree-search-build.log; throw 'Production compilation failed.' }
if (Test-Path -LiteralPath $testTarget) { Remove-Item -LiteralPath $testTarget -Recurse -Force }
New-Item -ItemType Directory -Force $testTarget | Out-Null
$testSources = Get-ChildItem -LiteralPath 'src/test' -Recurse -File -Filter '*.java' |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/tree-search/test-sources.txt'), [string[]]$testSources, [Text.UTF8Encoding]::new($false))
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & javac '-J-Duser.language=en' -encoding UTF-8 -d $testTarget -cp "$buildTarget;dependency-egps/*" '@temp/tree-search/test-sources.txt' *>> logs/tree-search-build.log
    $testBuildExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevErrorAction
}
if ($testBuildExitCode -ne 0) { Get-Content logs/tree-search-build.log; throw 'Test compilation failed.' }
& java '-Djava.awt.headless=false' -cp "$testTarget;$buildTarget;dependency-egps/*" module.evolview.moderntreeviewer.TreeSearchRegressionTest *> logs/tree-search-after.log
Get-Content logs/tree-search-after.log
if ($LASTEXITCODE -ne 0) { throw 'Tree search regression failed.' }
