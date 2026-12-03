import unittest

from PIL import Image

from bot.perception.snapshot import snapshot


def draw_bar(frame: Image.Image, region, fill_fraction: float, color: tuple) -> None:
    x, y, w, h = region
    px = frame.load()
    fill_w = int(w * fill_fraction)
    for dx in range(fill_w):
        for dy in range(h):
            px[x + dx, y + dy] = color


class TestSnapshot(unittest.TestCase):
    def test_reads_hp_mp_from_frame(self):
        frame = Image.new("RGB", (400, 300), (60, 60, 60))
        hp_region = (50, 50, 200, 12)
        mp_region = (50, 80, 200, 12)
        draw_bar(frame, hp_region, 0.6, (220, 40, 40))
        draw_bar(frame, mp_region, 0.25, (40, 90, 230))
        state = snapshot(
            frame, {"hp_bar": hp_region, "mp_bar": mp_region},
        )
        self.assertAlmostEqual(state.hp, 0.6, delta=0.02)
        self.assertAlmostEqual(state.mp, 0.25, delta=0.03)
        self.assertEqual(state.image_size, (400, 300))

    def test_missing_regions_default_full(self):
        frame = Image.new("RGB", (100, 100), (60, 60, 60))
        state = snapshot(frame, {})
        self.assertEqual(state.hp, 1.0)
        self.assertEqual(state.mp, 1.0)


if __name__ == "__main__":
    unittest.main()
