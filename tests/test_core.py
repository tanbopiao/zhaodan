"""照胆算子行为测试。"""

import unittest
from zhaodan.core import ZhaodanMirror, ZhaodanError


def solid_frame(value: float, size: int = 64):
    return [[value] * size for _ in range(size)]


class TestZhaodan(unittest.TestCase):
    def setUp(self):
        self.mirror = ZhaodanMirror()
        self.mirror.set_baseline(solid_frame(128))

    def test_identical_frame_scores_zero(self):
        result = self.mirror.compare(solid_frame(128))
        self.assertEqual(result["score"], 0.0)
        self.assertFalse(result["anomalous"])

    def test_contrast_frame_flags(self):
        result = self.mirror.compare(solid_frame(0), threshold=10.0)
        self.assertEqual(result["score"], 100.0)
        self.assertTrue(result["anomalous"])

    def test_no_baseline_rejected(self):
        fresh = ZhaodanMirror()
        with self.assertRaises(ZhaodanError):
            fresh.compare(solid_frame(128))

    def test_empty_frame_rejected(self):
        with self.assertRaises(ZhaodanError):
            self.mirror.signature([])

    def test_ragged_frame_rejected(self):
        with self.assertRaises(ZhaodanError):
            self.mirror.signature([[1, 2], [3]])


if __name__ == "__main__":
    unittest.main()
