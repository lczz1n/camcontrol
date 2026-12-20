"""Onde ficam config e dados, rodando do codigo ou instalado."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "CamControl"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def data_dir() -> Path:
    """Pasta gravavel: %APPDATA%\\CamControl no app instalado, codigo/ no modo fonte."""
    if is_frozen():
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        path = base / APP_NAME
    else:
        path = Path(__file__).resolve().parents[1]
    path.mkdir(parents=True, exist_ok=True)
    return path


def bundle_dir() -> Path:
    """Pasta de recursos embutidos (PyInstaller _MEIPASS ou raiz do codigo)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[1]
