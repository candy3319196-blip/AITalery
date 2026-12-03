import unittest

from PIL import Image

from bot.perception.bars import fill_ratio


def make_bar(width: int, height: int, fill_fraction: float, color: tuple) -> Image.Image:
    """合成一个水平条：左侧 fill_fraction 为目标色，右侧灰色背景。"""
    img = Image.new("RGB", (width, height), (60, 60, 60))
    px = img.load()
    fill_w = int(width * fill_fraction)
    for x in range(fill_w):
        for y in range(height):
            px[x, y] = color
    return img


class TestBars(unittest.TestCase):
    def test_half_red(self):
        img = make_bar(100, 10, 0.6, (220, 40, 40))
        self.assertAlmostEqual(fill_ratio(img, "red"), 0.6, delta=0.02)

    def test_empty_and_full(self):
        self.assertEqual(fill_ratio(make_bar(100, 10, 0.0, (220, 40, 40)), "red"), 0.0)
        self.assertEqual(fill_ratio(make_bar(100, 10, 1.0, (220, 40, 40)), "red"), 1.0)

    def test_blue(self):
        img = make_bar(80, 8, 0.25, (40, 90, 230))
        self.assertAlmostEqual(fill_ratio(img, "blue"), 0.25, delta=0.03)

    def test_colors_not_confused(self):
        # 蓝色条不应被当成红色读数
        img = make_bar(100, 10, 0.8, (40, 90, 230))
        self.assertLess(fill_ratio(img, "red"), 0.05)

    def test_gray_not_counted(self):
        img = Image.new("RGB", (100, 10), (60, 60, 60))
        self.assertEqual(fill_ratio(img, "red"), 0.0)

    def test_empty_image(self):
        self.assertEqual(fill_ratio(Image.new("RGB", (0, 10)), "red"), 0.0)

    def test_bad_color(self):
        with self.assertRaises(ValueError):
            fill_ratio(make_bar(10, 10, 0.5, (220, 40, 40)), "green")


if __name__ == "__main__":
    unittest.main()
