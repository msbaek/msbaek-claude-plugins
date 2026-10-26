import unittest
from datetime import date

from _load import load

gm = load()


class MutateValueTest(unittest.TestCase):
    def test_integer_changes_by_nonzero_delta(self):
        out = gm.mutate_value("3", "k", allow_list=False)
        self.assertNotEqual(out, "3"); int(out)

    def test_thousands_separator_kept(self):
        out = gm.mutate_value("1,000", "k", allow_list=True)
        self.assertRegex(out, r"^\d{1,3}(,\d{3})+$|^\d{1,3}$"); self.assertNotEqual(out, "1,000")

    def test_decimal_keeps_scale(self):
        self.assertRegex(gm.mutate_value("1.50", "k", False), r"^-?\d+\.\d{2}$")

    def test_boolean_flips(self):
        self.assertEqual(gm.mutate_value("true", "k", False), "false")

    def test_iso_date_shifts_and_stays_valid(self):
        out = gm.mutate_value("2026-10-26", "k", False)
        date.fromisoformat(out); self.assertNotEqual(out, "2026-10-26")

    def test_list_mutates_one_item_only_when_allowed(self):
        out = gm.mutate_value("a, b, c", "k", allow_list=True)
        self.assertEqual(len(out.split(", ")), 3); self.assertNotEqual(out, "a, b, c")

    def test_string_dither_is_one_edit(self):
        out = gm.mutate_value("골드", "k", False)
        self.assertNotEqual(out, "골드"); self.assertLessEqual(abs(len(out) - 2), 1)

    def test_empty_string_gets_a_char(self):
        self.assertEqual(len(gm.mutate_value("", "k", False)), 1)

    def test_deterministic(self):
        self.assertEqual(gm.mutate_value("1,000", "x:1:2:1,000", True),
                         gm.mutate_value("1,000", "x:1:2:1,000", True))

    def test_null_variants_are_dithered_not_replaced(self):
        for word in ("null", "nil", "none", "NULL"):
            out = gm.mutate_value(word, f"k-{word}", False)
            self.assertNotEqual(out, word)
            self.assertNotIn(out, ("0", "false", "unknown", "true"))
            # a dither keeps most of the original characters
            self.assertLessEqual(abs(len(out) - len(word)), 1)

    def test_list_with_thousands_separator_items_not_corrupted(self):
        out = gm.mutate_value("1,000, 2,000", "k", allow_list=True)
        # two items, each a plain integer or a thousands-grouped integer
        self.assertRegex(out, r"^(\d{1,3}(,\d{3})*|\d+), (\d{1,3}(,\d{3})*|\d+)$")
        # "1,00" (a thousands group cut by the list split) is forbidden
        self.assertNotRegex(out, r"(?<!\d)\d,\d{2}(?!\d)")

    def test_list_of_plain_words_still_three_items(self):
        out = gm.mutate_value("a, b, c", "k", allow_list=True)
        self.assertEqual(len(out.split(", ")), 3)


if __name__ == "__main__":
    unittest.main()
