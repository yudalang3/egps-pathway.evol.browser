param(
    [Parameter(Mandatory)][string]$FigTreeJar,
    [Parameter(Mandatory)][string]$LogDirectory,
    [switch]$InMemoryPreferences
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path -Parent $PSScriptRoot)
$launch = @('-Djava.awt.headless=true', '-jar', $FigTreeJar)
if ($InMemoryPreferences) {
    $run = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $classes = "temp/tool_tasks/figtree-prefs-$run"
    New-Item -ItemType Directory -Path $classes | Out-Null
    & javac -encoding UTF-8 -d $classes scripts/FigTreeMemoryPreferences.java
    $classpath = @($classes, $FigTreeJar) -join [IO.Path]::PathSeparator
    $launch = @('-Djava.awt.headless=true',
                '-Djava.util.prefs.PreferencesFactory=FigTreeMemoryPreferences',
                '-cp', $classpath, 'figtree.application.FigTreeApplication')
}
$images = @(
    @{input = 'base'; output = 'base'; width = 1600; height = 1400},
    @{input = 'base'; output = 'reopened'; width = 1600; height = 1400},
    @{input = 'data'; output = 'data'; width = 1600; height = 1400},
    @{input = 'circle'; output = 'circle'; width = 1600; height = 1400},
    @{input = 'portrait'; output = 'portrait'; width = 1400; height = 1600}
)
foreach ($test in $images) {
    foreach ($format in 'PNG', 'SVG') {
        $ext = $format.ToLowerInvariant()
        $inputFile = "$LogDirectory/figtree-$($test.input).nex"
        $outputFile = "$LogDirectory/figtree-$($test.output).$ext"
        $javaArgs = $launch + @('-graphic', $format,
                      '-width', $test.width, '-height', $test.height, $inputFile, $outputFile)
        & java $javaArgs 2>&1 | Tee-Object -Append -FilePath "$LogDirectory/figtree-run.log"
        if (-not (Test-Path -LiteralPath $outputFile)) { throw "Missing FigTree output $outputFile" }
    }
}
& python scripts/compare_png_pixels.py "$LogDirectory/figtree-base.png" "$LogDirectory/figtree-reopened.png" |
    Tee-Object -FilePath "$LogDirectory/figtree-replay.json"
