"""Leitura e validacao do config.json com mensagens de erro claras."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse


class ConfigError(Exception):
    """Erro de configuracao com mensagem amigavel ao usuario."""


@dataclass
class CameraConfig:
    name: str
    rtsp_url: str
    onvif_url: str = ""
    username: str = ""
    password: str = ""
    ptz: bool = False


@dataclass
class MotionConfig:
    sensitivity: int = 50
    min_area: int = 800
    blur: int = 5
    cooldown_seconds: float = 3.0


@dataclass
class AppConfig:
    cameras: list[CameraConfig] = field(default_factory=list)
    motion: MotionConfig = field(default_factory=MotionConfig)
    display_fps: int = 15
    ptz_step: float = 0.05
    reconnect_seconds: float = 5.0


def _require(data: dict, key: str, kind: type, where: str):
    if key not in data:
        raise ConfigError(f"Campo obrigatorio ausente em {where}: '{key}'.")
    value = data[key]
    if not isinstance(value, kind):
        raise ConfigError(
            f"Campo '{key}' em {where} deve ser {kind.__name__}, veio {type(value).__name__}."
        )
    return value


def load_config(path: str | Path) -> AppConfig:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Arquivo de configuracao nao encontrado: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"config.json invalido: erro de JSON na linha {exc.lineno} ({exc.msg})."
        ) from exc

    if not isinstance(raw, dict):
        raise ConfigError("config.json deve conter um objeto JSON no topo.")

    cams_raw = _require(raw, "cameras", list, "config.json")
    if not cams_raw:
        raise ConfigError("A lista 'cameras' esta vazia: configure pelo menos uma camera.")

    cameras: list[CameraConfig] = []
    for i, cam in enumerate(cams_raw):
        where = f"cameras[{i}]"
        if not isinstance(cam, dict):
            raise ConfigError(f"{where} deve ser um objeto JSON.")
        name = _require(cam, "name", str, where)
        rtsp = _require(cam, "rtsp_url", str, where)
        if urlparse(rtsp).scheme != "rtsp":
            raise ConfigError(f"'rtsp_url' de {where} deve comecar com rtsp:// (veio: {rtsp}).")
        onvif = cam.get("onvif_url", "")
        ptz = bool(cam.get("ptz", False))
        if ptz and not onvif:
            raise ConfigError(f"{where}: 'ptz' e true mas falta 'onvif_url'.")
        if onvif and urlparse(onvif).scheme not in ("http", "https"):
            raise ConfigError(f"'onvif_url' de {where} deve comecar com http:// ou https://.")
        cameras.append(
            CameraConfig(
                name=name,
                rtsp_url=rtsp,
                onvif_url=onvif,
                username=str(cam.get("username", "")),
                password=str(cam.get("password", "")),
                ptz=ptz,
            )
        )

    motion_raw = raw.get("motion", {})
    if not isinstance(motion_raw, dict):
        raise ConfigError("'motion' deve ser um objeto JSON.")
    motion = MotionConfig(
        sensitivity=int(motion_raw.get("sensitivity", 50)),
        min_area=int(motion_raw.get("min_area", 800)),
        blur=int(motion_raw.get("blur", 5)),
        cooldown_seconds=float(motion_raw.get("cooldown_seconds", 3.0)),
    )
    if not 1 <= motion.sensitivity <= 100:
        raise ConfigError("'motion.sensitivity' deve estar entre 1 e 100.")
    if motion.min_area < 1:
        raise ConfigError("'motion.min_area' deve ser maior que 0.")

    display_fps = int(raw.get("display_fps", 15))
    if not 1 <= display_fps <= 30:
        raise ConfigError("'display_fps' deve estar entre 1 e 30.")

    return AppConfig(
        cameras=cameras,
        motion=motion,
        display_fps=display_fps,
        ptz_step=float(raw.get("ptz_step", 0.05)),
        reconnect_seconds=float(raw.get("reconnect_seconds", 5.0)),
    )
