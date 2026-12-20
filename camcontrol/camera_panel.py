"""Widget de uma camera: video, estado e setas PTZ."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import CameraConfig


class CameraPanel(QWidget):
    """Painel reutilizavel de uma camera (a UI deve suportar N paineis no futuro)."""

    ptz_requested = Signal(str, str)  # nome da camera, acao

    def __init__(self, camera: CameraConfig, parent=None):
        super().__init__(parent)
        self.camera = camera
        self._pixmap: QPixmap | None = None

        title = QLabel(camera.name)
        title.setStyleSheet("font-weight: bold; font-size: 14px;")

        self.video = QLabel("Conectando...")
        self.video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video.setMinimumSize(480, 270)
        self.video.setStyleSheet("background: #111; color: #ccc;")

        self.status = QLabel("...")
        self.status.setStyleSheet("color: #555;")

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.video, 1)
        layout.addWidget(self.status)
        layout.addLayout(self._build_ptz_grid())

        self.set_ptz_enabled(camera.ptz)

    def _build_ptz_grid(self) -> QGridLayout:
        grid = QGridLayout()
        grid.addWidget(self._button("+", "zoom_in", "Zoom +"), 0, 0)
        grid.addWidget(self._button("^", "up", "Cima"), 0, 1)
        grid.addWidget(self._button("-", "zoom_out", "Zoom -"), 0, 2)
        grid.addWidget(self._button("<", "left", "Esquerda"), 1, 0)
        grid.addWidget(self._button(".", "stop", "Parar"), 1, 1)
        grid.addWidget(self._button(">", "right", "Direita"), 1, 2)
        grid.addWidget(self._button("v", "down", "Baixo"), 2, 1)
        grid.addWidget(self._button("H", "home", "Posicao inicial"), 2, 2)
        return grid

    def _button(self, text: str, action: str, tip: str) -> QPushButton:
        button = QPushButton(text)
        button.setFixedSize(40, 32)
        button.setToolTip(tip)
        button.clicked.connect(lambda: self.ptz_requested.emit(self.camera.name, action))
        return button

    def set_ptz_enabled(self, enabled: bool) -> None:
        for button in self.findChildren(QPushButton):
            button.setEnabled(enabled)
            if not enabled:
                button.setToolTip("PTZ nao disponivel nesta camera")

    def set_frame(self, image) -> None:
        self._pixmap = QPixmap.fromImage(image)
        self._rescale()

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def _rescale(self) -> None:
        if self._pixmap is not None and not self._pixmap.isNull():
            self.video.setPixmap(
                self._pixmap.scaled(
                    self.video.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def resizeEvent(self, event) -> None:  # noqa: N802 (API do Qt)
        self._rescale()
        super().resizeEvent(event)
