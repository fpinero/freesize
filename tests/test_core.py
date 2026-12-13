import types
import unittest

from freesize.core import collect
from freesize.current import find_current_posix, find_current_windows
from freesize.volumes import MountEntry, Volume, format_size


class FormatSizeTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(format_size(0), "0 B")
        self.assertEqual(format_size(1023), "1023 B")
        self.assertEqual(format_size(1024), "1.0 KiB")
        self.assertEqual(format_size(1536), "1.5 KiB")
        self.assertEqual(format_size(494384795648), "460.4 GiB")
        self.assertEqual(format_size(5 * 1024**4), "5.0 TiB")

    def test_rounding_promotes_unit(self):
        self.assertEqual(format_size(1024 * 1024 - 1), "1.0 MiB")


class PercentTest(unittest.TestCase):
    def test_reserved_blocks(self):
        # Linux style: used + free < total because of reserved blocks.
        volume = Volume("/", "", "ext4", total=100, used=45, free=45)
        self.assertAlmostEqual(volume.percent_used, 50.0)

    def test_empty(self):
        self.assertEqual(Volume("/", "", "", 0, 0, 0).percent_used, 0.0)


class FindCurrentTest(unittest.TestCase):
    def test_posix_longest_prefix(self):
        mounts = ["/", "/Volumes/Ext1Tb", "/System/Volumes/Data"]
        self.assertEqual(find_current_posix(mounts, "/Users/me/repo"), "/")
        self.assertEqual(find_current_posix(mounts, "/Volumes/Ext1Tb/a/b"), "/Volumes/Ext1Tb")
        self.assertEqual(find_current_posix(mounts, "/Volumes/Ext1Tb"), "/Volumes/Ext1Tb")

    def test_posix_no_false_prefix(self):
        mounts = ["/", "/data"]
        self.assertEqual(find_current_posix(mounts, "/database/x"), "/")

    def test_windows_drive(self):
        mounts = ["C:\\", "D:\\"]
        self.assertEqual(find_current_windows(mounts, "d:\\work\\repo"), "D:\\")

    def test_windows_unc(self):
        self.assertEqual(
            find_current_windows(["C:\\"], "\\\\server\\share\\dir"), "\\\\server\\share\\"
        )


def fake_backend(entries, current):
    def select(items, cur, include_all):
        return [e for e in items if include_all or e.fstype != "hidden" or e.mountpoint == cur]

    return types.SimpleNamespace(
        read_mounts=lambda: list(entries),
        find_current=lambda mountpoints, cwd: current,
        select=select,
        describe=lambda entry: (entry.mountpoint.strip("/") or "root", entry.fstype),
    )


def fake_measure(mountpoint, label, fstype):
    if mountpoint == "/broken":
        return None
    total = 0 if mountpoint == "/empty" else 100
    return Volume(mountpoint, label, fstype, total, total // 2, total // 2)


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.entries = [
            MountEntry("a", "/", "apfs"),
            MountEntry("b", "/Volumes/Zeta", "hfs"),
            MountEntry("c", "/Volumes/alpha", "exfat"),
            MountEntry("d", "/hidden", "hidden"),
            MountEntry("e", "/broken", "apfs"),
            MountEntry("f", "/empty", "apfs"),
        ]

    def test_current_first_then_sorted(self):
        volumes, current = collect(
            cwd="/x", backend=fake_backend(self.entries, "/Volumes/Zeta"), measure_fn=fake_measure
        )
        self.assertEqual(current, "/Volumes/Zeta")
        self.assertEqual([v.mountpoint for v in volumes], ["/Volumes/Zeta", "/", "/Volumes/alpha"])

    def test_hidden_current_is_shown_first(self):
        volumes, _ = collect(
            cwd="/x", backend=fake_backend(self.entries, "/hidden"), measure_fn=fake_measure
        )
        self.assertEqual(volumes[0].mountpoint, "/hidden")

    def test_unlisted_current_is_added(self):
        volumes, current = collect(
            cwd="/x", backend=fake_backend(self.entries, "/net/share"), measure_fn=fake_measure
        )
        self.assertEqual(current, "/net/share")
        self.assertEqual(volumes[0].mountpoint, "/net/share")

    def test_hidden_after_describe(self):
        backend = fake_backend(self.entries, "/")
        backend.is_hidden_after_describe = lambda entry, label, fstype: fstype == "hfs"
        volumes, _ = collect(cwd="/x", backend=backend, measure_fn=fake_measure)
        self.assertNotIn("/Volumes/Zeta", [v.mountpoint for v in volumes])

        volumes, _ = collect(include_all=True, cwd="/x", backend=backend, measure_fn=fake_measure)
        self.assertIn("/Volumes/Zeta", [v.mountpoint for v in volumes])

        current_backend = fake_backend(self.entries, "/Volumes/Zeta")
        current_backend.is_hidden_after_describe = backend.is_hidden_after_describe
        volumes, _ = collect(cwd="/x", backend=current_backend, measure_fn=fake_measure)
        self.assertEqual(volumes[0].mountpoint, "/Volumes/Zeta")

    def test_unmeasurable_current_is_dropped(self):
        volumes, current = collect(
            cwd="/x", backend=fake_backend(self.entries, "/broken"), measure_fn=fake_measure
        )
        self.assertIsNone(current)
        self.assertNotIn("/broken", [v.mountpoint for v in volumes])


if __name__ == "__main__":
    unittest.main()
