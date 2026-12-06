# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""HWiNFO64 / RemoteHWInfo sensor source for the Iris panel.

Replaces the LibreHardwareMonitor helper. Reads http://127.0.0.1:60000/json.json
(RemoteHWInfo, needs HWiNFO64 with Shared Memory) and builds the same compact
"sample" dict the panel's live worker already consumes, so app.py stays almost
unchanged. Which HWiNFO sensor feeds which metric is set in hwinfo_mapping.json.
No admin rights, no UAC, no .NET.
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from app_paths import DATA_DIR, RESOURCE_DIR

APP_DIR = DATA_DIR
LOG_DIR = DATA_DIR / "logs"
MAPPING_PATH = DATA_DIR / "hwinfo_mapping.json"   # user-editable; seeded from the bundled copy
DEFAULT_URL = "http://127.0.0.1:60000/json.json"
URL_OVERRIDE = ""   # filled from settings by the GUI; empty = source_url from hwinfo_mapping.json

# Panel metric -> key in hwinfo_mapping.json "map" (same numbering as the LCD modes)
KEY_CPU_TEMP = "3"
KEY_GPU_CLOCK = "2"
KEY_GPU_TEMP = "4"
KEY_CPU_LOAD = "5"
KEY_GPU_LOAD = "6"
KEY_RAM = "7"
KEY_CPU_FAN = "8"
KEY_CASE_FAN_1 = "9"
KEY_CLOCK_FALLBACK = "1"   # only used if per-core clocks/loads cannot be found

_CLOCK_RX = re.compile(r"^core\s*(\d+)\s+(?:takt|clock)\b", re.I)
_LOAD_RX = re.compile(r"^core\s*(\d+)\s+t\d+\s+(?:auslastung|usage)\b", re.I)

VALUE_KEYS = ("value", "sensorvalue", "valuenow")
LABEL_KEYS = ("labeluser", "labeloriginal", "label", "sensorname", "name")
UNIT_KEYS = ("unit", "sensorunit")


def _parse_num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if not isinstance(v, str):
        return None
    s = v.strip().replace(" ", "").replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _walk(node, out):
    if isinstance(node, dict):
        low = {str(k).lower(): k for k in node}
        vk = next((low[k] for k in VALUE_KEYS if k in low), None)
        lk = [low[k] for k in LABEL_KEYS if k in low and isinstance(node[low[k]], str) and node[low[k]].strip()]
        if vk is not None and lk:
            num = _parse_num(node[vk])
            if num is not None:
                uk = next((low[k] for k in UNIT_KEYS if k in low), None)
                out.append({
                    "label": str(node[lk[0]]).strip(),
                    "alt": [str(node[k]).strip() for k in lk[1:]],
                    "value": num,
                    "unit": str(node[uk]).strip() if uk else "",
                })
        for v in node.values():
            _walk(v, out)
    elif isinstance(node, list):
        for v in node:
            _walk(v, out)


def fetch_readings(url: str, timeout: float = 3.0) -> list[dict]:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        raw = response.read()
    out: list[dict] = []
    _walk(json.loads(raw.decode("utf-8", errors="replace")), out)
    return out


def _pick(readings: list[dict], matchers: list[dict]):
    for m in matchers:
        for r in readings:
            names = [n.lower() for n in [r["label"]] + r["alt"]]
            if "label" in m and m["label"].lower() not in names:
                continue
            if "contains" in m and not any(m["contains"].lower() in n for n in names):
                continue
            if "unit" in m and m["unit"].lower() != r["unit"].lower():
                continue
            return r
    return None


def load_mapping() -> dict:
    bundled = RESOURCE_DIR / "hwinfo_mapping.json"
    if not MAPPING_PATH.exists() and bundled.exists() and bundled != MAPPING_PATH:
        MAPPING_PATH.write_bytes(bundled.read_bytes())
    if not MAPPING_PATH.exists():
        raise RuntimeError(f"HWiNFO mapping file is missing: {MAPPING_PATH}")
    data = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    data.setdefault("source_url", DEFAULT_URL)
    if URL_OVERRIDE:   # set from the panel's preferences
        data["source_url"] = URL_OVERRIDE
    data.setdefault("interval", 2.0)
    data.setdefault("map", {})
    return data


def _load_weighted_clock(readings: list[dict]):
    """Per-core clock weighted by that core's mean thread load (like the LHM build did)."""
    clocks: dict[int, tuple[float, str]] = {}
    loads: dict[int, list[float]] = {}
    for r in readings:
        m = _CLOCK_RX.match(r["label"])
        if m and r["unit"].lower() == "mhz":
            clocks.setdefault(int(m.group(1)), (r["value"], r["label"]))
            continue
        m = _LOAD_RX.match(r["label"])
        if m and r["unit"] == "%":
            loads.setdefault(int(m.group(1)), []).append(r["value"])
    cores = [(i, c, l, sum(loads[i]) / len(loads[i])) for i, (c, l) in clocks.items() if i in loads]
    if not cores:
        return None, None
    total = sum(load for _, _, _, load in cores)
    if total <= 0:
        weighted = sum(c for _, c, _, _ in cores) / len(cores)
    else:
        weighted = sum(c * load for _, c, _, load in cores) / total
    top = max(cores, key=lambda x: x[3])
    return weighted, {
        "name": f"Core {top[0]}",
        "clock_mhz": top[1],
        "load_percent": round(top[3], 2),
        "clock_identifier": clocks[top[0]][1],
    }


def build_sample(readings: list[dict], mapping: dict) -> dict:
    mp = mapping["map"]

    def get(key):
        matchers = mp.get(key) or []
        return _pick(readings, matchers) if matchers else None

    weighted, winner = _load_weighted_clock(readings)
    if weighted is None:
        fallback = get(KEY_CLOCK_FALLBACK)
        weighted = fallback["value"] if fallback else None

    def val(key):
        r = get(key)
        return r["value"] if r else None

    fan = get(KEY_CPU_FAN)
    case_fan_1 = get(KEY_CASE_FAN_1)
    gclk, gtmp, gld, ram = get(KEY_GPU_CLOCK), get(KEY_GPU_TEMP), get(KEY_GPU_LOAD), get(KEY_RAM)
    return {
        "timestamp": datetime.now().isoformat(),
        "is_elevated": True,            # HWiNFO needs no helper; keeps app.py's check satisfied
        "source": "hwinfo",
        "load_weighted_clock_mhz": weighted,
        "highest_loaded_core": winner or {},
        "cpu_package_temperature_c": val(KEY_CPU_TEMP),
        "core_average_temperature_c": None,
        "cpu_total_load_percent": val(KEY_CPU_LOAD),
        "gpu_core_clock_mhz": gclk["value"] if gclk else None,
        "gpu_core_clock_identifier": gclk["label"] if gclk else None,
        "gpu_core_temperature_c": gtmp["value"] if gtmp else None,
        "gpu_core_temperature_identifier": gtmp["label"] if gtmp else None,
        "gpu_core_load_percent": gld["value"] if gld else None,
        "gpu_core_load_identifier": gld["label"] if gld else None,
        "memory_load_percent": ram["value"] if ram else None,
        "memory_load_identifier": ram["label"] if ram else None,
        "cpu_fan_rpm": fan["value"] if fan else None,
        "cpu_fan_name": fan["label"] if fan else None,
        "cpu_fan_hardware_name": "HWiNFO",
        "cpu_fan_identifier": fan["label"] if fan else None,
        "case_fan_1_rpm": case_fan_1["value"] if case_fan_1 else None,
        "case_fan_1_name": case_fan_1["label"] if case_fan_1 else None,
        "process_cpu_milliseconds": 0.0,
        "sensor_count": len(readings),
    }


class HwinfoStream:
    """Drop-in for the old ElevatedFrequencyStream: start() / read_new() / stop()."""

    FAIL_LIMIT_S = 180.0   # covers the scheduled HWiNFO restart (tools/hwinfo_restart.ps1), ~1-2 min gap

    def __init__(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        # Kept only because app.py protects these paths from log housekeeping.
        self.output_path = LOG_DIR / f"hwinfo_stream_{stamp}.jsonl"
        self.stop_path = LOG_DIR / f"hwinfo_stream_{stamp}.stop"
        self._mapping: dict | None = None
        self._last = 0.0
        self._stopped = False
        self._fail_since: float | None = None

    START_WAIT_S = 120.0   # at Windows logon HWiNFO/RemoteHWInfo may still be starting

    def start(self) -> None:
        self._mapping = load_mapping()
        url = self._mapping["source_url"]
        deadline = time.monotonic() + self.START_WAIT_S
        while True:
            try:
                readings = fetch_readings(url)
                # RemoteHWInfo answers before HWiNFO has delivered sensors; wait for real readings.
                if readings:
                    return
                error: Exception = ValueError("no sensor readings yet")
            except (OSError, ValueError) as exc:
                error = exc
            if self._stopped:
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(
                    f"RemoteHWInfo is not reachable at {url} after {int(self.START_WAIT_S)} s ({error}). "
                    "Start HWiNFO64 (Shared Memory) and remotehwinfo."
                ) from error
            time.sleep(3.0)

    def read_new(self) -> list[dict]:
        if self._mapping is None:
            raise RuntimeError("HWiNFO stream has not been started")
        if self._stopped:
            return []
        now = time.monotonic()
        if now - self._last < float(self._mapping["interval"]):
            return []
        self._last = now
        try:
            readings = fetch_readings(self._mapping["source_url"])
        except (OSError, ValueError) as exc:
            # HWiNFO restarting is normal; only give up after FAIL_LIMIT_S.
            self._fail_since = self._fail_since or now
            if now - self._fail_since > self.FAIL_LIMIT_S:
                raise RuntimeError(f"RemoteHWInfo unreachable for {int(now - self._fail_since)} s: {exc}") from exc
            return []
        self._fail_since = None
        return [build_sample(readings, self._mapping)]

    def stop(self, timeout_seconds: float = 0.0) -> None:
        self._stopped = True


def read_once_hwinfo() -> tuple[dict, dict[str, object], Path]:
    """One-shot probe replacing read_once_elevated(): (snapshot, summary, evidence_path)."""
    mapping = load_mapping()
    readings = fetch_readings(mapping["source_url"])
    sample = build_sample(readings, mapping)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    evidence = LOG_DIR / f"hwinfo_probe_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    evidence.write_text(json.dumps(sample, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {
        "timestamp": sample["timestamp"],
        "is_elevated": True,
        "sensor_count": sample["sensor_count"],
        "hardware_name": "HWiNFO64 via RemoteHWInfo",
        "cpu_total": {"value": sample["cpu_total_load_percent"]},
        "cpu_package_temperature": {"value": sample["cpu_package_temperature_c"]},
        "core_average_temperature": {"value": sample["core_average_temperature_c"]},
        "arithmetic_mean_clock_mhz": sample["load_weighted_clock_mhz"],
    }
    return sample, summary, evidence
