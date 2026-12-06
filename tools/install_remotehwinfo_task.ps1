# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

<#
.SYNOPSIS
  Registers the per-user task "RemoteHWInfo" that starts RemoteHWInfo (HTTP JSON on 127.0.0.1:60000) at logon.
  No administrator rights needed.   Example:
    .\install_remotehwinfo_task.ps1 -ExePath "C:\Tools\RemoteHWInfo\remotehwinfo.exe"
  Security: RemoteHWInfo listens on all interfaces. Block inbound TCP 60000 in the Windows firewall, e.g. (admin):
    New-NetFirewallRule -DisplayName "Block RemoteHWInfo 60000" -Direction Inbound -Protocol TCP -LocalPort 60000 -Action Block
  (loopback traffic is not affected, the panel talks to 127.0.0.1).
#>
param(
    [Parameter(Mandatory = $true)][string]$ExePath,
    [int]$DelaySeconds = 60,
    [string]$TaskName = "RemoteHWInfo"
)

$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $ExePath)) { throw "RemoteHWInfo not found: $ExePath" }
$exe = (Resolve-Path -LiteralPath $ExePath).Path
$user = "$env:USERDOMAIN\$env:USERNAME"

# powershell + Start-Process -Wait keeps the task "Running" and the console window hidden.
$cmd = "Start-Process -FilePath '$exe' -ArgumentList '-hwinfo=1 -gpuz=0 -afterburner=0' -WindowStyle Hidden -Wait"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"$cmd`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$trigger.Delay = "PT$($DelaySeconds)S"       # HWiNFO needs a moment before its sensors are available
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description "RemoteHWInfo sensor server for the HAF 700 EVO Iris panel" -Force |
    Select-Object TaskName, State
