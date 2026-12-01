$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$buildDirectory = "temp/modern-tree-verification-$([guid]::NewGuid())"
$mainClasses = Join-Path $buildDirectory 'main-classes'
$testClasses = Join-Path $buildDirectory 'test-classes'
New-Item -ItemType Directory -Path $mainClasses, $testClasses, 'temp', 'logs' -Force | Out-Null
$utf8NoBom = [Text.UTF8Encoding]::new($false)
$mainSources = Get-ChildItem -LiteralPath 'src/api', 'src/module' -Recurse -File -Filter '*.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/modern-tree-main-sources.txt'), [string[]]$mainSources, $utf8NoBom)
javac -encoding UTF-8 -d $mainClasses -cp 'dependency-egps/*' '@temp/modern-tree-main-sources.txt'
if ($LASTEXITCODE -ne 0) { throw 'Production Java compilation failed.' }
$extensions = @('.svg', '.png', '.jpg', '.gif', '.ico', '.txt', '.properties', '.xml', '.json', '.html', '.fas', '.fasta', '.fa', '.nwk', '.tpv', '.pptx', '.xlsx', '.tsv')
$sourceRoot = (Resolve-Path 'src').Path
Get-ChildItem -LiteralPath 'src/module' -Recurse -File | Where-Object { $_.Extension -in $extensions } | ForEach-Object {
    $relative = $_.FullName.Substring($sourceRoot.Length).TrimStart('\', '/')
    $target = Join-Path $mainClasses $relative
    New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $target -Force
}
New-Item -ItemType Directory -Path (Join-Path $mainClasses 'META-INF') -Force | Out-Null
foreach ($meta in @('LICENSE', 'NOTICE')) {
    if (Test-Path -LiteralPath $meta) {
        Copy-Item -LiteralPath $meta -Destination (Join-Path $mainClasses "META-INF/$meta") -Force
    }
}
$testSources = Get-ChildItem -LiteralPath 'src/test' -Recurse -File -Filter '*.java' |
    Where-Object Name -ne 'ReleaseLaunchProbe.java' |
    ForEach-Object { '"' + $_.FullName.Replace('\', '/') + '"' }
[IO.File]::WriteAllLines((Join-Path $projectRoot 'temp/modern-tree-test-sources.txt'), [string[]]$testSources, $utf8NoBom)
javac -encoding UTF-8 -d $testClasses -cp "$mainClasses;dependency-egps/*" '@temp/modern-tree-test-sources.txt'
if ($LASTEXITCODE -ne 0) { throw 'Test Java compilation failed.' }
$tests = @(
    'module.evolview.moderntreeviewer.ModernTreeExamplesTest',
    'module.evolview.moderntreeviewer.TreeSettingsRegressionTest',
    'test.module.evoltreio.FormatAwareNewickParserTest',
    'test.module.evolview.model.tree.NodeUtilsTableTreeTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeViewStateRegressionTest'
)
foreach ($test in $tests) {
    java '-Djava.awt.headless=true' -cp "$testClasses;$mainClasses;dependency-egps/*" $test 2>&1 |
        Tee-Object -FilePath "logs/$($test.Split('.')[-1]).log"
    if ($LASTEXITCODE -ne 0) { throw "$test failed." }
}
jar "-J-Djava.io.tmpdir=$((Resolve-Path 'temp').Path)" --create --file 'temp/modern-tree-examples-verification.jar' -C $mainClasses .
if ($LASTEXITCODE -ne 0) { throw 'Verification JAR creation failed.' }
python scripts/check_license_compliance.py --jar 'temp/modern-tree-examples-verification.jar'
if ($LASTEXITCODE -ne 0) { throw 'JAR license and data verification failed.' }
java '-Djava.awt.headless=true' -cp "$testClasses;temp/modern-tree-examples-verification.jar;dependency-egps/*" 'module.evolview.moderntreeviewer.ModernTreeExamplesTest' 2>&1 |
    Tee-Object -FilePath 'logs/ModernTreeExamplesJarTest.log'
if ($LASTEXITCODE -ne 0) { throw 'JAR resource verification failed.' }
