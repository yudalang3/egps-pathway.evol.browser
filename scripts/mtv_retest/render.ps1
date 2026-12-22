param([string]$Which='*')
$ErrorActionPreference='Stop'
$folder=(Resolve-Path 'temp/tool_tasks/20261221-retest').Path
$w=New-Object -ComObject Word.Application
$w.Visible=$false
$w.DisplayAlerts=0
$w.AutomationSecurity=3
$old=$w.Options.UpdateLinksAtOpen
try {
    $w.Options.UpdateLinksAtOpen=$false
    foreach($file in (Get-ChildItem 'manuscripts/MTV_benchmark_20261221_v10' -Filter "$Which.docx")){
        $d=$w.Documents.Open($file.FullName,$false,$true,$false)
        try {
            $d.ExportAsFixedFormat("$folder/$($file.BaseName).pdf",17)
            Write-Output "$($file.Name) $($d.ComputeStatistics(2)) pages"
        }finally{$d.Close(0)}
    }
}finally{$w.Options.UpdateLinksAtOpen=$old;$w.Quit(0)}
