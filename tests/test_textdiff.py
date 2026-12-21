import unittest

from tkey.textdiff import edit


class TextDiffTest(unittest.TestCase):
    def test_equal_strings_need_no_edit(self):
        self.assertEqual(first=edit(shown="abc", wanted="abc"), second=(0, ""))

    def test_pure_append_keeps_prefix(self):
        self.assertEqual(first=edit(shown="ab", wanted="abc"), second=(0, "c"))

    def test_tone_rewrite_replaces_suffix(self):
        self.assertEqual(first=edit(shown="tie", wanted="tiê"), second=(1, "ê"))

    def test_full_replace_removes_shown(self):
        self.assertEqual(first=edit(shown="a", wanted="b"), second=(1, "b"))

    def test_shrink_removes_suffix_without_insertion(self):
        self.assertEqual(first=edit(shown="abc", wanted="ab"), second=(1, ""))

    def test_empty_shown_inserts_wanted(self):
        self.assertEqual(first=edit(shown="", wanted="abc"), second=(0, "abc"))

    def test_non_bmp_characters_count_as_one_code_point(self):
        self.assertEqual(first=edit(shown="a😀", wanted="a😁"), second=(1, "😁"))

    def test_combining_characters_are_separate_code_points(self):
        self.assertEqual(
            first=edit(shown="e\u0301", wanted="e\u0300"), second=(1, "\u0300"),
        )
        self.assertEqual(first=edit(shown="e\u0301", wanted="é"), second=(2, "é"))
