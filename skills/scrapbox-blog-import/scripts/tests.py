"""python3 tests.py"""
import unittest

from fmt_check import check
from fmt_split import split


class FmtCheckTest(unittest.TestCase):
    def test_layout_only_passes(self):
        orig = ["今回は、", "A、B、Cを出します。", "", "以上。"]
        new = ["今回は、", " A、B、Cを出します。", "[** 以上。]"]
        self.assertIsNone(check(orig, new))

    def test_item_label_may_be_bolded(self):
        self.assertIsNone(check(["畑：南向き"], [" [* 畑]：南向き"]))

    def test_changed_text_fails(self):
        self.assertIsNotNone(check(["A、B"], ["A、C"]))

    def test_dropped_line_fails(self):
        self.assertIsNotNone(check(["一行目", "二行目"], ["一行目"]))


class SplitTest(unittest.TestCase):
    def test_head_body_foot(self):
        lines = ["題", "2行目", "", "本文1", "本文2", "", "この旅の 前: [a]"]
        h, b, f = split(lines)
        self.assertEqual((h, b, f), (["題", "2行目", ""], ["本文1", "本文2"], ["", "この旅の 前: [a]"]))


if __name__ == "__main__":
    unittest.main()
