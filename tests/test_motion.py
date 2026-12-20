"""Testes do detector de movimento."""
import unittest

import numpy as np

from camcontrol.motion import MotionDetector


class MotionDetectorTest(unittest.TestCase):
    def test_first_frame_has_no_motion(self):
        detector = MotionDetector()
        frame = np.zeros((120, 160, 3), np.uint8)
        self.assertEqual(detector.update(frame), (False, []))

    def test_static_scene_has_no_motion(self):
        detector = MotionDetector()
        frame = np.full((120, 160, 3), 100, np.uint8)
        detector.update(frame)
        motion, boxes = detector.update(frame.copy())
        self.assertFalse(motion)
        self.assertEqual(boxes, [])

    def test_moving_square_is_detected_near_its_position(self):
        detector = MotionDetector(sensitivity=80, min_area=50)
        first = np.zeros((120, 160, 3), np.uint8)
        detector.update(first)
        second = first.copy()
        second[40:80, 50:90] = 255
        motion, boxes = detector.update(second)
        self.assertTrue(motion)
        self.assertGreaterEqual(len(boxes), 1)
        x, y, w, h = max(boxes, key=lambda b: b[2] * b[3])
        self.assertLessEqual(abs(x - 50), 20)
        self.assertLessEqual(abs(y - 40), 20)

    def test_small_noise_is_ignored_by_min_area(self):
        detector = MotionDetector(sensitivity=90, min_area=5000)
        first = np.zeros((120, 160, 3), np.uint8)
        detector.update(first)
        second = first.copy()
        second[60:62, 60:62] = 255
        motion, boxes = detector.update(second)
        self.assertFalse(motion)
        self.assertEqual(boxes, [])

    def test_higher_sensitivity_means_lower_threshold(self):
        low = MotionDetector(sensitivity=10)
        high = MotionDetector(sensitivity=90)
        self.assertGreater(low.threshold, high.threshold)

    def test_reset_forgets_previous_frame(self):
        detector = MotionDetector()
        detector.update(np.full((120, 160, 3), 50, np.uint8))
        detector.reset()
        motion, _ = detector.update(np.full((120, 160, 3), 200, np.uint8))
        self.assertFalse(motion)


if __name__ == "__main__":
    unittest.main()
