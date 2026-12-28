param([string]$Pictures)
$ErrorActionPreference = 'Stop'
$root = "$env:LOCALAPPDATA\fjader\desktop-x64"
$exe = "$root\pythonw.exe"
$start = '-B -m fjader_desktop'
if (Test-Path $root) { throw 'Use a clean Windows runner' }
$version = python -c "from fjader import __version__; print(__version__)"
$install = Start-Process ".\Fjader-$version-Setup-x64.exe" -ArgumentList '/S' -Wait -PassThru
if ($install.ExitCode -ne 0) { throw "Setup failed $($install.ExitCode)" }
$link = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Fjäder\Fjäder.lnk"
if (!(Test-Path $link)) { throw 'No Start menu entry' }
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
if ($shortcut.TargetPath -ne $exe -or $shortcut.Arguments -ne $start) { throw 'Invalid shortcut target' }
# Only the uninstaller may lack a signature.
$programs = Get-ChildItem $root -Recurse -Filter *.exe | Where-Object Name -ne 'Uninstall.exe'
foreach ($program in $programs) {
    $signature = Get-AuthenticodeSignature $program.FullName
    Write-Output "$($program.Name): $($signature.Status), $($signature.SignerCertificate.Subject)"
    if ($signature.Status -ne 'Valid') { throw "$($program.Name) is not signed" }
}
& "$root\python.exe" -B -c "from fjader import ui; import PIL, psutil, win32gui, win32com.client; from win32com.propsys import propsys"
if ($LASTEXITCODE) { throw 'Runtime import failed' }
$app = Start-Process $exe -ArgumentList $start -PassThru
try {
    for ($i=0; $i -lt 60; $i++) {
        Start-Sleep -Milliseconds 500
        $app.Refresh()
        if ($app.HasExited) { throw "Exited early $($app.ExitCode)" }
        if ($app.MainWindowHandle -ne 0 -and $app.MainWindowTitle -eq "Fjäder") { break }
    }
    if ($app.MainWindowTitle -ne "Fjäder") { throw "Window missing: $($app.MainWindowTitle)" }
    Write-Output 'Manager window verified'
    Write-Output "Started by Fjäder: $((Get-CimInstance Win32_Process -Filter "ParentProcessId=$($app.Id)").CommandLine -join '; ')"
    $null = $app.CloseMainWindow()
    if (!$app.WaitForExit(10000)) { throw 'Window did not close' }
} finally {
    if (!$app.HasExited) { $app.Kill() }
}
if ($Pictures) {
    # No tools from this machine may help the installed copy.
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:FJADER_INSTALLED = '1'
    & "$root\python.exe" -X utf8 -B packaging/preview.py $Pictures
    if ($LASTEXITCODE) { throw 'Preview failed' }
    & "$root\python.exe" -X utf8 -B packaging/bar.py $Pictures
    if ($LASTEXITCODE) { throw 'The title bar of a web app failed' }
}
$uninstall = Start-Process "$root\Uninstall.exe" -ArgumentList '/S' -PassThru -Wait
if ($uninstall.ExitCode -ne 0 -or (Test-Path $exe) -or (Test-Path $link)) { throw 'Uninstall failed' }
