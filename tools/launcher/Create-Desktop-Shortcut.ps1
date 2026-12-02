param([string] $Root)
$ErrorActionPreference = 'Stop'
$wsh = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$lnk = $wsh.CreateShortcut((Join-Path $desktop 'TNT Translate.lnk'))
$lnk.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
$lnk.Arguments = '"' + (Join-Path $Root 'TNT Translate.vbs') + '"'
$lnk.WorkingDirectory = $Root
$lnk.Description = 'Open TNT Translate'
$icon = Join-Path $Root 'tools\launcher\translate.ico'
if (Test-Path $icon) {
    $lnk.IconLocation = $icon + ',0'
}
$lnk.Save()
Write-Host "Desktop shortcut created: $($lnk.FullName)"
