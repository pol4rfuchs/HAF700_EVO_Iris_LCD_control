# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Light / dark theme for the Iris panel (ttk + the one tk.Text log).

mode: "auto" follows Windows (Apps -> light/dark), "dark", "light".
"""

from __future__ import annotations

import ctypes
import tkinter as tk
from tkinter import ttk

LIGHT = {
    "bg": None,            # keep the native Windows look
    "fg": None,
    "subtle": "#555555",
    "metric_title": "#444444",
    "ok": "#16733A",
    "bad": "#9B1C1C",
    "log_bg": "#ffffff",
    "log_fg": "#1a1a1a",
}

DARK = {
    "bg": "#1e1f22",
    "fg": "#e6e6e6",
    "field": "#2b2d30",
    "button": "#3a3d41",
    "button_active": "#4a4e53",
    "border": "#44474b",
    "accent": "#4c9eff",
    "disabled": "#7a7f85",
    "subtle": "#9aa0a6",
    "metric_title": "#b8bdc2",
    "ok": "#4cc27a",
    "bad": "#ff6b6b",
    "log_bg": "#16171a",
    "log_fg": "#d8dadd",
}

_default_theme: str | None = None


def system_prefers_dark() -> bool:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def resolve(mode: str) -> str:
    if mode == "dark":
        return "dark"
    if mode == "light":
        return "light"
    return "dark" if system_prefers_dark() else "light"


def _title_bar(root: tk.Tk, dark: bool) -> None:
    """Windows 10 1809+/11: dark title bar (DWMWA_USE_IMMERSIVE_DARK_MODE = 20)."""
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        value = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass  # purely cosmetic


def apply(root: tk.Tk, mode: str) -> dict:
    """Apply the theme to ttk and the root window; return the active palette."""
    global _default_theme
    style = ttk.Style(root)
    if _default_theme is None:
        _default_theme = style.theme_use()
    name = resolve(mode)
    if name == "light":
        style.theme_use(_default_theme)
        root.configure(bg="SystemButtonFace")
        _title_bar(root, False)
        return {**LIGHT, "name": "light"}

    p = DARK
    style.theme_use("clam")
    root.configure(bg=p["bg"])
    style.configure(".", background=p["bg"], foreground=p["fg"], fieldbackground=p["field"],
                    bordercolor=p["border"], lightcolor=p["border"], darkcolor=p["border"],
                    troughcolor=p["field"], focuscolor=p["accent"], insertcolor=p["fg"])
    style.configure("TLabelframe", background=p["bg"], bordercolor=p["border"])
    style.configure("TLabelframe.Label", background=p["bg"], foreground=p["fg"])
    style.configure("TButton", background=p["button"], foreground=p["fg"], bordercolor=p["border"])
    style.map("TButton",
              background=[("disabled", p["bg"]), ("pressed", p["button_active"]), ("active", p["button_active"])],
              foreground=[("disabled", p["disabled"])])
    style.configure("TCheckbutton", background=p["bg"], foreground=p["fg"], indicatorcolor=p["field"])
    style.map("TCheckbutton",
              background=[("active", p["bg"])],
              indicatorcolor=[("selected", p["accent"]), ("disabled", p["bg"])],
              foreground=[("disabled", p["disabled"])])
    style.configure("TCombobox", fieldbackground=p["field"], background=p["button"],
                    foreground=p["fg"], arrowcolor=p["fg"], selectbackground=p["field"],
                    selectforeground=p["fg"])
    style.map("TCombobox",
              fieldbackground=[("readonly", p["field"]), ("disabled", p["bg"])],
              foreground=[("disabled", p["disabled"])])
    style.configure("TEntry", fieldbackground=p["field"], foreground=p["fg"])
    style.configure("TScrollbar", background=p["button"], troughcolor=p["bg"], arrowcolor=p["fg"],
                    bordercolor=p["border"])
    style.map("TScrollbar", background=[("active", p["button_active"])])
    style.configure("TProgressbar", background=p["accent"], troughcolor=p["field"], bordercolor=p["border"])
    style.configure("Horizontal.TProgressbar", background=p["accent"], troughcolor=p["field"],
                    bordercolor=p["border"])
    style.configure("TSeparator", background=p["border"])
    # Dropdown list of the Combobox is a plain tk Listbox
    root.option_add("*TCombobox*Listbox.background", p["field"])
    root.option_add("*TCombobox*Listbox.foreground", p["fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", p["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    _title_bar(root, True)
    return {**DARK, "name": "dark"}


def style_text(widget: tk.Text, palette: dict) -> None:
    widget.configure(
        bg=palette["log_bg"], fg=palette["log_fg"],
        insertbackground=palette["log_fg"],
        selectbackground=palette.get("accent", "#3399ff"), selectforeground="#ffffff",
    )
