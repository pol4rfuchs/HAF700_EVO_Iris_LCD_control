# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

<#
.SYNOPSIS
  Restarts HWiNFO (and RemoteHWInfo) so HWiNFO's free-edition 12 hour Shared Memory limit is never reached.

.DESCRIPTION
  Run by the elevated scheduled task "HWiNFO Restart" (see install_hwinfo_restart_task.ps1) every 11 hours.
  HWiNFO normally runs elevated, so only an elevated task can stop it.
  Steps: stop RemoteHWInfo -> stop HWiNFO64 -> make sure SensorsSM=1 is in HWiNFO64.INI (HWiNFO rewrites the
  file on exit) -> start HWiNFO through its own scheduled task -> wait for the sensors -> start RemoteHWInfo.
  The panel tolerates the gap (it keeps the last values for up to 3 minutes).
#>
param(
    [string]$HwinfoTask = "HWiNFO",
    [string]$RemoteTask = "RemoteHWInfo",
    [string]$SensorWaitSeconds = 45
)

$ErrorActionPreference = "Stop"
$logDir = Join-Path $env:LOCALAPPDATA "HAF700IrisPanel"
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir "hwinfo_restart.log"

function Write-Log([string]$text) {
    "{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $text | Add-Content -Path $log -Encoding UTF8
}
# Keep the log small: it is only needed to see that the restarts happen.
if ((Test-Path $log) -and (Get-Item $log).Length -gt 200KB) { Remove-Item $log -Force }

try {
    $hw = Get-Process -Name HWiNFO64 -ErrorAction SilentlyContinue | Select-Object -First 1
    $iniPath = $null
    if ($hw) { $iniPath = Join-Path (Split-Path $hw.Path -Parent) "HWiNFO64.INI" }
    Write-Log "restart begins (HWiNFO running: $([bool]$hw), ini: $iniPath)"

    Get-Process -Name remotehwinfo -ErrorAction SilentlyContinue | Stop-Process -Force
    if ($hw) {
        $hw | Stop-Process
        if (-not $hw.WaitForExit(20000)) { $hw | Stop-Process -Force; $hw.WaitForExit(10000) | Out-Null }
    }
    Start-Sleep -Seconds 2

    # HWiNFO rewrites its INI on exit and drops settings it considers default/unknown. Re-assert Shared Memory.
    if ($iniPath -and (Test-Path $iniPath)) {
        $latin1 = [Text.Encoding]::GetEncoding(28591)   # byte-transparent
        $text = [IO.File]::ReadAllText($iniPath, $latin1)
        if ($text -match '(?m)^SensorsSM=\d') {
            $new = [regex]::Replace($text, '(?m)^SensorsSM=\d', 'SensorsSM=1')
        } elseif ($text -match '(?m)^\[Settings\]\s*$') {
            $new = [regex]::Replace($text, '(?m)^\[Settings\]\s*$', "[Settings]`r`nSensorsSM=1", 1)
        } else {
            $new = $text.TrimEnd() + "`r`nSensorsSM=1`r`n"
        }
        if ($new -ne $text) {
            [IO.File]::WriteAllText($iniPath, $new, $latin1)
            Write-Log "SensorsSM=1 written to $iniPath"
        }
    }

    Start-ScheduledTask -TaskName $HwinfoTask
    for ($i = 0; $i -lt 30 -and -not (Get-Process -Name HWiNFO64 -ErrorAction SilentlyContinue); $i++) { Start-Sleep -Seconds 1 }
    Start-Sleep -Seconds ([int]$SensorWaitSeconds)   # sensors and shared memory need a moment
    Start-ScheduledTask -TaskName $RemoteTask
    Write-Log "restart done (HWiNFO running: $([bool](Get-Process -Name HWiNFO64 -ErrorAction SilentlyContinue)))"
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
    throw
}
