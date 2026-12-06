# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Confirmed HAF Iris CPU-frequency frame construction."""

from __future__ import annotations

SYNC = bytes.fromhex("800001")
EXPECTED_ACK = bytes.fromhex("128000010000")
CPU_MODE = 1
MIN_MHZ = 0
MAX_MHZ = 9990
CPU_TEMPERATURE_MODE = 3
MIN_TEMPERATURE_C = -20
MAX_TEMPERATURE_C = 150

# Default colors (unchanged stock behaviour): white text on black.
DEFAULT_TEXT_COLOR = 0xFFFFFFFF
DEFAULT_BACKGROUND_COLOR = 0xFF000000

# Numeric renderer modes recovered from BaseView. The user has physically
# confirmed every mode below with changing manual values. These are still kept
# separate from automatic sensor support: proving that mode 9 renders an RPM
# value does not tell us which motherboard sensor should feed it.
PROVISIONAL_MODE_SPECS = {
    2: (0, 6000, 0, 6000),
    4: (0, 100, 40, 80),
    5: (0, 100, 0, 100),
    6: (0, 100, 0, 100),
    7: (0, 100, 0, 100),
    8: (0, 10000, 500, 3000),
    9: (0, 10000, 500, 3000),
    10: (0, 10000, 500, 3000),
    11: (0, 10000, 500, 3000),
    12: (0, 10000, 500, 3000),
    13: (0, 10000, 500, 3000),
}


# Ring style range (lower, upper) the stock app sends for each numeric mode (frame bytes 4..7 of the body).
# What the Iris does with them (warning bands of the ring) is not verified; user-adjustable in the panel.
DEFAULT_RING_RANGES = {
    1: (1100, 6000), 2: (0, 6000), 3: (40, 80), 4: (40, 80), 5: (0, 100),
    6: (0, 100), 7: (0, 100), 8: (500, 3000), 9: (500, 3000),
}


def _ring_range(default: tuple[int, int], ring: tuple[int, int] | None) -> tuple[int, int]:
    if ring is None:
        return default
    lower, upper = ring
    if not (0 <= lower <= upper <= 0xFFFF):
        raise ValueError(f"ring range must satisfy 0 <= lower <= upper <= 65535, got {ring}")
    return lower, upper


def build_cpu_frequency_frame(
    value_mhz: int,
    *,
    persist: bool,
    ring_profile: str = "stock",
    text_color: int = DEFAULT_TEXT_COLOR,
    background_color: int = DEFAULT_BACKGROUND_COLOR,
    background_state: int = 3,
    ring: tuple[int, int] | None = None,
) -> bytes:
    """Build the confirmed CPU-only mode frame (0x15 live or 0x12 persistent)."""
    if not isinstance(value_mhz, int) or isinstance(value_mhz, bool):
        raise TypeError("frequency must be an integer MHz value")
    if not MIN_MHZ <= value_mhz <= MAX_MHZ:
        raise ValueError(f"frequency must be between {MIN_MHZ} and {MAX_MHZ} MHz")
    if ring_profile == "stock":
        style_minimum, style_maximum = 1100, 6000
    elif ring_profile == "three_band":
        style_minimum, style_maximum = 2000, 4500
    else:
        raise ValueError(f"unknown frequency ring profile: {ring_profile}")
    style_minimum, style_maximum = _ring_range((style_minimum, style_maximum), ring)

    return _build_mode_frame(
        CPU_MODE,
        value_mhz,
        style_minimum=style_minimum,
        style_maximum=style_maximum,
        persist=persist,
        text_color=text_color,
        background_color=background_color,
        background_state=background_state,
    )


def build_cpu_temperature_frame(
    value_c: int,
    *,
    persist: bool,
    text_color: int = DEFAULT_TEXT_COLOR,
    background_color: int = DEFAULT_BACKGROUND_COLOR,
    background_state: int = 3,
    ring: tuple[int, int] | None = None,
) -> bytes:
    """Build confirmed stock mode 3 with a provisional manual Celsius value."""
    if not isinstance(value_c, int) or isinstance(value_c, bool):
        raise TypeError("temperature must be a whole-number Celsius value")
    if not MIN_TEMPERATURE_C <= value_c <= MAX_TEMPERATURE_C:
        raise ValueError(
            f"temperature must be between {MIN_TEMPERATURE_C} and {MAX_TEMPERATURE_C} C"
        )
    style_minimum, style_maximum = _ring_range((40, 80), ring)
    return _build_mode_frame(
        CPU_TEMPERATURE_MODE,
        value_c,
        style_minimum=style_minimum,
        style_maximum=style_maximum,
        persist=persist,
        text_color=text_color,
        background_color=background_color,
        background_state=background_state,
    )


def build_provisional_metric_frame(
    mode: int,
    value: int,
    *,
    persist: bool,
    text_color: int = DEFAULT_TEXT_COLOR,
    background_color: int = DEFAULT_BACKGROUND_COLOR,
    background_state: int = 3,
    ring: tuple[int, int] | None = None,
) -> bytes:
    """Build a physically confirmed numeric renderer frame.

    The historical function name is retained for compatibility with the app
    and tests; "provisional" now applies only to future automatic sensor
    mappings, not to the LCD mode IDs or their ability to show manual values.
    """
    if mode not in PROVISIONAL_MODE_SPECS:
        raise ValueError(f"unsupported provisional numeric mode: {mode}")
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("metric value must be a whole number")
    minimum, maximum, style_minimum, style_maximum = PROVISIONAL_MODE_SPECS[mode]
    if not minimum <= value <= maximum:
        raise ValueError(f"mode {mode} value must be between {minimum} and {maximum}")
    style_minimum, style_maximum = _ring_range((style_minimum, style_maximum), ring)
    return _build_mode_frame(
        mode,
        value,
        style_minimum=style_minimum,
        style_maximum=style_maximum,
        persist=persist,
        text_color=text_color,
        background_color=background_color,
        background_state=background_state,
    )


# Sensor-less displays found by experiment on 2026-11-08 (user watched the Iris):
# mode 16 = clock, mode 18 = logo frame (empty without text, shows the text field inside).
CLOCK_MODE = 16
LOGO_MODE = 18
LOGO_TEXT = b"MAKE IT YOURS."


def build_static_display_frame(
    mode: int,
    *,
    value: int = 0,
    text: bytes = b"",
    scroll: int = 0,
    text_color: int = DEFAULT_TEXT_COLOR,
    background_color: int = DEFAULT_BACKGROUND_COLOR,
    background_state: int = 3,
) -> bytes:
    """Live (0x15) frame for a display without a sensor value (clock, logo).

    background_state 3 = stock image background (colour ignored); 0 = solid colour background
    (per APK: setBgType(0) shows the colour view). Colour with state 0 is unverified on the device.
    """
    if mode not in (CLOCK_MODE, LOGO_MODE):
        raise ValueError(f"unsupported static display mode: {mode}")
    if len(text) > 40:
        raise ValueError("text longer than 40 bytes")
    body = b"".join(
        (
            bytes((mode,)),
            value.to_bytes(2, "big"),
            (0).to_bytes(2, "big"),
            (100).to_bytes(2, "big"),
            bytes((scroll, 0, 0, 0, 0)),
            _argb(text_color),
            bytes((len(text),)),
            text,
            bytes((background_state,)),
            _argb(background_color),
            bytes.fromhex("0000"),
        )
    )
    return bytes((0x15,)) + SYNC + len(body).to_bytes(2, "big") + body


# LCD orientation (command 0x10, one-byte body): 1=0 deg, 2=90, 3=180, 4=270 clockwise.
# protocol.md: 1 and 2 physically confirmed, 3 and 4 source-confirmed only.
ORIENTATION_ACK = bytes.fromhex("108000010000")
ORIENTATION_DEGREES = {1: 0, 2: 90, 3: 180, 4: 270}


def build_orientation_frame(direction: int) -> bytes:
    """Build the 0x10 rotation command; the device answers with ORIENTATION_ACK."""
    if direction not in ORIENTATION_DEGREES:
        raise ValueError("orientation direction must be 1, 2, 3 or 4")
    return bytes((0x10,)) + SYNC + (1).to_bytes(2, "big") + bytes((direction,))


def _argb(value: int) -> bytes:
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 0xFFFFFFFF:
        raise ValueError("color must be a 32-bit ARGB integer")
    return value.to_bytes(4, "big")


def _build_mode_frame(
    mode: int,
    current_value: int,
    *,
    style_minimum: int,
    style_maximum: int,
    persist: bool,
    text_color: int = DEFAULT_TEXT_COLOR,
    background_color: int = DEFAULT_BACKGROUND_COLOR,
    background_state: int = 3,
) -> bytes:
    body = b"".join(
        (
            bytes((mode,)),
            current_value.to_bytes(2, "big", signed=current_value < 0),
            style_minimum.to_bytes(2, "big"),
            style_maximum.to_bytes(2, "big"),
            bytes.fromhex("0000000000"),
            _argb(text_color),
            bytes.fromhex("00"),
            bytes((background_state,)),
            _argb(background_color),
            bytes.fromhex("0000"),
        )
    )
    command = 0x12 if persist else 0x15
    return bytes((command,)) + SYNC + len(body).to_bytes(2, "big") + body
