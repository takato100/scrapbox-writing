"""python3 tests.py"""
import unittest

from fmt_check import check


class FmtCheckTest(unittest.TestCase):
    def test_indent_and_blank_lines_only(self):
        orig = ["今回は、", "A、B、Cを出します。", "", "以上。"]
        new = ["今回は、", " A、", " B、", " Cを出します。", "以上。"]
        self.assertIsNone(check(orig, new))

    def test_changed_text_fails(self):
        self.assertIsNotNone(check(["A、B"], ["A、C"]))

    def test_added_markup_fails(self):
        self.assertIsNotNone(check(["材料"], ["[* 材料]"]))

    def test_dropped_line_fails(self):
        self.assertIsNotNone(check(["一行目", "二行目"], ["一行目"]))


if __name__ == "__main__":
    unittest.main()
