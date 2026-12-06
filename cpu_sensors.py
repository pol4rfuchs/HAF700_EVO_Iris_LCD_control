# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Read-only client for the workspace-local LibreHardwareMonitor CPU helper."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent


def select_load_weighted_frequency(snapshot: dict) -> int:
    """Return the rounded LHM load-weighted candidate selected for LCD transmission."""
    weighted = snapshot.get("load_weighted_clock_mhz")
    if weighted is None:
        raise ValueError("LHM snapshot has no load-weighted clock")
    return round(float(weighted))


def select_cpu_package_temperature(snapshot: dict) -> int:
    """Return the rounded LHM CPU Package temperature selected for LCD transmission."""
    temperature = snapshot.get("cpu_package_temperature_c")
    if temperature is None:
        raise ValueError("LHM snapshot has no CPU Package temperature")
    return round(float(temperature))


def select_cpu_total_load(snapshot: dict) -> int:
    """Return rounded LHM CPU Total load for mode-5 LCD transmission."""
    load = snapshot.get("cpu_total_load_percent")
    if load is None:
        raise ValueError("LHM snapshot has no CPU Total load")
    value = round(float(load))
    if not 0 <= value <= 100:
        raise ValueError(f"LHM CPU Total load {value}% is outside 0-100%")
    return value


def _select_bounded(snapshot: dict, field: str, label: str, minimum: int, maximum: int) -> int:
    """Round one compact helper value and reject bad data before transport."""
    raw = snapshot.get(field)
    if raw is None:
        raise ValueError(f"LHM snapshot has no {label}")
    value = round(float(raw))
    if not minimum <= value <= maximum:
        raise ValueError(f"LHM {label} {value} is outside {minimum}-{maximum}")
    return value


def select_gpu_core_frequency(snapshot: dict) -> int:
    return _select_bounded(snapshot, "gpu_core_clock_mhz", "GPU Core clock", 0, 6000)


def select_gpu_core_temperature(snapshot: dict) -> int:
    return _select_bounded(snapshot, "gpu_core_temperature_c", "GPU Core temperature", 0, 100)


def select_gpu_core_load(snapshot: dict) -> int:
    return _select_bounded(snapshot, "gpu_core_load_percent", "GPU Core load", 0, 100)


def select_memory_load(snapshot: dict) -> int:
    return _select_bounded(snapshot, "memory_load_percent", "Memory load", 0, 100)


def select_case_fan_1_rpm(snapshot: dict) -> int:
    """Case fan 1 (LCD mode 9): whichever HWiNFO sensor hwinfo_mapping.json maps to key "9"."""
    return _select_bounded(snapshot, "case_fan_1_rpm", "Case fan 1", 0, 10000)


def select_cpu_fan_rpm(snapshot: dict) -> int:
    """Return the explicitly selected or sole-active non-GPU fan speed."""
    return _select_bounded(snapshot, "cpu_fan_rpm", "CPU fan", 0, 10000)
