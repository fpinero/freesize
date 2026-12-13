"""Windows backend: drive letters through the Win32 API (ctypes)."""

from __future__ import annotations

import os
from collections.abc import Iterable

from freesize.current import find_current_windows
from freesize.volumes import MountEntry

# GetDriveTypeW return values.
DRIVE_UNKNOWN = 0
DRIVE_NO_ROOT_DIR = 1
DRIVE_REMOVABLE = 2
DRIVE_FIXED = 3
DRIVE_REMOTE = 4
DRIVE_CDROM = 5
DRIVE_RAMDISK = 6

DRIVE_TYPE_NAMES = {
    DRIVE_UNKNOWN: "unknown",
    DRIVE_NO_ROOT_DIR: "no-root",
    DRIVE_REMOVABLE: "removable",
    DRIVE_FIXED: "fixed",
    DRIVE_REMOTE: "remote",
    DRIVE_CDROM: "cdrom",
    DRIVE_RAMDISK: "ramdisk",
}
DEFAULT_TYPES = {"fixed", "removable", "ramdisk"}
HIDDEN_TYPES = {"unknown", "no-root"}

# Google Drive for desktop mounts a virtual drive that Windows reports as a
# fixed disk, with a size unrelated to the Drive storage plan. It is detected
# by its default label or by a hidden folder only Google Drive creates.
CLOUD_LABELS = ("google drive",)
CLOUD_ROOT_MARKERS = (".shortcut-targets-by-id",)

SEM_FAILCRITICALERRORS = 0x0001
MAX_PATH = 261


def _kernel32():
    import ctypes

    return ctypes.WinDLL("kernel32", use_last_error=True)


def make_entry(root: str, drive_type: int) -> MountEntry:
    return MountEntry(
        device=root,
        mountpoint=root,
        fstype="",
        options=(DRIVE_TYPE_NAMES.get(drive_type, "unknown"),),
    )


def read_mounts() -> list[MountEntry]:
    import ctypes

    kernel32 = _kernel32()
    # Process wide and never restored (short lived CLI): avoids the "There is
    # no disk in the drive" dialog when describing or measuring empty readers.
    kernel32.SetErrorMode(SEM_FAILCRITICALERRORS)
    size = kernel32.GetLogicalDriveStringsW(0, None)
    if not size:
        return []
    buffer = ctypes.create_unicode_buffer(size + 1)
    written = kernel32.GetLogicalDriveStringsW(size, buffer)
    roots = [root for root in buffer[:written].split("\x00") if root]
    return [make_entry(root, kernel32.GetDriveTypeW(root)) for root in roots]


def find_current(mountpoints: Iterable[str], cwd: str) -> str | None:
    return find_current_windows(mountpoints, cwd)


def drive_type(entry: MountEntry) -> str:
    return entry.options[0] if entry.options else "unknown"


def select(
    entries: Iterable[MountEntry], current: str | None, include_all: bool
) -> list[MountEntry]:
    selected = []
    for entry in entries:
        kind = drive_type(entry)
        if entry.mountpoint == current:
            selected.append(entry)
        elif include_all and kind not in HIDDEN_TYPES:
            selected.append(entry)
        elif kind in DEFAULT_TYPES:
            selected.append(entry)
    return selected


def describe(entry: MountEntry) -> tuple[str, str]:
    import ctypes

    kernel32 = _kernel32()
    label = ctypes.create_unicode_buffer(MAX_PATH)
    fstype = ctypes.create_unicode_buffer(MAX_PATH)
    ok = kernel32.GetVolumeInformationW(
        entry.mountpoint, label, MAX_PATH, None, None, None, fstype, MAX_PATH
    )
    if not ok:
        return "", ""
    return label.value, fstype.value


def is_cloud_drive(label: str, root_names: Iterable[str]) -> bool:
    """True for virtual cloud drives (Google Drive for desktop)."""
    folded = label.casefold()
    if any(name in folded for name in CLOUD_LABELS):
        return True
    names = {name.casefold() for name in root_names}
    return any(marker in names for marker in CLOUD_ROOT_MARKERS)


def _root_names(root: str) -> list[str]:
    try:
        return os.listdir(root)
    except OSError:
        return []


def is_hidden_after_describe(entry: MountEntry, label: str, fstype: str) -> bool:
    if is_cloud_drive(label, ()):
        return True
    if drive_type(entry) != "fixed":
        return False
    return is_cloud_drive("", _root_names(entry.mountpoint))
