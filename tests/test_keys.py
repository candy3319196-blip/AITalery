import unittest

from bot.control.keys import KeyController


class TestKeys(unittest.TestCase):
    def test_tap_maps_key(self):
        k = KeyController(keymap={"attack": "ctrl"}, dry_run=True, humanize=False, delay_range=(0, 0))
        k.tap("attack", duration=0.0)
        self.assertEqual([a.kind for a in k.actions], ["press", "release"])
        self.assertEqual(k.actions[0].key, "ctrl")

    def test_hold_records_sleep(self):
        k = KeyController(dry_run=True, humanize=False, delay_range=(0, 0))
        k.hold("right", 0.1)
        self.assertEqual([a.kind for a in k.actions], ["press", "sleep", "release"])
        self.assertAlmostEqual(k.actions[1].duration, 0.1)

    def test_humanize_adds_delay(self):
        k = KeyController(dry_run=True, humanize=True, delay_range=(0.1, 0.1))
        k.sleep(0.2)
        self.assertAlmostEqual(k.actions[0].duration, 0.3)

    def test_zero_sleep_not_recorded(self):
        k = KeyController(dry_run=True, humanize=False, delay_range=(0, 0))
        k.sleep(0)
        self.assertEqual(k.actions, [])


if __name__ == "__main__":
    unittest.main()
