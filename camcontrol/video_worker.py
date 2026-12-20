"""Thread de captura RTSP com deteccao de movimento e gravacao de clipes."""
from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from .config import CameraConfig, MotionConfig
from .motion import MotionDetector

MAX_CLIP_SECONDS = 30.0


def _safe(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in name)


class VideoWorker(QThread):
    """Captura uma camera, detecta movimento, grava clipe e emite frames para a UI."""

    frame_ready = Signal(str, QImage)
    status_changed = Signal(str, str)
    motion_started = Signal(str, str)
    motion_ended = Signal(str)

    def __init__(
        self,
        camera: CameraConfig,
        motion: MotionConfig,
        recordings_dir: str | Path,
        display_fps: int = 15,
        reconnect_seconds: float = 5.0,
        parent=None,
    ):
        super().__init__(parent)
        self.camera = camera
        self.motion_cfg = motion
        self.recordings_dir = Path(recordings_dir)
        self.display_fps = display_fps
        self.reconnect_seconds = reconnect_seconds
        self._running = True
        self._detector = MotionDetector(motion.sensitivity, motion.min_area, motion.blur)
        self._last_motion = 0.0
        self._motion_active = False
        self._writer: cv2.VideoWriter | None = None
        self._clip_path = ""
        self._clip_started = 0.0
        self._last_emit = 0.0

    def stop(self) -> None:
        self._running = False

    # -- loop principal ---------------------------------------------------
    def run(self) -> None:
        cap: cv2.VideoCapture | None = None
        while self._running:
            if cap is None:
                self.status_changed.emit(self.camera.name, "conectando")
                cap = cv2.VideoCapture(self.camera.rtsp_url, cv2.CAP_FFMPEG)
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except Exception:
                    pass
                if not cap.isOpened():
                    cap.release()
                    cap = None
                    self.status_changed.emit(self.camera.name, "offline")
                    self._reset_motion()
                    self._sleep(self.reconnect_seconds)
                    continue
                self._detector.reset()
                self.status_changed.emit(self.camera.name, "online")

            ok, frame = cap.read()
            if not ok or frame is None:
                cap.release()
                cap = None
                self.status_changed.emit(self.camera.name, "reconectando")
                self._reset_motion()
                self._sleep(2.0)
                continue
            self._process(frame)

        if cap is not None:
            cap.release()
        self._reset_motion()

    def _sleep(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while self._running and time.monotonic() < end:
            time.sleep(0.2)

    # -- processamento ----------------------------------------------------
    def _process(self, frame) -> None:
        motion, boxes = self._detector.update(frame)
        for x, y, w, h in boxes:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        now = time.monotonic()
        if motion:
            self._last_motion = now
            if not self._motion_active:
                self._motion_active = True
                self._start_clip(frame)
                self.motion_started.emit(self.camera.name, self._clip_path)
            if self._writer is not None:
                self._writer.write(frame)
                if now - self._clip_started > MAX_CLIP_SECONDS:
                    self._finalize_clip()
        elif self._motion_active and now - self._last_motion > self.motion_cfg.cooldown_seconds:
            self._motion_active = False
            self._finalize_clip()
            self.motion_ended.emit(self.camera.name)

        if now - self._last_emit >= 1.0 / self.display_fps:
            self._last_emit = now
            self._emit_frame(frame)

    def _emit_frame(self, frame) -> None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, _ = rgb.shape
        image = QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
        self.frame_ready.emit(self.camera.name, image)

    # -- gravacao ---------------------------------------------------------
    def _start_clip(self, frame) -> None:
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        name = f"{_safe(self.camera.name)}_{datetime.now():%Y-%m-%d_%H-%M-%S}.mp4"
        path = self.recordings_dir / name
        h, w = frame.shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(path), fourcc, float(self.display_fps), (w, h))
        if writer.isOpened():
            self._writer = writer
            self._clip_path = str(path)
            self._clip_started = time.monotonic()
        else:
            writer.release()
            self._writer = None
            self._clip_path = ""

    def _finalize_clip(self) -> None:
        if self._writer is not None:
            self._writer.release()
            self._writer = None

    def _reset_motion(self) -> None:
        """Encerra o clipe e o estado de movimento (ex.: queda do stream)."""
        self._finalize_clip()
        if self._motion_active:
            self._motion_active = False
            self.motion_ended.emit(self.camera.name)
