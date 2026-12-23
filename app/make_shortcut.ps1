# OCED - Olds College Extract Data: an OCED icon on the desktop that starts the app (run_oced.bat), with OCED's own
# icon, the globe (app\oced.ico, made by app\logo\make_logo.py). Run it once from the OCED folder, if you want it:
#   powershell -NoProfile -ExecutionPolicy Bypass -File app\make_shortcut.ps1
# A shortcut already on the desktop that starts this folder's run_oced.bat, whatever its name, gets the icon and
# keeps its name and the rest: no second one is made. With none, 'OCED - Olds College Extract Data' is made (one of
# that name, for another folder, is replaced). The script is in app\ because atualizar_oced.bat copies that folder
# whole. The USB installer (INSTALL_OCED.bat, made for each release, not part of this repository) makes a shortcut of
# this name too: from 0.4.10 its icon is app\oced.ico of the folder it installs.
# -Desktop: another folder instead of the user's desktop (the tests).
param([string]$Desktop = [Environment]::GetFolderPath('Desktop'))
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$bat = Join-Path $root 'run_oced.bat'
$ico = Join-Path $PSScriptRoot 'oced.ico'
$shell = New-Object -ComObject WScript.Shell
$found = 0
foreach ($f in @(Get-ChildItem -LiteralPath $Desktop -Filter '*.lnk')) {
    try { $s = $shell.CreateShortcut($f.FullName) } catch { continue }
    if ($s.TargetPath -ne $bat) { continue }                      # -ne: the case of the letters does not count
    $found++
    if (Test-Path -LiteralPath $ico) { $s.IconLocation = $ico + ',0'; $s.Save() }
    Write-Output "Desktop icon already there, kept with OCED's icon: $($f.FullName)"
}
if ($found -eq 0) {
    $link = Join-Path $Desktop 'OCED - Olds College Extract Data.lnk'
    $s = $shell.CreateShortcut($link)
    $s.TargetPath = $bat
    $s.WorkingDirectory = $root
    if (Test-Path -LiteralPath $ico) { $s.IconLocation = $ico + ',0' }
    $s.Description = 'OCED - machine data to maps, 3-sigma cleaning, shapefiles (http://localhost:8502)'
    $s.Save()
    Write-Output "Desktop icon: $link"
}
