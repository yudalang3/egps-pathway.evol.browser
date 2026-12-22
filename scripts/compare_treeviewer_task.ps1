param(
    [Parameter(Mandatory)][string]$TreeViewerCommandLine,
    [Parameter(Mandatory)][string]$LogDirectory
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
if (Test-Path -LiteralPath "$LogDirectory/treeviewer-edited.nwk") {
    throw 'Use a fresh evidence directory for each repeat.'
}
$steps = @(
    'open src/module/evolview/moderntreeviewer/examples/04-bird-orders.nwk',
    'y',
    'module enable Prune node',
    'option select Node',
    'option set "Ciconiiformes"',
    'option select Position',
    'option set 0',
    'update',
    'module enable Change attribute',
    'option select Node',
    'option set "Tinamiformes"',
    'option select Attribute',
    'option set Length',
    'option select Attribute type',
    'option set Number',
    'option select New value',
    'option set 20.8',
    'update',
    "newick $LogDirectory/treeviewer-edited.nwk",
    'exit'
)
$steps | Set-Content -Encoding UTF8NoBOM -LiteralPath "$LogDirectory/treeviewer-commands.txt"
$steps | & $TreeViewerCommandLine 2>&1 | Tee-Object -FilePath "$LogDirectory/treeviewer-run.log"
if (-not (Test-Path -LiteralPath "$LogDirectory/treeviewer-edited.nwk")) {
    throw 'TreeViewer did not produce the requested Newick file.'
}
