param(
    [Parameter(Mandatory)][string]$TreeViewerCommandLine,
    [Parameter(Mandatory)][string]$LogDirectory
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)

function Invoke-TreeViewerSteps([string]$Run, [string[]]$Steps) {
    $Steps | Set-Content -Encoding UTF8NoBOM "$LogDirectory/$Run-commands.txt"
    $Steps | & $TreeViewerCommandLine 2>&1 | Tee-Object -FilePath "$LogDirectory/$Run.log"
    if (Select-String -LiteralPath "$LogDirectory/$Run.log" -Pattern 'An error occurred while executing command') {
        throw "TreeViewer reported a command failure in $Run."
    }
}

if (Test-Path -LiteralPath "$LogDirectory/project.nex") {
    throw 'Use a fresh results directory for this run.'
}
Invoke-TreeViewerSteps 'save' @(
    'open data/case_study/human_cyp57/human_cyp57_bionj.nwk',
    'y',
    'module enable Branches',
    'module enable Labels',
    'update',
    "svg $LogDirectory/treeviewer-cyp57-rectangular.svg",
    "newick $LogDirectory/treeviewer-cyp57.nwk",
    'module enable Circular',
    'update',
    "svg $LogDirectory/treeviewer-cyp57-circular.svg",
    "nexus modules loaded $LogDirectory/project.nex",
    'n',
    'exit'
)
Invoke-TreeViewerSteps 'reopen' @(
    "open $LogDirectory/project.nex",
    'y',
    'y',
    'module list enabled',
    'update',
    "svg $LogDirectory/reopened.svg",
    "newick $LogDirectory/reopened.nwk",
    'exit'
)
foreach ($trial in 1..3) {
    $trialDirectory = "$LogDirectory/t4-$trial"
    New-Item -ItemType Directory -Path $trialDirectory | Out-Null
    & "$PSScriptRoot/compare_treeviewer_task.ps1" -TreeViewerCommandLine $TreeViewerCommandLine -LogDirectory $trialDirectory
}
foreach ($file in @('treeviewer-cyp57-rectangular.svg','treeviewer-cyp57-circular.svg',
                    'treeviewer-cyp57.nwk','project.nex','reopened.svg','reopened.nwk')) {
    if (!(Test-Path -LiteralPath "$LogDirectory/$file" -PathType Leaf)) { throw "Missing output $file" }
}
