param([string]$Build)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$dest='manuscripts/MTV_benchmark_20261221/software'
$backup='orig_matrials/MTV_software_20261221'
$module="$Build/module"
New-Item -ItemType Directory -Force $dest,$backup,"$module/META-INF" | Out-Null
Copy-Item LICENSE,NOTICE "$module/META-INF/"
$root=(Resolve-Path src).Path
Get-ChildItem src/module -Recurse -File | Where-Object { $_.Extension -in '.svg','.png','.jpg','.gif','.ico','.txt','.properties','.xml','.json','.html','.fas','.fasta','.fa','.nwk','.tpv','.pptx','.xlsx','.tsv' } | ForEach-Object {
    $target=Join-Path $module ([IO.Path]::GetRelativePath($root,$_.FullName))
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $target
}
$jar="$dest/egps-pathway.browser-0.0.1.jar"
jar --create --file $jar -C $module .
python scripts/check_license_compliance.py --jar $jar *> logs/tool_tasks/20261221-regression/license.log
Copy-Item "$Build/yytree_0.1.0.tar.gz" $dest
if (!(Test-Path "$backup/yytree-bridge.jar")) {Copy-Item rPackage/inst/java/yytree-bridge.jar $backup}
Copy-Item "$Build/yytree-bridge.jar" rPackage/inst/java/yytree-bridge.jar -Force
$prod='out/production/egps-pathway.evol.browser'
if (Test-Path $prod) {
    foreach($part in 'gfamily/work/listener/TreeListener','gfamily/work/gui/tree/PhylogeneticTreePanel','moderntreeviewer/gui/CreativeModeTaskPanel') {
        Get-ChildItem "$module/module/evolview/$part*.class" | Where-Object { $_.BaseName.Split('$')[0] -eq (Split-Path $part -Leaf) } | ForEach-Object {
            $target=Join-Path "$prod/module/evolview" (Split-Path $part)
            New-Item -ItemType Directory -Force $target | Out-Null
            Copy-Item -LiteralPath $_.FullName -Destination $target
        }
    }
}
Get-FileHash $jar,"$dest/yytree_0.1.0.tar.gz","$Build/yytree-bridge.jar" | Select-Object Hash,@{Name='File';Expression={Split-Path $_.Path -Leaf}} | Export-Csv "$dest/SHA256.csv" -NoTypeInformation
Get-ChildItem $dest | Select-Object Name,Length
