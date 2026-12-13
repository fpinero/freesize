"""Linux backend: parses ``/proc/self/mounts``."""

from __future__ import annotations

import functools
import os
import posixpath
import re
from collections.abc import Iterable

from freesize.current import find_current_posix
from freesize.volumes import MountEntry

MOUNTS_FILE = "/proc/self/mounts"
LABELS_DIR = "/dev/disk/by-label"

# Filesystems backed by a real disk. Everything else (proc, sysfs, tmpfs,
# overlay, squashfs, network filesystems...) is only shown with --all.
REAL_FSTYPES = {
    "ext2",
    "ext3",
    "ext4",
    "xfs",
    "btrfs",
    "zfs",
    "bcachefs",
    "jfs",
    "reiserfs",
    "f2fs",
    "vfat",
    "exfat",
    "ntfs",
    "ntfs3",
    "fuseblk",
    "hfs",
    "hfsplus",
    "apfs",
}

_OCTAL_ESCAPE = re.compile(r"\\([0-7]{3})")
_HEX_ESCAPE = re.compile(r"\\x([0-9a-fA-F]{2})")


def _unescape_octal(value: str) -> str:
    """Decode the kernel escapes of /proc/mounts (``\\040`` is a space)."""
    return _OCTAL_ESCAPE.sub(lambda m: chr(int(m.group(1), 8)), value)


def parse_mounts(text: str) -> list[MountEntry]:
    """Parse the content of ``/proc/self/mounts``."""
    entries = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 4:
            continue
        device, mountpoint, fstype, options = fields[:4]
        entries.append(
            MountEntry(
                device=_unescape_octal(device),
                mountpoint=_unescape_octal(mountpoint),
                fstype=fstype,
                options=tuple(options.split(",")),
            )
        )
    return entries


def read_mounts() -> list[MountEntry]:
    try:
        with open(MOUNTS_FILE, encoding="utf-8", errors="replace") as handle:
            return parse_mounts(handle.read())
    except OSError:
        return []


def find_current(mountpoints: Iterable[str], cwd: str) -> str | None:
    return find_current_posix(mountpoints, os.path.realpath(cwd))


def _is_boot(mountpoint: str) -> bool:
    return mountpoint == "/boot" or mountpoint.startswith("/boot/")


def is_default_visible(entry: MountEntry) -> bool:
    """Real disks only: no pseudo filesystems, snap loops or boot partitions."""
    if entry.fstype not in REAL_FSTYPES:
        return False
    if entry.device.startswith("/dev/loop"):
        return False
    return not _is_boot(entry.mountpoint)


def select(
    entries: Iterable[MountEntry], current: str | None, include_all: bool
) -> list[MountEntry]:
    entries = list(entries)
    by_mountpoint: dict[str, MountEntry] = {}
    for entry in entries:
        # A later mount on the same path hides the earlier one.
        by_mountpoint[entry.mountpoint] = entry

    candidates = [
        entry
        for entry in by_mountpoint.values()
        if include_all or entry.mountpoint == current or is_default_visible(entry)
    ]
    if include_all:
        return candidates

    # One row per device: bind mounts and btrfs subvolumes repeat the same
    # numbers. Keep the current mountpoint, otherwise the shortest path.
    chosen: dict[str, MountEntry] = {}
    for entry in candidates:
        kept = chosen.get(entry.device)
        if kept is None or (
            kept.mountpoint != current
            and (entry.mountpoint == current or len(entry.mountpoint) < len(kept.mountpoint))
        ):
            chosen[entry.device] = entry
    return list(chosen.values())


def decode_label(name: str) -> str:
    """Decode the udev escapes of /dev/disk/by-label (``\\x20`` is a space)."""
    return _HEX_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), name)


@functools.lru_cache(maxsize=1)
def _labels_by_device() -> dict[str, str]:
    labels = {}
    try:
        names = os.listdir(LABELS_DIR)
    except OSError:
        return labels
    for name in names:
        target = os.path.realpath(os.path.join(LABELS_DIR, name))
        labels[target] = decode_label(name)
    return labels


def describe(entry: MountEntry) -> tuple[str, str]:
    label = ""
    if entry.device.startswith("/dev/"):
        label = _labels_by_device().get(os.path.realpath(entry.device), "")
    if not label:
        label = posixpath.basename(entry.mountpoint.rstrip("/"))
    return label, entry.fstype
