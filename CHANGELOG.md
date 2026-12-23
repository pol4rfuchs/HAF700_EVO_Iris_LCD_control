# Changelog

This fork starts from upstream
[DeDaMrAzR/HAF700_EVO_Iris_LCD_control](https://github.com/DeDaMrAzR/HAF700_EVO_Iris_LCD_control) **v0.0.3**.

## Unreleased

- Fixed: a temporarily missing CPU frequency no longer ends live updates; the frame is skipped and retried (same problem upstream fixed in v0.0.6).

## 0.1.0

Changes relative to upstream v0.0.3:

- Sensor source: HWiNFO via RemoteHWInfo instead of the LibreHardwareMonitor helper (`hwinfo_sensors.py`, `hwinfo_mapping.json`).
- Packaged as a single PyInstaller `.exe`; data files (settings, logs, mapping) next to the exe (`app_paths.py`).
- New displays: Clock (mode 16), Clock 24h, Logo (mode 18); display order has 12 slots.
- Per-display text/ring/background colours and ring range; settings for clock sync, ADB path, HWiNFO URL; "Saved" feedback.
- Iris clock is set to the PC time on connect (`adb shell date -s`).
- LCD rotation via command `0x10`.
- Dark theme, single-instance guard, tray/startup handling for the frozen exe.
- Ported from upstream v0.0.4: periodic ring-angle reset (mode-5 frame every 10 minutes) and unplug detection (`adb_shell.py`).
- `tools/`: HWiNFO 12 h restart task, RemoteHWInfo logon task, icon generator.
- New original icon; upstream's artwork files removed.
- Not taken from upstream v0.0.5 (optional diagnostic-logging switch, LibreHardwareMonitor changes).
