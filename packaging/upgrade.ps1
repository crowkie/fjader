# Install the last Qt release, then this build on top of it. The web apps must stay.
$ErrorActionPreference = 'Stop'
$root = "$env:LOCALAPPDATA\fjader\desktop-x64"
$apps = "$env:LOCALAPPDATA\fjader\apps"
$menu = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Fjäder"
$old = "$env:RUNNER_TEMP\old.exe"
Invoke-WebRequest https://github.com/crowkie/fjader/releases/download/v1.5.1/Fjader-1.5.1-Setup-x64.exe -OutFile $old
if ((Get-FileHash $old).Hash -ne 'AB7E2CDBAF54554FE72DE56B40F32B4A6B94117FEC02001E7C26C7D9656405F4') { throw 'Old installer changed' }
if ((Start-Process $old -ArgumentList '/S' -Wait -PassThru).ExitCode) { throw 'Old setup failed' }
if (!(Test-Path "$root\PySide6")) { throw 'Not the Qt version' }
& "$root\python.exe" -X utf8 -B -c "from fjader import core; core.save(core.App(core.new_id(), 'Uppgradering', 'https://example.org/', core.new_id(), browser='firefox'))"
$before = Get-ChildItem $apps -Filter *.json | Get-FileHash | ForEach-Object Hash
$links = (Get-ChildItem $menu).Name
$pins = "$env:APPDATA\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"
$null = New-Item $pins -ItemType Directory -Force
Copy-Item "$menu\*.lnk" $pins
$version = python -c "from fjader import __version__; print(__version__)"
if ((Start-Process ".\Fjader-$version-Setup-x64.exe" -ArgumentList '/S' -Wait -PassThru).ExitCode) { throw 'Upgrade failed' }
$after = Get-ChildItem $apps -Filter *.json | Get-FileHash | ForEach-Object Hash
if (!$before -or (Compare-Object $before $after)) { throw 'Web apps changed' }
if (Compare-Object $links (Get-ChildItem $menu).Name) { throw 'Shortcuts changed' }
if (Test-Path "$root\PySide6") { throw 'Qt was left behind' }
$programs = (Get-ChildItem $root -Recurse -Filter *.exe).FullName | Where-Object { $_ -notmatch '\\(python|pythonw|Uninstall)\.exe$' }
if ($programs) { throw "Unsigned programs were left behind: $programs" }
$shell = New-Object -ComObject WScript.Shell
$folder = (New-Object -ComObject Shell.Application).Namespace($pins)
# Windows pins its own File Explorer there too.
$ours = Get-ChildItem $menu, $pins -Filter *.lnk | Where-Object Name -in $links
if ($ours.Count -ne 2 * $links.Count) { throw 'Shortcuts are missing' }
foreach ($path in $ours) {
    $shortcut = $shell.CreateShortcut($path.FullName)
    Write-Output "$($path.Name): $($shortcut.TargetPath) $($shortcut.Arguments) | $($shortcut.IconLocation)"
    if ($shortcut.TargetPath -ne "$root\pythonw.exe" -or $shortcut.Arguments -notlike '-B -m fjader_desktop*') { throw 'Shortcut to the old program' }
}
foreach ($item in $folder.Items() | Where-Object { "$($_.Name).lnk" -in $links -or $_.Name -in $links }) {
    if ($item.ExtendedProperty('System.AppUserModel.ID') -notlike 'se.fjader.*') { throw "$($item.Name) lost its taskbar identity" }
}
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
& "$root\python.exe" -X utf8 -B -c "import sys; from pathlib import Path; from io import BytesIO; from PIL import Image; from fjader import icons; p = Image.open(BytesIO(icons.convert(Path(r'$root\se.fjader.Manager.svg').read_bytes()))); assert p.size == (256, 256) and len(set(p.convert('RGB').resize((32, 32)).tobytes())) > 50 and 'PySide6' not in sys.modules; print('SVG icons verified')"
if ($LASTEXITCODE) { throw 'SVG icons do not work' }
$app = Start-Process "$root\pythonw.exe" -ArgumentList '-B -m fjader_desktop' -PassThru
for ($i=0; $i -lt 60 -and $app.MainWindowTitle -ne 'Fjäder'; $i++) { Start-Sleep -Milliseconds 500; $app.Refresh() }
$modules = $app.Modules.ModuleName
if ($app.MainWindowTitle -ne 'Fjäder' -or $modules -notcontains 'gtk-4-1.dll') { throw 'The GTK manager did not start' }
$foreign = $app.Modules.FileName | Where-Object { $_ -notlike "$root\*" -and $_ -notlike "$env:SystemRoot\*" }
Write-Output "Upgrade verified. $($before.Count) web apps kept. Libraries from elsewhere: $foreign"
$null = $app.CloseMainWindow()
if (!$app.WaitForExit(10000)) { $app.Kill(); throw 'Window did not close' }
