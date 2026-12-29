@echo off
setlocal
set "FORJA_SOURCE=%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $dir=Join-Path $env:LOCALAPPDATA 'Programs\ForjaDD'; New-Item -ItemType Directory -Force -Path $dir | Out-Null; foreach($name in 'Forja.exe','Manual.txt','Notices.txt'){Copy-Item -LiteralPath (Join-Path $env:FORJA_SOURCE $name) -Destination $dir -Force}; $link=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'Forja DD Offline.lnk')); $link.TargetPath=Join-Path $dir 'Forja.exe'; $link.WorkingDirectory=$dir; $link.Save()"
if errorlevel 1 (
 echo Error. Close Forja, extract all files and retry.
) else (
 echo OK - Start / Iniciar - Forja DD Offline
)
pause
