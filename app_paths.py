# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Where the panel finds its data (settings, logs) and its bundled resources (icons, scripts).

From source both are the panel folder. In a PyInstaller build the data lives next to the .exe
(it must survive restarts; the unpacked bundle in a temp folder does not) and the resources
are read from the unpacked bundle.
"""

from __future__ import annotations

import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
_SOURCE_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", _SOURCE_DIR))
DATA_DIR = Path(sys.executable).resolve().parent if FROZEN else _SOURCE_DIR
