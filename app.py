"""Entrada do CamControl."""
import os

# Precisa vir antes de qualquer import que carregue o cv2/ffmpeg.
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp|timeout;5000000")

import shutil  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from camcontrol.config import ConfigError, load_config  # noqa: E402
from camcontrol.paths import bundle_dir, data_dir  # noqa: E402
from camcontrol.ui_main import MainWindow  # noqa: E402


def _ensure_config() -> Path:
    """No app instalado, copia a config padrao para %APPDATA% no primeiro uso."""
    config_path = data_dir() / "config.json"
    if not config_path.exists():
        default = bundle_dir() / "default_config.json"
        if default.exists():
            shutil.copyfile(default, config_path)
    return config_path


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("CamControl")

    config_path = _ensure_config()
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        QMessageBox.critical(
            None,
            "CamControl - configuracao",
            f"{exc}\n\nArquivo: {config_path}",
        )
        return 1

    window = MainWindow(config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
