"""Operating system backends.

Every backend module exposes the same functions:

- ``read_mounts()``: list of ``MountEntry`` read from the system.
- ``find_current(mountpoints, cwd)``: mountpoint that contains ``cwd``.
- ``select(entries, current, include_all)``: entries to show. Pure function,
  the current volume is always kept.
- ``describe(entry)``: ``(label, fstype)`` of a selected entry.

Optional:

- ``is_hidden_after_describe(entry, label, fstype)``: hide a selected entry
  by default once its label is known (for example cloud drives that report
  themselves as fixed disks). Ignored with ``--all`` and for the current drive.
"""

from __future__ import annotations

import sys
from types import ModuleType


class UnsupportedPlatformError(RuntimeError):
    """Raised when there is no backend for the running operating system."""


def get_backend(platform: str = sys.platform) -> ModuleType:
    """Return the backend module for ``platform`` (a ``sys.platform`` value)."""
    if platform.startswith("linux"):
        from freesize.platforms import linux

        return linux
    if platform == "darwin":
        from freesize.platforms import macos

        return macos
    if platform in ("win32", "cygwin"):
        from freesize.platforms import windows

        return windows
    raise UnsupportedPlatformError(f"unsupported platform: {platform}")
