"""Janela principal: dois paineis de camera, PTZ em thread pool e log de eventos."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QRunnable, QThreadPool, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QMessageBox, QWidget

from .camera_panel import CameraPanel
from .config import AppConfig
from .event_log import EventLog
from .paths import data_dir
from .ptz_client import PtzClient, PtzError
from .video_worker import VideoWorker

DATA_DIR = data_dir()
RECORDINGS_DIR = DATA_DIR / "recordings"
EVENTS_CSV = DATA_DIR / "events.csv"

STATUS_LABELS = {
    "conectando": "Conectando...",
    "online": "Ao vivo",
    "offline": "Offline - tentando de novo...",
    "reconectando": "Reconectando...",
}


class PtzTask(QRunnable):
    def __init__(self, client: PtzClient, action: str):
        super().__init__()
        self.client = client
        self.action = action

    def run(self) -> None:
        try:
            self.client.perform(self.action)
        except PtzError as exc:
            print(f"[PTZ] {exc}")


class MainWindow(QMainWindow):
    def __init__(self, config: AppConfig):
        super().__init__()
        self.setWindowTitle("CamControl")
        self.resize(1280, 720)
        self.config = config
        self.pool = QThreadPool.globalInstance()
        self.event_log = EventLog(EVENTS_CSV, RECORDINGS_DIR)
        self.event_log.cleanup_old_recordings()

        self.panels: dict[str, CameraPanel] = {}
        self.clients: dict[str, PtzClient] = {}

        central = QWidget()
        layout = QHBoxLayout(central)
        for camera in config.cameras:
            panel = CameraPanel(camera)
            panel.ptz_requested.connect(self.on_ptz_requested)
            layout.addWidget(panel)
            self.panels[camera.name] = panel
            if camera.ptz and camera.onvif_url:
                self.clients[camera.name] = PtzClient(
                    camera.onvif_url,
                    camera.username,
                    camera.password,
                    step=config.ptz_step,
                )
        self.setCentralWidget(central)

        self._build_menu()

        self.workers: list[VideoWorker] = []
        for camera in config.cameras:
            worker = VideoWorker(
                camera,
                config.motion,
                RECORDINGS_DIR,
                display_fps=config.display_fps,
                reconnect_seconds=config.reconnect_seconds,
            )
            worker.frame_ready.connect(self.on_frame_ready)
            worker.status_changed.connect(self.on_status_changed)
            worker.motion_started.connect(self.on_motion_started)
            worker.motion_ended.connect(self.on_motion_ended)
            self.workers.append(worker)
            worker.start()

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("Arquivos")
        for label, path in (
            ("Abrir config.json", DATA_DIR / "config.json"),
            ("Abrir events.csv", EVENTS_CSV),
            ("Abrir pasta de gravações", RECORDINGS_DIR),
        ):
            action = QAction(label, self)
            action.triggered.connect(lambda _=False, p=path: self._open_path(p))
            menu.addAction(action)

    def _open_path(self, path: Path) -> None:
        if path.exists():
            os.startfile(str(path))  # type: ignore[attr-defined]  # so Windows
        else:
            QMessageBox.information(self, "CamControl", f"Ainda não existe:\n{path}")

    @Slot(str, object)
    def on_frame_ready(self, name: str, image) -> None:
        panel = self.panels.get(name)
        if panel is not None:
            panel.set_frame(image)

    @Slot(str, str)
    def on_status_changed(self, name: str, state: str) -> None:
        panel = self.panels.get(name)
        if panel is None:
            return
        label = STATUS_LABELS.get(state, state)
        if state in ("offline", "reconectando"):
            label = f"{label} ({datetime.now():%H:%M:%S})"
        panel.set_status(label)

    @Slot(str, str)
    def on_motion_started(self, name: str, clip: str) -> None:
        self.event_log.add_event(name, clip)
        panel = self.panels.get(name)
        if panel is not None:
            suffix = "clipe gravado" if clip else "sem clipe"
            panel.set_status(f"Movimento detectado ({suffix})!")

    @Slot(str)
    def on_motion_ended(self, name: str) -> None:
        panel = self.panels.get(name)
        if panel is not None:
            panel.set_status("Ao vivo")

    @Slot(str, str)
    def on_ptz_requested(self, name: str, action: str) -> None:
        client = self.clients.get(name)
        if client is not None:
            self.pool.start(PtzTask(client, action))

    def closeEvent(self, event) -> None:  # noqa: N802 (API do Qt)
        for worker in self.workers:
            worker.stop()
        for worker in self.workers:
            worker.wait(6000)
        super().closeEvent(event)
