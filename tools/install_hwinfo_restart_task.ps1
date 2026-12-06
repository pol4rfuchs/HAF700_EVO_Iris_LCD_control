# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

<#
.SYNOPSIS
  Registers the elevated task "HWiNFO Restart" (runs hwinfo_restart.ps1 every 11 hours after logon).
  Run once from an ADMINISTRATOR PowerShell:   .\install_hwinfo_restart_task.ps1
  Remove again with:                           Unregister-ScheduledTask "HWiNFO Restart" -Confirm:$false
#>
param(
    [int]$IntervalHours = 11,
    [string]$TaskName = "HWiNFO Restart"
)

$ErrorActionPreference = "Stop"
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { throw "Please run this script from an elevated (administrator) PowerShell." }
if ($IntervalHours -lt 1 -or $IntervalHours -gt 11) { throw "IntervalHours must be 1-11 (HWiNFO's free limit is 12 h)." }

$script = Join-Path $PSScriptRoot "hwinfo_restart.ps1"
if (-not (Test-Path $script)) { throw "hwinfo_restart.ps1 not found next to this installer." }

$user = "$env:USERDOMAIN\$env:USERNAME"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$trigger.Delay = "PT$($IntervalHours)H"      # first run N hours after logon ...
$repeat = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours $IntervalHours)
$trigger.Repetition = $repeat.Repetition      # ... then every N hours
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description "Restarts HWiNFO + RemoteHWInfo every $IntervalHours h (HWiNFO free: 12 h Shared Memory limit)" `
    -Force | Select-Object TaskName, State
Write-Host "Done. Test it now with:  Start-ScheduledTask '$TaskName'   (log: $env:LOCALAPPDATA\HAF700IrisPanel\hwinfo_restart.log)"
