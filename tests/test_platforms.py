import os
import sys
import tempfile
import unittest

from freesize.platforms import UnsupportedPlatformError, get_backend, linux, macos, windows
from freesize.volumes import MountEntry

# Real output of /sbin/mount on the development Mac.
MACOS_MOUNT = """\
/dev/disk3s1s1 on / (apfs, sealed, local, read-only, journaled)
devfs on /dev (devfs, local, nobrowse)
/dev/disk3s6 on /System/Volumes/VM (apfs, local, noexec, journaled, noatime, nobrowse)
/dev/disk3s2 on /System/Volumes/Preboot (apfs, local, journaled, nobrowse)
/dev/disk3s4 on /System/Volumes/Update (apfs, local, journaled, nobrowse)
/dev/disk1s2 on /System/Volumes/xarts (apfs, local, noexec, journaled, noatime, nobrowse)
/dev/disk1s1 on /System/Volumes/iSCPreboot (apfs, local, journaled, nobrowse)
/dev/disk1s3 on /System/Volumes/Hardware (apfs, local, journaled, nobrowse)
/dev/disk3s5 on /System/Volumes/Data (apfs, local, journaled, nobrowse, protect, root data)
map auto_home on /System/Volumes/Data/home (autofs, automounted, nobrowse)
/dev/disk6s1 on /Volumes/Ext1Tb (hfs, local, nodev, nosuid, journaled, noowners)
/dev/disk4s1 on /Volumes/64GMODELOS (exfat, local, nodev, nosuid, noowners, noatime, fskit)
"""

MACOS_TRICKY = """\
/dev/disk7s1 on /Volumes/My Disk (Backup) (apfs, local, nodev, nosuid, journaled)
//user@nas.local/Photos on stage on /Volumes/Photos on stage (smbfs, nodev, nosuid, mounted by user)
garbage line without the expected format
"""

LINUX_MOUNTS = """\
sysfs /sys sysfs rw,nosuid,nodev,noexec,relatime 0 0
proc /proc proc rw,nosuid,nodev,noexec,relatime 0 0
/dev/nvme0n1p2 / ext4 rw,relatime 0 0
tmpfs /run tmpfs rw,nosuid,nodev 0 0
/dev/nvme0n1p1 /boot/efi vfat rw,relatime 0 0
/dev/loop3 /snap/core22/1380 squashfs ro,nodev,relatime 0 0
/dev/sda1 /media/user/My\\040Drive exfat rw,nosuid,nodev 0 0
/dev/nvme0n1p3 /home btrfs rw,relatime,subvol=/@home 0 0
/dev/nvme0n1p3 /data btrfs rw,relatime,subvol=/@data 0 0
/dev/nvme0n1p2 /srv/bind ext4 rw,relatime 0 0
overlay /var/lib/docker/overlay2/abc/merged overlay rw 0 0
server:/export /mnt/nfs nfs4 rw 0 0
"""


def mountpoints(entries):
    return [e.mountpoint for e in entries]


class BackendSelectionTest(unittest.TestCase):
    def test_known_platforms(self):
        self.assertIs(get_backend("darwin"), macos)
        self.assertIs(get_backend("linux"), linux)
        self.assertIs(get_backend("win32"), windows)

    def test_unknown_platform(self):
        with self.assertRaises(UnsupportedPlatformError):
            get_backend("sunos5")


class MacOSTest(unittest.TestCase):
    def setUp(self):
        self.entries = macos.parse_mount_output(MACOS_MOUNT)

    def test_parse(self):
        self.assertEqual(len(self.entries), 12)
        root = self.entries[0]
        self.assertEqual(root.device, "/dev/disk3s1s1")
        self.assertEqual(root.mountpoint, "/")
        self.assertEqual(root.fstype, "apfs")
        self.assertIn("sealed", root.options)

    def test_default_hides_system_volumes(self):
        selected = macos.select(self.entries, "/", include_all=False)
        self.assertEqual(mountpoints(selected), ["/", "/Volumes/Ext1Tb", "/Volumes/64GMODELOS"])

    def test_all_shows_everything(self):
        selected = macos.select(self.entries, "/", include_all=False)
        everything = macos.select(self.entries, "/", include_all=True)
        self.assertEqual(len(everything), 12)
        self.assertLess(len(selected), len(everything))

    def test_current_is_kept_even_if_hidden(self):
        selected = macos.select(self.entries, "/System/Volumes/Data", include_all=False)
        self.assertIn("/System/Volumes/Data", mountpoints(selected))

    def test_tricky_names(self):
        entries = macos.parse_mount_output(MACOS_TRICKY)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].mountpoint, "/Volumes/My Disk (Backup)")
        self.assertEqual(entries[0].fstype, "apfs")
        self.assertEqual(entries[1].device, "//user@nas.local/Photos on stage")
        self.assertEqual(entries[1].mountpoint, "/Volumes/Photos on stage")
        self.assertEqual(entries[1].fstype, "smbfs")

    def test_network_only_with_all(self):
        entries = macos.parse_mount_output(MACOS_TRICKY)
        self.assertEqual(
            mountpoints(macos.select(entries, None, include_all=False)),
            ["/Volumes/My Disk (Backup)"],
        )
        self.assertEqual(len(macos.select(entries, None, include_all=True)), 2)

    @unittest.skipIf(sys.platform == "win32", "needs POSIX symlinks to /")
    def test_root_label_from_volumes_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "Ext1Tb"))
            os.symlink("/", os.path.join(tmp, "Macintosh HD"))
            self.assertEqual(macos.root_label(tmp), "Macintosh HD")

    def test_label_is_volume_name(self):
        entry = MountEntry("/dev/disk6s1", "/Volumes/Ext1Tb", "hfs")
        self.assertEqual(macos.describe(entry), ("Ext1Tb", "hfs"))


class LinuxTest(unittest.TestCase):
    def setUp(self):
        self.entries = linux.parse_mounts(LINUX_MOUNTS)

    def test_unescape(self):
        self.assertIn("/media/user/My Drive", mountpoints(self.entries))

    def test_default_selection(self):
        selected = linux.select(self.entries, "/", include_all=False)
        self.assertEqual(sorted(mountpoints(selected)), ["/", "/home", "/media/user/My Drive"])

    def test_btrfs_dedupe_prefers_current(self):
        selected = linux.select(self.entries, "/home", include_all=False)
        self.assertIn("/home", mountpoints(selected))
        self.assertNotIn("/data", mountpoints(selected))

    def test_bind_mount_dedupe_keeps_shortest(self):
        selected = linux.select(self.entries, None, include_all=False)
        self.assertIn("/", mountpoints(selected))
        self.assertNotIn("/srv/bind", mountpoints(selected))

    def test_hidden_entries(self):
        selected = mountpoints(linux.select(self.entries, "/", include_all=False))
        for hidden in ("/boot/efi", "/snap/core22/1380", "/run", "/mnt/nfs", "/proc"):
            self.assertNotIn(hidden, selected)

    def test_all(self):
        selected = mountpoints(linux.select(self.entries, "/", include_all=True))
        self.assertIn("/boot/efi", selected)
        self.assertIn("/mnt/nfs", selected)
        self.assertIn("/srv/bind", selected)

    def test_decode_label(self):
        self.assertEqual(linux.decode_label("My\\x20Drive"), "My Drive")


class WindowsTest(unittest.TestCase):
    def setUp(self):
        self.entries = [
            windows.make_entry("C:\\", windows.DRIVE_FIXED),
            windows.make_entry("D:\\", windows.DRIVE_CDROM),
            windows.make_entry("E:\\", windows.DRIVE_REMOVABLE),
            windows.make_entry("Z:\\", windows.DRIVE_REMOTE),
            windows.make_entry("Q:\\", windows.DRIVE_NO_ROOT_DIR),
        ]

    def test_default(self):
        selected = windows.select(self.entries, "C:\\", include_all=False)
        self.assertEqual(mountpoints(selected), ["C:\\", "E:\\"])

    def test_all(self):
        selected = windows.select(self.entries, "C:\\", include_all=True)
        self.assertEqual(mountpoints(selected), ["C:\\", "D:\\", "E:\\", "Z:\\"])

    def test_google_drive_by_label(self):
        self.assertTrue(windows.is_cloud_drive("Google Drive", []))
        self.assertTrue(windows.is_cloud_drive("GOOGLE DRIVE", []))
        self.assertFalse(windows.is_cloud_drive("Windows", ["Users", "Windows"]))

    def test_google_drive_by_root_marker(self):
        self.assertTrue(windows.is_cloud_drive("Work", ["My Drive", ".shortcut-targets-by-id"]))
        self.assertFalse(windows.is_cloud_drive("Data", ["My Drive"]))

    def test_google_drive_label_hides_without_listing(self):
        entry = windows.make_entry("G:\\", windows.DRIVE_FIXED)
        self.assertTrue(windows.is_hidden_after_describe(entry, "Google Drive", "FAT32"))

    def test_current_network_drive_is_kept(self):
        selected = windows.select(self.entries, "Z:\\", include_all=False)
        self.assertIn("Z:\\", mountpoints(selected))


if __name__ == "__main__":
    unittest.main()
