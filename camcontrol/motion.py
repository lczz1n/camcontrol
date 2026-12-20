"""Deteccao de movimento simples por diferenca de frames."""
from __future__ import annotations

import cv2
import numpy as np


class MotionDetector:
    """Compara o frame atual com o anterior e devolve caixas de movimento."""

    def __init__(self, sensitivity: int = 50, min_area: int = 800, blur: int = 5):
        self.sensitivity = sensitivity
        self.min_area = min_area
        self.blur = blur if blur % 2 == 1 else blur + 1
        self._prev: np.ndarray | None = None

    @property
    def threshold(self) -> int:
        """Sensibilidade 1..100 -> limiar de diferenca 60..1 (maior sensibilidade, menor limiar)."""
        return max(1, int(round(61 - self.sensitivity * 0.6)))

    def update(self, frame_bgr: np.ndarray) -> tuple[bool, list[tuple[int, int, int, int]]]:
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (self.blur, self.blur), 0)

        if self._prev is None:
            self._prev = gray
            return False, []

        diff = cv2.absdiff(self._prev, gray)
        self._prev = gray

        _, mask = cv2.threshold(diff, self.threshold, 255, cv2.THRESH_BINARY)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = [
            cv2.boundingRect(c)
            for c in contours
            if cv2.contourArea(c) >= self.min_area
        ]
        return bool(boxes), boxes

    def reset(self) -> None:
        self._prev = None
