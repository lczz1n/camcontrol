"""Testes de validacao do config.json (RF-09)."""
import json
import tempfile
import unittest
from pathlib import Path

from camcontrol.config import ConfigError, load_config

VALID = {
    "cameras": [
        {
            "name": "Cam",
            "rtsp_url": "rtsp://user:pass@192.168.1.10:8554/profile0",
            "onvif_url": "http://192.168.1.10:6688/onvif/device_service",
            "username": "admin",
            "password": "admin123456",
            "ptz": True,
        }
    ],
    "motion": {"sensitivity": 50, "min_area": 800},
    "display_fps": 15,
    "ptz_step": 0.05,
    "reconnect_seconds": 5,
}


class ConfigTest(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return load_config(path)

    def test_valid_config_loads(self):
        cfg = self.load(VALID)
        self.assertEqual(len(cfg.cameras), 1)
        self.assertEqual(cfg.cameras[0].name, "Cam")
        self.assertTrue(cfg.cameras[0].ptz)
        self.assertEqual(cfg.display_fps, 15)

    def test_missing_file(self):
        with self.assertRaises(ConfigError):
            load_config(Path("nao_existe_config.json"))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{ isso nao e json", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)

    def test_empty_cameras(self):
        data = dict(VALID, cameras=[])
        with self.assertRaises(ConfigError):
            self.load(data)

    def test_bad_rtsp_scheme(self):
        data = json.loads(json.dumps(VALID))
        data["cameras"][0]["rtsp_url"] = "http://192.168.1.10/video"
        with self.assertRaises(ConfigError):
            self.load(data)

    def test_ptz_without_onvif_url(self):
        data = json.loads(json.dumps(VALID))
        data["cameras"][0]["onvif_url"] = ""
        with self.assertRaises(ConfigError):
            self.load(data)

    def test_sensitivity_out_of_range(self):
        data = json.loads(json.dumps(VALID))
        data["motion"]["sensitivity"] = 150
        with self.assertRaises(ConfigError):
            self.load(data)

    def test_missing_required_field(self):
        data = json.loads(json.dumps(VALID))
        del data["cameras"][0]["name"]
        with self.assertRaises(ConfigError):
            self.load(data)


if __name__ == "__main__":
    unittest.main()
