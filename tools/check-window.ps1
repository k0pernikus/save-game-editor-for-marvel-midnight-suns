Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$title = "Totally Legit Savegame Editor for Marvel's Midnight Suns"
$program = Start-Process -FilePath "$PSScriptRoot/../dist/window/$title/$title.exe" -PassThru
$deadline = (Get-Date).AddSeconds(60)
$window = @()

while ($window.Count -eq 0) {
    if ($program.HasExited) {
        throw "the program ended with $($program.ExitCode) before its window opened"
    }

    if ((Get-Date) -gt $deadline) {
        throw "no window called '$title' opened"
    }

    Start-Sleep -Milliseconds 200
    $window = @(Get-Process -Name $title | Where-Object MainWindowTitle -Like "$title (*)")
}

if (-not $window[0].CloseMainWindow()) {
    throw 'the window does not accept being closed'
}

if (-not $program.WaitForExit(15000)) {
    throw 'the program kept running after its window was closed'
}

if ($program.ExitCode -ne 0) {
    throw "the program ended with $($program.ExitCode)"
}
