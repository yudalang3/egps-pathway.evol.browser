$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$buildDirectory = "temp/modern-tree-verification-$([guid]::NewGuid())"
New-Item -ItemType Directory -Path $buildDirectory, 'temp', 'logs' -Force | Out-Null
Get-ChildItem -LiteralPath src -Recurse -Filter '*.java' | ForEach-Object FullName | Set-Content -Path 'temp/modern-tree-sources.txt' -Encoding ASCII
javac -encoding UTF-8 -d $buildDirectory -cp 'dependency-egps/*' '@temp/modern-tree-sources.txt'
if ($LASTEXITCODE -ne 0) { throw 'Java compilation failed.' }
$extensions = @('.svg', '.png', '.jpg', '.gif', '.ico', '.txt', '.properties', '.xml', '.json', '.html', '.fas', '.fasta', '.fa', '.nwk', '.tpv', '.tsv')
$sourceRoot = (Resolve-Path 'src').Path
Get-ChildItem -LiteralPath 'src/module' -Recurse -File | Where-Object { $_.Extension -in $extensions } | ForEach-Object {
    $relative = $_.FullName.Substring($sourceRoot.Length).TrimStart('\', '/')
    $target = Join-Path $buildDirectory $relative
    New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $target -Force
}
New-Item -ItemType Directory -Path (Join-Path $buildDirectory 'META-INF') -Force | Out-Null
foreach ($meta in @('LICENSE', 'NOTICE')) {
    if (Test-Path -LiteralPath $meta) {
        Copy-Item -LiteralPath $meta -Destination (Join-Path $buildDirectory "META-INF/$meta") -Force
    }
}
$tests = @(
    'module.evolview.moderntreeviewer.ModernTreeExamplesTest',
    'module.evolview.moderntreeviewer.TreeSettingsRegressionTest',
    'test.module.evoltreio.FormatAwareNewickParserTest',
    'test.module.evolview.model.tree.NodeUtilsTableTreeTest',
    'test.module.evolview.phylotree.visualization.layout.TreeTipLayoutRegressionTest',
    'test.module.evolview.phylotree.visualization.layout.TreeViewStateRegressionTest'
)
foreach ($test in $tests) {
    java '-Djava.awt.headless=true' -cp "$buildDirectory;dependency-egps/*" $test 2>&1 |
        Tee-Object -FilePath "logs/$($test.Split('.')[-1]).log"
    if ($LASTEXITCODE -ne 0) { throw "$test failed." }
}
jar "-J-Djava.io.tmpdir=$((Resolve-Path 'temp').Path)" --create --file 'temp/modern-tree-examples-verification.jar' -C $buildDirectory .
if ($LASTEXITCODE -ne 0) { throw 'Verification JAR creation failed.' }
python scripts/check_license_compliance.py --jar 'temp/modern-tree-examples-verification.jar'
if ($LASTEXITCODE -ne 0) { throw 'JAR license and data verification failed.' }
java '-Djava.awt.headless=true' -cp 'temp/modern-tree-examples-verification.jar;dependency-egps/*' 'module.evolview.moderntreeviewer.ModernTreeExamplesTest' 2>&1 |
    Tee-Object -FilePath 'logs/ModernTreeExamplesJarTest.log'
if ($LASTEXITCODE -ne 0) { throw 'JAR resource verification failed.' }
