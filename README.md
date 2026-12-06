# HAF 700 EVO Iris Panel

<img src="haf_iris.png" alt="Eye icon with HAF 700 EVO in the iris" width="96" align="right">

A small Windows app that drives the **Cooler Master HAF 700 EVO "Iris" LCD** without MasterPlus. It shows live
CPU/GPU/RAM/fan values (read from HWiNFO), the time, or your own logo text on the case display.

This is a **fork** of [DeDaMrAzR/HAF700_EVO_Iris_LCD_control](https://github.com/DeDaMrAzR/HAF700_EVO_Iris_LCD_control)
(MPL-2.0), which did the hard reverse-engineering work (ADB transport, frame format, LCD power sequences). It is
unofficial and not affiliated with Cooler Master, HWiNFO or the upstream author.

Current version: **v0.1.0** (forked from upstream v0.0.3; upstream v0.0.4's ring fix and unplug detection are ported).

## What this fork changes

- **HWiNFO instead of LibreHardwareMonitor.** Values come from HWiNFO via
  [RemoteHWInfo](https://github.com/Demion/remotehwinfo) (`http://127.0.0.1:60000/json.json`). No .NET helper, no admin rights
  for the panel itself. Which HWiNFO reading feeds which display is set in `hwinfo_mapping.json`.
- **Single `.exe`** (PyInstaller, no Python needed). Settings, logs and the mapping file live next to the exe.
- **More displays:** `Clock` (analog clock + big digits, 12 h), `Clock 24h` (HH:MM in the logo frame) and `Logo` (your own text).
  Up to 12 slots in the display cycle.
- **Colours and ranges per display:** text colour, ring colour or background colour, and the ring's lower/upper warning band.
- **Time sync:** the Iris has no reliable clock, so the panel sets it to the PC time on every connect (can be switched off).
- **LCD rotation** 0/90/180/270 degrees (command `0x10`).
- **Dark theme**, single-instance guard, tray icon, *Save* button with feedback, ADB path and HWiNFO URL as settings.
- **Ring reset and unplug detection** from upstream v0.0.4: every 10 minutes a short reset frame keeps the ring from slowing down,
  and the app switches to *DISCONNECTED* when the Iris is unplugged (no auto-reconnect; press *Connect* again).
- **HWiNFO 12 h restart** (`tools/`): the free HWiNFO disables Shared Memory after 12 hours. An optional admin task restarts
  HWiNFO and RemoteHWInfo every 11 hours and re-enables the setting. See below.
- **Own icon** (an eye with the model name in the iris, `tools/make_icon.py`). Upstream's artwork is not included.
- Diagnostic logging is **not** switched off by default in this fork (small session logs, 10 sessions kept).

## Requirements

- Windows 10/11 x64, the Iris connected by **USB** (Android debug bridge on the case display).
- [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) (`adb.exe` on `PATH`,
  in `C:\platform-tools`, or set the path in Preferences).
- [HWiNFO64](https://www.hwinfo.com/) with **Shared Memory Support** enabled and [RemoteHWInfo](https://github.com/Demion/remotehwinfo).
  HWiNFO and RemoteHWInfo are **not** included.

The panel talks to one fixed ADB serial (`1234567890ABCDEF`, the Iris) and only creates/removes its own port forward
`localhost:18888 -> device:9900`. It does not flash firmware, install or modify the APK, or touch other ADB devices.

## Quick start

1. Download `HAF700IrisPanel-<version>-win-x64.zip` from the Releases page (a `SHA256SUMS.txt` is attached) and extract it to a **fixed folder**
   (settings and logs are created next to the exe).
2. Set up the sensor source (once):
   - HWiNFO64 -> *Sensors* -> *Settings* -> tick **Shared Memory Support**.
   - Start RemoteHWInfo: `remotehwinfo.exe -hwinfo=1 -gpuz=0 -afterburner=0`
     or register the per-user logon task: `tools\install_remotehwinfo_task.ps1 -ExePath "<path to remotehwinfo.exe>"`.
   - **Block inbound TCP 60000** in the Windows firewall (RemoteHWInfo listens on all interfaces):
     `New-NetFirewallRule -DisplayName "Block RemoteHWInfo 60000" -Direction Inbound -Protocol TCP -LocalPort 60000 -Action Block`
     (elevated; the panel uses loopback, which is not affected).
3. Start `HAF700IrisPanel.exe`, press **Connect**, press **Start HWiNFO live**. Choose the displays in *Display order*, then
   **Save preferences**. *Start with Windows* and *Connect to LCD on launch* make it run unattended.

### Sensor mapping

`hwinfo_mapping.json` (created next to the exe on first start) maps display number to a HWiNFO reading, by `label`
(exact) or `contains`. **Labels follow HWiNFO's language**: the shipped file uses German labels (`GPU-Takt`,
`Gesamte CPU-Auslastung`, ...). Open `http://127.0.0.1:60000/json.json` and adjust the labels for your system and language.
Displays 1-9: CPU clock, GPU clock, CPU temperature, GPU temperature, CPU load, GPU load, RAM load, CPU fan, case fan 1.

### HWiNFO 12 h limit

The free edition of HWiNFO switches Shared Memory off after 12 hours of runtime (HWiNFO Pro has no limit). Symptom: the panel
shows `--` and RemoteHWInfo returns 0 readings. Restart HWiNFO and tick the setting again, or install the restart task once
from an **administrator** PowerShell:

```powershell
.\tools\install_hwinfo_restart_task.ps1          # restarts HWiNFO + RemoteHWInfo 11 h after logon, then every 11 h
Start-ScheduledTask "HWiNFO Restart"             # optional test; log: %LOCALAPPDATA%\HAF700IrisPanel\hwinfo_restart.log
```

The task expects an existing task named `HWiNFO` that starts HWiNFO (adjust `-HwinfoTask` in `hwinfo_restart.ps1` if yours is
named differently) and a `RemoteHWInfo` task. The panel keeps running during the 1-2 minute gap.

## Displays

| Slot name | What it shows | Notes |
| --- | --- | --- |
| CPU/GPU frequency, CPU/GPU temperature, CPU/GPU usage, RAM usage, CPU fan, Case fan 1 | live HWiNFO values (Iris modes 1-9) | ring band configurable |
| Clock | analog clock with big digits (mode 16, value 1) | digits are **12 h**: the stock app uses `Calendar.get(10)` |
| Clock 24h | `HH:MM` as text in the logo frame (mode 18) | smaller, with the ring frame |
| Logo | your text (max 40 ASCII chars) in the logo frame | fixed 60 sp text size in the stock app |

Protocol details and the experiments behind the extra modes are in [docs/extra-modes.md](docs/extra-modes.md); the upstream
protocol notes are in [protocol.md](protocol.md).

## Run from source / build

```powershell
python -m pip install -r requirements.txt
python app.py                      # or double-click run_app.vbs

python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name HAF700IrisPanel --icon haf_iris.ico `
  --add-data "haf_iris.ico;." --add-data "haf_iris.png;." --add-data "hwinfo_mapping.json;." `
  --add-data "sensor_helper/read_windows_cpu_counters.ps1;sensor_helper" app.py
```

The GitHub Actions workflow (`.github/workflows/release.yml`) does the same on every push and attaches the zip to a GitHub
Release when a tag `vX.Y.Z` matching `version.py` is pushed.

## Known limitations

- Ring range ("Ring range" fields) and the new colour fields were only partly verified on the display; the ring colour
  (background type 0) is verified, whether the background then stays black is not.
- The big clock digits are 12 h. A 24 h version would need a patched Iris APK (not attempted).
- Only the one fixed Iris serial is supported.

## Safety notes

- Keep the Iris on **USB ADB only**. Do not enable `adb tcpip` / network ADB on the Iris.
- Do not expose RemoteHWInfo's port 60000 to the network (firewall rule above).
- Logs and `settings.json` stay local; nothing is sent anywhere.

## License

Mozilla Public License 2.0, see [LICENSE](LICENSE). Changes relative to upstream are listed in [CHANGELOG.md](CHANGELOG.md).
Third-party components: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The icon is original artwork covered by the same license.
