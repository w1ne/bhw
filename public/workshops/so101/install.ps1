# BHW SO-101 workshop: one-line install for Windows (PowerShell).
#   powershell -ExecutionPolicy ByPass -c "irm https://bhw.hu/workshops/so101/install.ps1 | iex"
# Installs uv, then LeRobot 0.7.1 with Python 3.12 in its own folder, then the
# short `so101` command. Nothing needs administrator rights.
$ErrorActionPreference = 'Stop'
$Base = if ($env:SO101_BASE) { $env:SO101_BASE } else { 'https://bhw.hu/workshops/so101' }
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host '== Installing uv (Python package manager)'
  Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
}

Write-Host '== Installing LeRobot 0.7.1 (a few minutes, about 2 GB)'
uv tool install --force --python 3.12 --torch-backend cpu 'lerobot[core_scripts,feetech]==0.7.1'
if ($LASTEXITCODE -ne 0) { throw 'LeRobot installation failed. Keep this window and show it to the host.' }

Write-Host '== Installing the so101 command'
$Bin = (uv tool dir --bin).Trim()
$Python = Join-Path (uv tool dir).Trim() 'lerobot\Scripts\python.exe'
$Folder = Join-Path $env:USERPROFILE '.so101'
New-Item -ItemType Directory -Force -Path $Folder, $Bin | Out-Null
Invoke-WebRequest "$Base/so101.py" -OutFile (Join-Path $Folder 'so101.py') -UseBasicParsing
Set-Content -Encoding ASCII -Path (Join-Path $Bin 'so101.cmd') -Value "@echo off`r`n`"$Python`" `"$Folder\so101.py`" %*"
uv tool update-shell | Out-Null

Write-Host ''
& (Join-Path $Bin 'so101.cmd') check
Write-Host ''
Write-Host 'Done. Open a NEW terminal, then type: so101'
