<p align="center">
  <img src="haf_iris.png" alt="Eye icon with HAF 700 EVO in the iris" width="128">
</p>

<h1 align="center">HAF 700 EVO Iris Panel</h1>

<p align="center">
  Drive the Cooler Master <b>HAF 700 EVO Iris</b> case display without MasterPlus.<br>
  Live CPU / GPU / RAM / fan values from HWiNFO, a clock, or your own text. One <code>.exe</code>, no Python needed.
</p>

> Fork of [DeDaMrAzR/HAF700_EVO_Iris_LCD_control](https://github.com/DeDaMrAzR/HAF700_EVO_Iris_LCD_control) (MPL-2.0),
> which did the hard reverse-engineering work. Unofficial, not affiliated with Cooler Master, HWiNFO or the upstream author.
> Current version **v0.1.0**.

## Highlights

- **HWiNFO as sensor source** (via RemoteHWInfo), no .NET helper and no admin rights for the panel.
- **12 display slots** in a cycle: nine live values, **Clock**, **Clock 24h**, **Logo** (your own text).
- **Colours per display:** text, ring or background, plus the ring's warning range.
- **Set-and-forget:** tray icon, start with Windows, auto-connect, sets the Iris clock to PC time.
- **Robust:** ring reset against the slowing ring, "disconnected" when the Iris is unplugged, optional HWiNFO restart task.

## Quick start

1. **Download** the ZIP from [Releases](../../releases) and extract it to a fixed folder (settings and logs are created next to the exe).
2. **Prepare the sensor source** (once):
   [HWiNFO64](https://www.hwinfo.com/) with *Shared Memory Support* enabled, plus
   **[RemoteHWInfo](https://github.com/pol4rfuchs/remotehwinfo)** (our maintained and tested build). Neither is included.
3. **Start** `HAF700IrisPanel.exe`, press **Connect**, then **Start HWiNFO live**. Pick the displays in *Display order* and press **Save preferences**.

You also need `adb.exe` ([Platform-Tools](https://developer.android.com/tools/releases/platform-tools)) on `PATH`, in `C:\platform-tools`,
or set in Preferences, and the Iris connected by **USB**.

<details>
<summary><b>Set up RemoteHWInfo and the firewall</b></summary>

Start RemoteHWInfo with `remotehwinfo.exe -hwinfo=1 -gpuz=0 -afterburner=0`, or register a per-user logon task (no admin needed):

```powershell
.\tools\install_remotehwinfo_task.ps1 -ExePath "C:\Tools\RemoteHWInfo\remotehwinfo.exe"
```

RemoteHWInfo listens on all interfaces. **Block inbound TCP 60000** (elevated PowerShell). The panel uses loopback, which is not affected:

```powershell
New-NetFirewallRule -DisplayName "Block RemoteHWInfo 60000" -Direction Inbound -Protocol TCP -LocalPort 60000 -Action Block
```
</details>

<details>
<summary><b>Sensor mapping (<code>hwinfo_mapping.json</code>)</b></summary>

Created next to the exe on first start. It maps display number to a HWiNFO reading, by exact `label` or by `contains`.
**Labels follow HWiNFO's language**; the shipped file uses German labels (`GPU-Takt`, `Gesamte CPU-Auslastung`, ...).
Open `http://127.0.0.1:60000/json.json` and adjust the labels for your system.

Displays 1-9: CPU clock, GPU clock, CPU temperature, GPU temperature, CPU load, GPU load, RAM load, CPU fan, case fan 1.
</details>

<details>
<summary><b>HWiNFO's 12 hour limit (optional restart task)</b></summary>

The free HWiNFO switches Shared Memory off after 12 hours (Pro has no limit). Then the panel shows `--` and RemoteHWInfo returns 0 readings.
Install the restart task once from an **administrator** PowerShell:

```powershell
.\tools\install_hwinfo_restart_task.ps1     # restarts HWiNFO + RemoteHWInfo 11 h after logon, then every 11 h
Start-ScheduledTask "HWiNFO Restart"        # optional test; log: %LOCALAPPDATA%\HAF700IrisPanel\hwinfo_restart.log
```

It expects an existing task `HWiNFO` that starts HWiNFO and a task `RemoteHWInfo` (see above). The panel keeps running during the 1-2 minute gap.
</details>

## Displays

| Display | Shows | Note |
| --- | --- | --- |
| CPU / GPU frequency, CPU / GPU temperature, CPU / GPU usage, RAM usage, CPU fan, Case fan 1 | live HWiNFO value (Iris modes 1-9) | ring range configurable |
| **Clock** | analog clock with big digits (mode 16) | digits are **12 h** (stock app limitation) |
| **Clock 24h** | `HH:MM` as text in the logo frame (mode 18) | smaller, with ring frame |
| **Logo** | your text, max. 40 ASCII characters (mode 18) | fixed text size in the stock app |

Other options: LCD rotation (0/90/180/270), dark theme, close-to-tray, ADB path and HWiNFO URL, clock sync on/off.
Protocol details and the experiments behind the extra modes: [docs/extra-modes.md](docs/extra-modes.md), upstream notes: [protocol.md](protocol.md).

## Safety

- The panel talks to **one fixed ADB serial** (`1234567890ABCDEF`) and only creates/removes its own forward `localhost:18888 -> device:9900`.
  It does not flash firmware, touch the APK or other ADB devices.
- Keep the Iris on **USB ADB only** (no `adb tcpip`). Do not expose port 60000 to the network.
- Logs and `settings.json` stay local, nothing is sent anywhere.

## Known limitations

- Ring range fields and the colour fields are only partly verified on the display. The ring colour is verified, whether the background stays black is not.
- The big clock digits are 12 h; a 24 h version would need a patched Iris APK (not attempted).
- After unplugging the Iris press **Connect** again (no auto-reconnect).

<details>
<summary><b>Run from source / build the exe</b></summary>

```powershell
python -m pip install -r requirements.txt
python app.py                                 # or double-click run_app.vbs

python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name HAF700IrisPanel --icon haf_iris.ico `
  --add-data "haf_iris.ico;." --add-data "haf_iris.png;." --add-data "hwinfo_mapping.json;." `
  --add-data "sensor_helper/read_windows_cpu_counters.ps1;sensor_helper" app.py
```

GitHub Actions (`.github/workflows/release.yml`) builds the same on every push. A tag `vX.Y.Z` that matches `version.py` also
publishes a Release with the ZIP and `SHA256SUMS.txt`.
</details>

## Credits and license

- Upstream protocol and original app: [DeDaMrAzR](https://github.com/DeDaMrAzR/HAF700_EVO_Iris_LCD_control).
- Sensor server: [pol4rfuchs/remotehwinfo](https://github.com/pol4rfuchs/remotehwinfo); original project by Demion: [Demion/remotehwinfo](https://github.com/Demion/remotehwinfo).
- License: **MPL-2.0**, see [LICENSE](LICENSE). Changes relative to upstream: [CHANGELOG.md](CHANGELOG.md).
  Third-party components: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The icon is original artwork under the same license.
