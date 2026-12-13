"""Locate the volume that contains the current working directory."""

from __future__ import annotations

import ntpath
import posixpath
from collections.abc import Iterable


def find_current_posix(mountpoints: Iterable[str], cwd: str) -> str | None:
    """Return the longest mountpoint that contains ``cwd``.

    ``cwd`` must already be a resolved path. On macOS, firmlinks are
    transparent at path level, so ``/Users/...`` resolves to ``/``.
    """
    cwd = posixpath.normpath(cwd)
    best: str | None = None
    for mountpoint in mountpoints:
        prefix = mountpoint.rstrip("/") + "/"
        if cwd == mountpoint or cwd.startswith(prefix):
            if best is None or len(mountpoint) > len(best):
                best = mountpoint
    return best


def find_current_windows(mountpoints: Iterable[str], cwd: str) -> str | None:
    """Return the drive root (``C:\\``) or UNC share that contains ``cwd``."""
    drive = ntpath.splitdrive(cwd)[0]
    if not drive:
        return None
    for mountpoint in mountpoints:
        if ntpath.splitdrive(mountpoint)[0].casefold() == drive.casefold():
            return mountpoint
    # Not a listed drive letter: typically a UNC path such as \\server\share.
    return drive + "\\"
