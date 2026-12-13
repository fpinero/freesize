import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import install  # noqa: E402


class FakeEditor:
    def __init__(self):
        self.entries = []

    def ensure(self, bin_dir):
        if bin_dir in self.entries:
            return None
        self.entries.append(bin_dir)
        return "fake"

    def remove(self, bin_dir):
        if bin_dir not in self.entries:
            return []
        self.entries.remove(bin_dir)
        return ["fake"]


class PathStringTest(unittest.TestCase):
    def test_add_and_remove(self):
        value = "C:\\Windows;C:\\Tools"
        added = install.path_add(value, "C:\\Users\\Peña\\bin")
        self.assertEqual(added, "C:\\Windows;C:\\Tools;C:\\Users\\Peña\\bin")
        self.assertEqual(install.path_add(added, "c:\\users\\peña\\BIN\\"), added)
        self.assertEqual(install.path_remove(added, "C:\\Users\\Peña\\bin"), value)

    def test_add_to_empty(self):
        self.assertEqual(install.path_add("", "C:\\x"), "C:\\x")

    def test_remove_cleans_empty_items(self):
        self.assertEqual(install.path_remove("A;;B;X;", "X"), "A;B")

    def test_on_path(self):
        self.assertTrue(install.on_path("/home/u/.local/bin", "/usr/bin:/home/u/.local/bin/", ":"))
        self.assertFalse(install.on_path("/home/u/.local/bin", "/usr/bin", ":"))
        self.assertTrue(install.on_path("C:\\Tools", "c:\\tools;C:\\Windows", ";"))


class RcTest(unittest.TestCase):
    def test_add_is_idempotent_and_removable(self):
        original = "alias ll='ls -l'\n"
        added = install.rc_add(original, "/home/u/.local/bin", "/home/u")
        self.assertIn('export PATH="$HOME/.local/bin:$PATH"', added)
        self.assertEqual(install.rc_add(added, "/home/u/.local/bin", "/home/u"), added)
        self.assertEqual(install.rc_remove(added), original)

    def test_no_trailing_newline(self):
        added = install.rc_add("export A=1", "/opt/bin", "/home/u")
        self.assertIn('export PATH="/opt/bin:$PATH"', added)
        self.assertEqual(install.rc_remove(added), "export A=1\n")

    def test_rc_files(self):
        self.assertEqual(install.rc_files("/h", "/bin/zsh", "darwin")[0], "/h/.zshrc")
        self.assertEqual(install.rc_files("/h", "/bin/bash", "darwin")[0], "/h/.bash_profile")
        self.assertEqual(install.rc_files("/h", "/bin/bash", "linux")[0], "/h/.bashrc")
        self.assertEqual(install.rc_files("/h", "/usr/bin/fish", "linux")[0], "/h/.profile")


class CmdShimTest(unittest.TestCase):
    def test_non_ascii_python_path_uses_oem_encoding(self):
        data = install.cmd_shim_bytes("C:\\Users\\Peña\\Python\\python.exe", "cp850")
        self.assertIn("Peña".encode("cp850"), data)
        self.assertNotIn("Peña".encode(), data)
        self.assertIn(b'"%~dp0..\\freesize_launcher.py" %*', data)
        self.assertTrue(data.endswith(b"\r\n"))

    def test_unencodable_path_falls_back_to_py(self):
        data = install.cmd_shim_bytes("C:\\Users\\张\\python.exe", "cp850")
        self.assertIn(b"py -3 ", data)

    def test_percent_is_escaped(self):
        data = install.cmd_shim_bytes("C:\\100%\\python.exe", "cp850")
        self.assertIn(b"100%%", data)


class InstallFlowTest(unittest.TestCase):
    def run_launcher(self, launcher, cwd):
        return subprocess.run(
            [sys.executable, launcher, "--no-color"],
            capture_output=True,
            text=True,
            cwd=cwd,
            env={**os.environ, "PYTHONPATH": ""},
        )

    def test_posix_install_and_uninstall(self):
        with tempfile.TemporaryDirectory() as home:
            layout = install.posix_layout(home)
            editor = FakeEditor()
            messages = []
            install.install(
                layout,
                editor,
                windows=False,
                source_dir=ROOT,
                python_exe=sys.executable,
                path_env="/usr/bin",
                say=messages.append,
            )
            self.assertTrue(os.access(layout.launcher, os.X_OK) or os.name == "nt")
            self.assertTrue(os.path.isfile(os.path.join(layout.lib_dir, "freesize", "cli.py")))
            self.assertFalse(
                os.path.exists(os.path.join(layout.lib_dir, "freesize", "__pycache__"))
            )
            self.assertEqual(editor.entries, [layout.bin_dir])

            if sys.platform != "win32":
                result = self.run_launcher(layout.launcher, home)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("current drive", result.stdout)

            # Reinstall is idempotent.
            install.install(
                layout,
                editor,
                windows=False,
                source_dir=ROOT,
                python_exe=sys.executable,
                path_env="/usr/bin",
                say=messages.append,
            )
            self.assertEqual(editor.entries, [layout.bin_dir])

            install.uninstall(layout, editor, say=messages.append)
            self.assertFalse(os.path.exists(layout.launcher))
            self.assertFalse(os.path.exists(layout.lib_dir))
            self.assertEqual(editor.entries, [])

    def test_windows_layout_files(self):
        with tempfile.TemporaryDirectory() as local:
            layout = install.windows_layout(local)
            editor = FakeEditor()
            install.install(
                layout,
                editor,
                windows=True,
                source_dir=ROOT,
                python_exe="C:\\Python312\\python.exe",
                path_env="C:\\Windows",
                oem_encoding="cp850",
                say=lambda _: None,
            )
            launcher_py = os.path.join(layout.lib_dir, "freesize_launcher.py")
            self.assertTrue(os.path.isfile(launcher_py))
            self.assertTrue(layout.launcher.endswith("freesize.cmd"))
            with open(layout.launcher, "rb") as handle:
                self.assertIn(b'"C:\\Python312\\python.exe"', handle.read())
            result = self.run_launcher(launcher_py, local)
            self.assertEqual(result.returncode, 0, result.stderr)

            install.uninstall(layout, editor, say=lambda _: None)
            self.assertFalse(os.path.exists(layout.lib_dir))

    def test_uninstall_keeps_foreign_launcher(self):
        with tempfile.TemporaryDirectory() as home:
            layout = install.posix_layout(home)
            os.makedirs(layout.bin_dir)
            with open(layout.launcher, "w") as handle:
                handle.write("#!/bin/sh\necho someone else's freesize\n")
            install.uninstall(layout, FakeEditor(), say=lambda _: None)
            self.assertTrue(os.path.exists(layout.launcher))


@unittest.skipIf(sys.platform == "win32", "rc files are only edited on macOS and Linux")
class PosixEditorTest(unittest.TestCase):
    def test_rc_round_trip(self):
        with tempfile.TemporaryDirectory() as home:
            rc = os.path.join(home, ".zshrc")
            with open(rc, "w") as handle:
                handle.write("export EDITOR=vim\n")
            editor = install.PosixPathEditor(home, "/bin/zsh", "darwin")
            bin_dir = os.path.join(home, ".local", "bin")
            self.assertEqual(editor.ensure(bin_dir), rc)
            self.assertIsNone(editor.ensure(bin_dir))
            self.assertEqual(editor.remove(bin_dir), [rc])
            with open(rc) as handle:
                self.assertEqual(handle.read(), "export EDITOR=vim\n")


if __name__ == "__main__":
    unittest.main()
