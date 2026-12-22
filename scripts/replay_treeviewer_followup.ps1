param(
    [Parameter(Mandatory)][string]$TreeViewerCommandLine,
    [Parameter(Mandatory)][string]$WorkDirectory,
    [Parameter(Mandatory)][string]$LogDirectory
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)

function Invoke-TreeViewer([string]$Name, [string[]]$Steps) {
    $Steps | Set-Content -Encoding UTF8NoBOM "$LogDirectory/$Name-commands.txt"
    $Steps | & $TreeViewerCommandLine *> "$LogDirectory/$Name.log"
    if (Select-String -LiteralPath "$LogDirectory/$Name.log" -Pattern 'Compilation error|An error occurred|Exception:') {
        throw "TreeViewer reported a failure. See $LogDirectory/$Name.log."
    }
}

$plotScript = 'cdb74bfb-8a90-48b3-815a-8f908d2a1ff5'
$cyp = @(
    'open data/case_study/human_cyp57/human_cyp57_bionj.nwk', 'y',
    "module enable $plotScript", 'option select Source code', "option set source $WorkDirectory/TreeViewerCyp57Tracks.cs",
    'module enable Branches', 'module enable Labels', 'update',
    "svg $LogDirectory/cyp57-tracks.svg",
    "module enable $plotScript", 'option select Source code', 'option set source scripts/TreeViewerCyp57Marks.cs',
    'update', "svg $LogDirectory/cyp57-before.svg",
    "nexus modules loaded $LogDirectory/cyp57.nex", 'n', 'exit'
)
Invoke-TreeViewer 'cyp57-save' $cyp
Invoke-TreeViewer 'cyp57-reopen' @(
    "open $LogDirectory/cyp57.nex", 'y', 'y', 'attachment list', 'module list enabled',
    'update', "svg $LogDirectory/cyp57-reopened.svg", 'exit'
)

$bird = @(
    'open temp/tool_tasks/20261210-194151/bird-template-22.nwk', 'y',
    'module enable Prune node', 'option select Node', 'option set "Anseriformes"',
    'option select Position', 'option set 0', 'update', "newick $LogDirectory/bird-wrong.nwk",
    'open temp/tool_tasks/20261210-194151/bird-template-22.nwk', 'y',
    "newick $LogDirectory/bird-recovered.nwk"
)
$bird += @(
    'module enable a76d00d2-95e0-4274-a77d-1439a013e3d9',
    'option select Source code', "option set source $WorkDirectory/TreeViewerRestoreBird.cs", 'update',
    "newick $LogDirectory/bird-restored.nwk",
    "module enable $plotScript", 'option select Source code', "option set source $WorkDirectory/TreeViewerBirdReferenceImage.cs",
    'module enable Branches', 'module enable Labels', 'update',
    "svg $LogDirectory/bird-with-reference.svg", 'exit'
)
Invoke-TreeViewer 'bird-reference' $bird
