# BHW SO-101 workshop: one-line install for Windows (PowerShell).
#   powershell -ExecutionPolicy ByPass -c "irm https://bhw.hu/workshops/so101/install.ps1 | iex"
# Installs uv, then LeRobot 0.7.1 with Python 3.12 in its own folder, then the
# short `so101` command. Windows may ask for administrator permission
# to repair the Microsoft Visual C++ runtime if a native DLL fails to load.
$ErrorActionPreference = 'Stop'
$Base = if ($env:SO101_BASE) { $env:SO101_BASE } else { 'https://bhw.hu/workshops/so101' }
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host '== Installing uv (Python package manager)'
  Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
}

# Reuse an existing workshop installation when possible (including for DLL recovery).
$Python = Join-Path (uv tool dir).Trim() 'lerobot\Scripts\python.exe'
$Reuse = $false
if (Test-Path $Python) {
  & $Python -c "import sys, importlib.metadata as m; sys.exit(0 if sys.version_info[:2] == (3,12) and m.version('lerobot') == '0.7.1' else 1)"
  $Reuse = ($LASTEXITCODE -eq 0)
}
if (-not $Reuse) {
  Write-Host '== Installing LeRobot 0.7.1 (a few minutes, about 2 GB)'
  uv tool install --force --python 3.12 --torch-backend cpu 'lerobot[core_scripts,feetech]==0.7.1'
  if ($LASTEXITCODE -ne 0) { throw 'LeRobot installation failed. Keep this window and show it to the host.' }
} else {
  Write-Host '== Reusing existing LeRobot 0.7.1 installation'
}

Write-Host '== Checking PyTorch native libraries'
# Out-Host keeps Python stdout out of the function's boolean return value.
function Test-TorchRuntime {
  # PowerShell 5.1 can turn redirected native stderr into ErrorRecords.
  # A failed import must reach the recovery branch, not terminate the script.
  $ErrorActionPreference = 'Continue'
  $PSNativeCommandUseErrorActionPreference = $false
  & $Python -c "import torch; assert torch.ones(1).item() == 1; print('PyTorch', torch.__version__)" 2>&1 | Out-Host
  return ($LASTEXITCODE -eq 0)
}
if (-not (Test-TorchRuntime)) {
  Write-Host '== PyTorch failed to load; installing the official Microsoft Visual C++ x64 runtime'
  Write-Host 'Windows may ask you to allow this installation. No automatic reboot.'
  $Redist = Join-Path ([System.IO.Path]::GetTempPath()) ("so101-vc-redist-" + [guid]::NewGuid().ToString() + ".exe")
  try {
    Invoke-WebRequest 'https://aka.ms/vc14/vc_redist.x64.exe' -OutFile $Redist -UseBasicParsing
    $Signature = Get-AuthenticodeSignature -FilePath $Redist
    if ($Signature.Status -ne 'Valid' -or $Signature.SignerCertificate.Subject -notmatch 'Microsoft Corporation') {
      throw 'Microsoft runtime signature verification failed. Do not run this file.'
    }
    $Result = Start-Process -FilePath $Redist -ArgumentList '/install','/passive','/norestart' -Verb RunAs -Wait -PassThru
    if ($Result.ExitCode -notin @(0, 3010, 1638)) {
      throw "Microsoft runtime installation failed (exit $($Result.ExitCode)). Show this message to the host."
    }
    if ($Result.ExitCode -eq 3010) {
      Write-Host 'Windows reports that a restart may be needed. First checking PyTorch again.'
    }
  } finally {
    Remove-Item -LiteralPath $Redist -Force -ErrorAction SilentlyContinue
  }
  if (-not (Test-TorchRuntime)) {
    throw 'PyTorch still cannot load. Restart Windows if the runtime installer requested it; otherwise show the DLL error to the host. Do not reset motor IDs.'
  }
}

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
if ($LASTEXITCODE -ne 0) { throw 'Setup check failed. Resolve the CHECK lines, then run so101 check again.' }
Write-Host ''
Write-Host 'Done. Open a NEW terminal, then type: so101'
