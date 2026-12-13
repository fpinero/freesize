"""Platform independent data model and size helpers."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field

SIZE_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")


@dataclass(frozen=True)
class MountEntry:
    """A mounted filesystem or drive as reported by the operating system."""

    device: str
    mountpoint: str
    fstype: str = ""
    options: tuple = field(default_factory=tuple)


@dataclass(frozen=True)
class Volume:
    """A measured volume, ready to be rendered."""

    mountpoint: str
    label: str
    fstype: str
    total: int
    used: int
    free: int

    @property
    def percent_used(self) -> float:
        # Same formula as df: used / (used + available). On Linux it accounts
        # for blocks reserved for root, which are neither used nor available.
        capacity = self.used + self.free
        if capacity <= 0:
            return 0.0
        return self.used * 100.0 / capacity


def measure(mountpoint: str, label: str, fstype: str) -> Volume | None:
    """Return the usage of ``mountpoint`` or None when it cannot be read."""
    try:
        usage = shutil.disk_usage(mountpoint)
    except OSError:
        return None
    return Volume(mountpoint, label, fstype, usage.total, usage.used, usage.free)


def format_size(num_bytes: int) -> str:
    """Format a byte count with binary units, for example ``92.3 GiB``."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    value = float(num_bytes)
    for unit in SIZE_UNITS[1:]:
        value /= 1024.0
        # Promote to the next unit when rounding would print "1024.0".
        if round(value, 1) < 1024 or unit == SIZE_UNITS[-1]:
            return f"{value:.1f} {unit}"
    raise AssertionError("unreachable")
