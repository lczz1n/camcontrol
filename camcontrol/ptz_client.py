"""Cliente ONVIF PTZ minimo usando apenas a stdlib (SOAP 1.2 + Digest)."""
from __future__ import annotations

import re
import time
import urllib.request

PTZ_NS = "http://www.onvif.org/ver20/ptz/wsdl"
TT_NS = "http://www.onvif.org/ver10/schema"
TDS_NS = "http://www.onvif.org/ver10/device/wsdl"
TRT_NS = "http://www.onvif.org/ver10/media/wsdl"

MOVES = {
    "up": (0.0, 1.0),
    "down": (0.0, -1.0),
    "left": (-1.0, 0.0),
    "right": (1.0, 0.0),
}


class PtzError(Exception):
    """Falha ao falar com o servico PTZ da camera."""


def envelope(body: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"'
        f' xmlns:tptz="{PTZ_NS}" xmlns:tt="{TT_NS}"'
        f' xmlns:tds="{TDS_NS}" xmlns:trt="{TRT_NS}">'
        f"<soap:Body>{body}</soap:Body></soap:Envelope>"
    )


def build_relative_move_body(profile_token: str, x: float, y: float, zoom: float = 0.0) -> str:
    return (
        "<tptz:RelativeMove>"
        f"<tptz:ProfileToken>{profile_token}</tptz:ProfileToken>"
        "<tptz:Translation>"
        f'<tt:PanTilt x="{x:.4f}" y="{y:.4f}"/>'
        f'<tt:Zoom x="{zoom:.4f}"/>'
        "</tptz:Translation>"
        "</tptz:RelativeMove>"
    )


def build_continuous_move_body(profile_token: str, x: float, y: float, zoom: float = 0.0) -> str:
    return (
        "<tptz:ContinuousMove>"
        f"<tptz:ProfileToken>{profile_token}</tptz:ProfileToken>"
        "<tptz:Velocity>"
        f'<tt:PanTilt x="{x:.4f}" y="{y:.4f}"/>'
        f'<tt:Zoom x="{zoom:.4f}"/>'
        "</tptz:Velocity>"
        "</tptz:ContinuousMove>"
    )


def build_stop_body(profile_token: str) -> str:
    return (
        "<tptz:Stop>"
        f"<tptz:ProfileToken>{profile_token}</tptz:ProfileToken>"
        "<tptz:PanTilt>true</tptz:PanTilt>"
        "<tptz:Zoom>true</tptz:Zoom>"
        "</tptz:Stop>"
    )


def build_home_body(profile_token: str) -> str:
    return (
        "<tptz:GotoHomePosition>"
        f"<tptz:ProfileToken>{profile_token}</tptz:ProfileToken>"
        "</tptz:GotoHomePosition>"
    )


def parse_capabilities(xml: str) -> tuple[str | None, str | None]:
    """Extrai (ptz_xaddr, media_xaddr) da resposta de GetCapabilities.

    Usa o nome exato do elemento para nao confundir Media com Media2.
    """
    ptz = re.search(r"<(?:\w+:)?PTZ>\s*<(?:\w+:)?XAddr>([^<]+)", xml)
    media = re.search(r"<(?:\w+:)?Media>\s*<(?:\w+:)?XAddr>([^<]+)", xml)
    return (ptz.group(1).strip() if ptz else None, media.group(1).strip() if media else None)


def parse_first_profile_token(xml: str) -> str | None:
    match = re.search(r'<(?:\w+:)?Profiles[^>]*token="([^"]+)"', xml)
    return match.group(1) if match else None


class PtzClient:
    """Fala ONVIF PTZ com uma camera. Direcoes: up/down/left/right/zoom_in/zoom_out/home/stop."""

    def __init__(self, onvif_url: str, username: str, password: str, step: float = 0.05, timeout: float = 5.0):
        self.onvif_url = onvif_url
        self.username = username
        self.password = password
        self.step = step
        self.timeout = timeout
        self._ptz_url: str | None = None
        self._media_url: str | None = None
        self._profile_token: str | None = None

    # -- transporte -------------------------------------------------------
    def _soap(self, url: str, body: str) -> str:
        mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        mgr.add_password(None, url, self.username, self.password)
        opener = urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(mgr))
        req = urllib.request.Request(
            url,
            data=envelope(body).encode("utf-8"),
            headers={"Content-Type": "application/soap+xml; charset=utf-8"},
        )
        try:
            with opener.open(req, timeout=self.timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:  # urllib levanta varios tipos
            raise PtzError(f"Falha ao falar com {url}: {exc}") from exc

    # -- descoberta -------------------------------------------------------
    def _ensure_capabilities(self) -> None:
        if self._ptz_url is not None:
            return
        xml = self._soap(
            self.onvif_url,
            "<tds:GetCapabilities><tds:Category>All</tds:Category></tds:GetCapabilities>",
        )
        ptz_url, media_url = parse_capabilities(xml)
        self._ptz_url = ptz_url or self.onvif_url
        self._media_url = media_url or self.onvif_url

    def _ensure_profile(self) -> None:
        if self._profile_token is not None:
            return
        self._ensure_capabilities()
        xml = self._soap(self._media_url, "<trt:GetProfiles/>")
        token = parse_first_profile_token(xml)
        if not token:
            raise PtzError("A camera nao informou nenhum profile de midia.")
        self._profile_token = token

    # -- comandos ---------------------------------------------------------
    def relative_move(self, x: float = 0.0, y: float = 0.0, zoom: float = 0.0) -> None:
        self._ensure_profile()
        self._soap(self._ptz_url, build_relative_move_body(self._profile_token, x, y, zoom))

    def continuous_move(self, x: float = 0.0, y: float = 0.0, zoom: float = 0.0) -> None:
        self._ensure_profile()
        self._soap(self._ptz_url, build_continuous_move_body(self._profile_token, x, y, zoom))

    def stop(self) -> None:
        self._ensure_profile()
        self._soap(self._ptz_url, build_stop_body(self._profile_token))

    def goto_home(self) -> None:
        self._ensure_profile()
        self._soap(self._ptz_url, build_home_body(self._profile_token))

    def perform(self, action: str) -> None:
        """Executa uma acao de passo curto, com fallback para movimento continuo."""
        if action in MOVES:
            mx, my = MOVES[action]
            self._move_with_fallback(mx * self.step, my * self.step)
        elif action in ("zoom_in", "zoom_out"):
            z = self.step if action == "zoom_in" else -self.step
            self._move_with_fallback(0.0, 0.0, z)
        elif action == "home":
            self.goto_home()
        elif action == "stop":
            self.stop()
        else:
            raise PtzError(f"Acao PTZ desconhecida: {action}")

    def _move_with_fallback(self, x: float, y: float, zoom: float = 0.0) -> None:
        try:
            self.relative_move(x, y, zoom)
            return
        except PtzError:
            pass
        try:
            self.continuous_move(x * 2, y * 2, zoom * 2)
            time.sleep(0.4)
        finally:
            # Mesmo se o movimento continuo falhar, tenta parar a camera.
            try:
                self.stop()
            except PtzError:
                pass
