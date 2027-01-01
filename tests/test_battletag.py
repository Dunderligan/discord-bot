import unittest

from support import BotTestCase  # noqa: F401 - ensures src is on sys.path

from battletag import get_battletag_name, is_valid_battletag


class BattletagTest(unittest.TestCase):
    def test_validation(self):
        for battletag in ("Gnome#1337", "Åke#12345", "Gnome#123"):
            self.assertTrue(is_valid_battletag(battletag), battletag)
        for battletag in (
            "",
            "Gnome",
            "Gnome#",
            "#1337",
            "Gnome#12",
            "Gnome#abcd",
            "a#b#1234",
            "Gnome#1234567",
        ):
            self.assertFalse(is_valid_battletag(battletag), battletag)

    def test_name_has_no_numbers(self):
        self.assertEqual(get_battletag_name("Gnome2#1337"), "Gnome2")


if __name__ == "__main__":
    unittest.main()
