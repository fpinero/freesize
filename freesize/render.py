"""Render volumes as a text table, with optional colors and usage bars."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping, Sequence
from typing import TextIO

from freesize.volumes import Volume, format_size

HEADERS = ("Drive", "Name", "Type", "Size", "Used", "Free", "Use%", "Usage")
RIGHT_ALIGNED = {"Size", "Used", "Free", "Use%"}
BAR_WIDTH = 20
NAME_MAX = 24
CURRENT_MARK = "*"

WARN_PERCENT = 75.0
CRITICAL_PERCENT = 90.0

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
RED = "\x1b[31m"

UNICODE_STYLE = {
    "top": ("┌", "┬", "┐"),
    "mid": ("├", "┼", "┤"),
    "bottom": ("└", "┴", "┘"),
    "h": "─",
    "v": "│",
    "full": "█",
    "empty": "░",
    "ellipsis": "…",
}
ASCII_STYLE = {
    "top": ("+", "+", "+"),
    "mid": ("+", "+", "+"),
    "bottom": ("+", "+", "+"),
    "h": "-",
    "v": "|",
    "full": "#",
    "empty": ".",
    "ellipsis": "~",
}


def supports_unicode(stream: TextIO) -> bool:
    """True when the stream encoding can print the box drawing characters."""
    encoding = getattr(stream, "encoding", None) or "ascii"
    sample = "".join(
        UNICODE_STYLE["top"] + UNICODE_STYLE["mid"] + UNICODE_STYLE["bottom"]
    ) + "".join(UNICODE_STYLE[key] for key in ("h", "v", "full", "empty", "ellipsis"))
    try:
        sample.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return False
    return True


def _enable_windows_vt() -> bool:
    """Turn on ANSI escape processing in the Windows console."""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetStdHandle.restype = wintypes.HANDLE
        kernel32.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = wintypes.DWORD()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        enable_vt = 0x0004  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
        if mode.value & enable_vt:
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | enable_vt))
    except (OSError, AttributeError):
        return False


def should_use_color(
    stream: TextIO,
    no_color_flag: bool = False,
    environ: Mapping[str, str] | None = None,
    platform: str = sys.platform,
) -> bool:
    """Decide whether to emit ANSI colors (see https://no-color.org)."""
    environ = os.environ if environ is None else environ
    if no_color_flag or environ.get("NO_COLOR"):
        return False
    if environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    if not callable(isatty) or not isatty():
        return False
    if platform == "win32":
        return _enable_windows_vt()
    return True


def usage_color(percent: float) -> str:
    if percent >= CRITICAL_PERCENT:
        return RED
    if percent >= WARN_PERCENT:
        return YELLOW
    return GREEN


def usage_bar(percent: float, style: Mapping, width: int = BAR_WIDTH) -> str:
    filled = int(round(max(0.0, min(100.0, percent)) * width / 100.0))
    return style["full"] * filled + style["empty"] * (width - filled)


def _truncate(text: str, limit: int, ellipsis: str) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - len(ellipsis)] + ellipsis


def render(
    volumes: Sequence[Volume],
    current: str | None = None,
    *,
    unicode: bool = True,
    color: bool = False,
    max_width: int | None = None,
) -> str:
    """Return the table as a string (without a trailing newline)."""
    style = UNICODE_STYLE if unicode else ASCII_STYLE

    rows: list[list[str]] = []
    colors: list[list[str]] = []
    for volume in volumes:
        percent = volume.percent_used
        drive = volume.mountpoint
        if volume.mountpoint == current:
            drive = f"{drive} {CURRENT_MARK}"
        rows.append(
            [
                drive,
                _truncate(volume.label, NAME_MAX, style["ellipsis"]) or "-",
                volume.fstype or "-",
                format_size(volume.total),
                format_size(volume.used),
                format_size(volume.free),
                f"{percent:.0f}%",
                usage_bar(percent, style),
            ]
        )
        tint = usage_color(percent)
        colors.append(["", "", "", "", "", "", tint, tint])

    headers = list(HEADERS)
    widths = [max([len(h)] + [len(row[i]) for row in rows]) for i, h in enumerate(headers)]

    def table_width(cols: Sequence[int]) -> int:
        return sum(cols) + 3 * len(cols) + 1

    if max_width is not None and table_width(widths) > max_width:
        # Narrow terminal: drop the bar, the percentage still tells the story.
        headers.pop()
        widths.pop()
        rows = [row[:-1] for row in rows]
        colors = [row[:-1] for row in colors]

    def border(kind: str) -> str:
        left, middle, right = style[kind]
        return left + middle.join(style["h"] * (w + 2) for w in widths) + right

    def line(cells: Sequence[str], tints: Sequence[str], bold: bool = False) -> str:
        parts = []
        for header, cell, width, tint in zip(headers, cells, widths, tints):
            padded = cell.rjust(width) if header in RIGHT_ALIGNED else cell.ljust(width)
            if color and bold:
                padded = BOLD + padded + RESET
            elif color and tint:
                padded = tint + padded + RESET
            parts.append(f" {padded} ")
        return style["v"] + style["v"].join(parts) + style["v"]

    out = [border("top"), line(headers, [""] * len(headers), bold=True), border("mid")]
    out.extend(line(row, tints) for row, tints in zip(rows, colors))
    out.append(border("bottom"))
    if current is not None:
        out.append(f"{CURRENT_MARK} current drive")
    return "\n".join(out)
