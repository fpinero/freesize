"""macOS backend: parses the output of ``mount``."""

from __future__ import annotations

import os
import posixpath
import re
import subprocess
from collections.abc import Iterable

from freesize.current import find_current_posix
from freesize.volumes import MountEntry

# "<device> on <mountpoint> (<fstype>, <option>, ...)". The mountpoint always
# starts with "/" and the options never contain parentheses, so names with
# spaces, parentheses or " on " are handled.
_MOUNT_LINE = re.compile(r"^(?P<device>.+?) on (?P<mountpoint>/.*) \((?P<options>[^()]*)\)$")

HIDDEN_FSTYPES = {"devfs", "autofs", "nullfs"}
NETWORK_FSTYPES = {"smbfs", "nfs", "afpfs", "webdav", "cifs", "ftp"}

VOLUMES_DIR = "/Volumes"


def parse_mount_output(text: str) -> list[MountEntry]:
    """Parse the output of ``/sbin/mount`` into mount entries."""
    entries = []
    for line in text.splitlines():
        match = _MOUNT_LINE.match(line.strip())
        if not match:
            continue
        options = tuple(part.strip() for part in match.group("options").split(","))
        fstype = options[0] if options else ""
        entries.append(
            MountEntry(
                device=match.group("device"),
                mountpoint=match.group("mountpoint"),
                fstype=fstype,
                options=options[1:],
            )
        )
    return entries


def read_mounts() -> list[MountEntry]:
    try:
        output = subprocess.run(["/sbin/mount"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return parse_mount_output(output)


def find_current(mountpoints: Iterable[str], cwd: str) -> str | None:
    return find_current_posix(mountpoints, os.path.realpath(cwd))


def is_default_visible(entry: MountEntry) -> bool:
    """Real disks only: hide system (nobrowse), virtual and network volumes."""
    if "nobrowse" in entry.options:
        return False
    if entry.fstype in HIDDEN_FSTYPES or entry.fstype in NETWORK_FSTYPES:
        return False
    return True


def select(
    entries: Iterable[MountEntry], current: str | None, include_all: bool
) -> list[MountEntry]:
    selected = []
    seen = set()
    for entry in entries:
        if entry.mountpoint in seen:
            continue
        if include_all or entry.mountpoint == current or is_default_visible(entry):
            selected.append(entry)
            seen.add(entry.mountpoint)
    return selected


def root_label(volumes_dir: str = VOLUMES_DIR) -> str:
    """Name of the startup disk, from the /Volumes symlink pointing to "/"."""
    try:
        names = sorted(os.listdir(volumes_dir))
    except OSError:
        return ""
    for name in names:
        path = os.path.join(volumes_dir, name)
        if os.path.islink(path) and os.path.realpath(path) == "/":
            return name
    return ""


def describe(entry: MountEntry) -> tuple[str, str]:
    if entry.mountpoint == "/":
        return root_label(), entry.fstype
    return posixpath.basename(entry.mountpoint.rstrip("/")), entry.fstype
