"""Collect the volumes to show, with the current one first."""

from __future__ import annotations

import os
from types import ModuleType
from typing import Callable, Optional

from freesize.platforms import get_backend
from freesize.volumes import MountEntry, Volume, measure

MeasureFn = Callable[[str, str, str], Optional[Volume]]


def _getcwd() -> str | None:
    try:
        return os.getcwd()
    except OSError:
        # The working directory was deleted.
        return None


def collect(
    include_all: bool = False,
    cwd: str | None = None,
    backend: ModuleType | None = None,
    measure_fn: MeasureFn = measure,
) -> tuple[list[Volume], str | None]:
    """Return the volumes to show and the mountpoint of the current one."""
    backend = backend or get_backend()
    cwd = cwd if cwd is not None else _getcwd()

    entries = backend.read_mounts()
    mountpoints = [entry.mountpoint for entry in entries]
    current = backend.find_current(mountpoints, cwd) if cwd else None
    if current is not None and current not in mountpoints:
        entries.append(MountEntry(device=current, mountpoint=current))

    hide = getattr(backend, "is_hidden_after_describe", None)
    volumes = []
    for entry in backend.select(entries, current, include_all):
        label, fstype = backend.describe(entry)
        if (
            hide is not None
            and not include_all
            and entry.mountpoint != current
            and hide(entry, label, fstype)
        ):
            continue
        volume = measure_fn(entry.mountpoint, label, fstype)
        if volume is None:
            continue
        if volume.total == 0 and entry.mountpoint != current:
            # autofs maps and similar placeholders have no capacity.
            continue
        volumes.append(volume)

    volumes.sort(key=lambda v: (v.mountpoint != current, v.mountpoint.casefold()))
    if current not in {v.mountpoint for v in volumes}:
        current = None
    return volumes, current
