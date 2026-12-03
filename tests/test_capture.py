import unittest

from PIL import Image

from bot.perception import capture


class TestCapture(unittest.TestCase):
    def test_capture_rect_returns_rgb_image(self):
        img = capture.capture_rect(0, 0, 100, 60)
        self.assertIsInstance(img, Image.Image)
        self.assertEqual(img.mode, "RGB")
        self.assertEqual(img.size, (100, 60))

    def test_capture_out_of_bounds_does_not_crash(self):
        img = capture.capture_rect(-10, -10, 64, 64)
        self.assertEqual(img.size, (64, 64))

    def test_capture_zero_size(self):
        img = capture.capture_rect(0, 0, 0, 0)
        self.assertEqual(img.size, (0, 0))

    def test_find_foreground_window(self):
        info = capture.find_window("")
        if info is None:
            self.skipTest("this session has no foreground window")
        self.assertIsInstance(info.title, str)
        self.assertGreater(info.width, 0)
        self.assertGreater(info.height, 0)

    def test_window_info_by_title_not_found(self):
        self.assertIsNone(capture.find_window("__no_such_window_title__"))


if __name__ == "__main__":
    unittest.main()
