import io
import re
import unittest

from freesize import render as r
from freesize.volumes import Volume

ANSI = re.compile(r"\x1b\[[0-9;]*m")

VOLUMES = [
    Volume("/", "Macintosh HD", "apfs", 494384795648, 396068896768, 98315898880),
    Volume("/Volumes/Ext1Tb", "Ext1Tb", "hfs", 999947964416, 166413381632, 833534582784),
    Volume("/Volumes/Full", "", "", 100, 95, 5),
]


class FakeStream(io.StringIO):
    def __init__(self, tty, encoding="utf-8"):
        super().__init__()
        self._tty = tty
        self._encoding = encoding

    def isatty(self):
        return self._tty

    @property
    def encoding(self):
        return self._encoding


class RenderTest(unittest.TestCase):
    def test_rows_are_aligned(self):
        table = r.render(VOLUMES, "/")
        lines = table.splitlines()
        self.assertEqual(lines[-1], "* current drive")
        widths = {len(line) for line in lines[:-1]}
        self.assertEqual(len(widths), 1, table)

    def test_current_marked_first(self):
        lines = r.render(VOLUMES, "/").splitlines()
        self.assertIn("/ *", lines[3])
        self.assertIn("Macintosh HD", lines[3])

    def test_ascii_fallback(self):
        table = r.render(VOLUMES, "/", unicode=False)
        table.encode("ascii")
        self.assertTrue(table.startswith("+-"))
        self.assertIn("#", table)

    def test_empty_label_and_type(self):
        line = r.render(VOLUMES, None).splitlines()[5]
        self.assertIn("/Volumes/Full", line)
        self.assertIn(" - ", line)

    def test_no_color_by_default(self):
        self.assertIsNone(ANSI.search(r.render(VOLUMES, "/")))

    def test_color_thresholds(self):
        table = r.render(VOLUMES, "/", color=True)
        self.assertIn(r.YELLOW + " 80%", table)
        self.assertIn(r.GREEN + " 17%", table)
        self.assertIn(r.RED + " 95%", table)
        plain = ANSI.sub("", table)
        self.assertEqual(plain, r.render(VOLUMES, "/"))

    def test_narrow_terminal_drops_bar(self):
        wide = r.render(VOLUMES, "/")
        narrow = r.render(VOLUMES, "/", max_width=80)
        self.assertIn("Usage", wide)
        self.assertNotIn("Usage", narrow)

    def test_long_label_truncated(self):
        volume = Volume("/x", "A" * 40, "apfs", 10, 5, 5)
        table = r.render([volume], None)
        self.assertIn("A" * (r.NAME_MAX - 1) + "…", table)

    def test_bar(self):
        self.assertEqual(r.usage_bar(0, r.ASCII_STYLE, 10), "." * 10)
        self.assertEqual(r.usage_bar(50, r.ASCII_STYLE, 10), "#" * 5 + "." * 5)
        self.assertEqual(r.usage_bar(150, r.ASCII_STYLE, 10), "#" * 10)


class ColorDecisionTest(unittest.TestCase):
    def test_tty_enables_color(self):
        self.assertTrue(r.should_use_color(FakeStream(True), environ={}, platform="linux"))

    def test_pipe_disables_color(self):
        self.assertFalse(r.should_use_color(FakeStream(False), environ={}, platform="linux"))

    def test_flag_and_env(self):
        tty = FakeStream(True)
        self.assertFalse(r.should_use_color(tty, True, environ={}, platform="linux"))
        self.assertFalse(r.should_use_color(tty, environ={"NO_COLOR": "1"}, platform="linux"))
        self.assertFalse(r.should_use_color(tty, environ={"TERM": "dumb"}, platform="linux"))
        # NO_COLOR must be non-empty to take effect.
        self.assertTrue(r.should_use_color(tty, environ={"NO_COLOR": ""}, platform="linux"))

    def test_unicode_support(self):
        self.assertTrue(r.supports_unicode(FakeStream(True, "utf-8")))
        self.assertFalse(r.supports_unicode(FakeStream(True, "cp1252")))
        self.assertFalse(r.supports_unicode(FakeStream(True, "ascii")))


if __name__ == "__main__":
    unittest.main()
