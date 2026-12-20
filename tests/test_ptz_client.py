"""Testes do cliente ONVIF PTZ (sem rede)."""
import unittest
from unittest import mock

from camcontrol import ptz_client
from camcontrol.ptz_client import (
    PtzClient,
    PtzError,
    build_continuous_move_body,
    build_home_body,
    build_relative_move_body,
    build_stop_body,
    envelope,
    parse_capabilities,
    parse_first_profile_token,
)


class SoapBuilderTest(unittest.TestCase):
    def test_envelope_has_namespaces(self):
        xml = envelope("<tptz:GetNodes/>")
        self.assertIn("http://www.w3.org/2003/05/soap-envelope", xml)
        self.assertIn("http://www.onvif.org/ver20/ptz/wsdl", xml)
        self.assertIn("<tptz:GetNodes/>", xml)

    def test_relative_move_body_values(self):
        body = build_relative_move_body("PROFILE_000", 0.05, -0.05, 0.1)
        self.assertIn("<tptz:ProfileToken>PROFILE_000</tptz:ProfileToken>", body)
        self.assertIn('x="0.0500"', body)
        self.assertIn('y="-0.0500"', body)
        self.assertIn('x="0.1000"', body)

    def test_continuous_move_body_values(self):
        body = build_continuous_move_body("P1", 0.2, 0.0, 0.0)
        self.assertIn("ContinuousMove", body)
        self.assertIn('x="0.2000"', body)

    def test_stop_and_home_bodies(self):
        self.assertIn("<tptz:PanTilt>true</tptz:PanTilt>", build_stop_body("P1"))
        self.assertIn("GotoHomePosition", build_home_body("P1"))

    def test_parse_capabilities_prefers_exact_media_over_media2(self):
        xml = (
            "<tds:Capabilities>"
            "<tt:Media2><tt:XAddr>http://cam/media2</tt:XAddr></tt:Media2>"
            "<tt:Media><tt:XAddr>http://cam/media</tt:XAddr></tt:Media>"
            "<tt:PTZ><tt:XAddr>http://cam/ptz</tt:XAddr></tt:PTZ>"
            "</tds:Capabilities>"
        )
        ptz, media = parse_capabilities(xml)
        self.assertEqual(ptz, "http://cam/ptz")
        self.assertEqual(media, "http://cam/media")

    def test_parse_capabilities_without_ptz(self):
        xml = "<tt:Media><tt:XAddr>http://cam/media</tt:XAddr></tt:Media>"
        ptz, media = parse_capabilities(xml)
        self.assertIsNone(ptz)
        self.assertEqual(media, "http://cam/media")

    def test_parse_first_profile_token(self):
        xml = '<trt:Profiles token="PROFILE_000"><trt:Name>main</trt:Name></trt:Profiles>'
        self.assertEqual(parse_first_profile_token(xml), "PROFILE_000")
        self.assertIsNone(parse_first_profile_token("<trt:Profiles/>"))


class PerformTest(unittest.TestCase):
    def make_client(self):
        return PtzClient("http://cam/onvif/device_service", "admin", "admin123456", step=0.1)

    def test_direction_mapping(self):
        client = self.make_client()
        calls = []
        client._move_with_fallback = lambda x, y, zoom=0.0: calls.append((round(x, 2), round(y, 2), zoom))
        client.perform("up")
        client.perform("left")
        client.perform("right")
        client.perform("down")
        self.assertEqual(calls, [(0.0, 0.1, 0), (-0.1, 0.0, 0), (0.1, 0.0, 0), (0.0, -0.1, 0)])

    def test_zoom_mapping(self):
        client = self.make_client()
        calls = []
        client._move_with_fallback = lambda x, y, zoom=0.0: calls.append((x, y, zoom))
        client.perform("zoom_in")
        client.perform("zoom_out")
        self.assertEqual(calls, [(0.0, 0.0, 0.1), (0.0, 0.0, -0.1)])

    def test_home_and_stop(self):
        client = self.make_client()
        client.goto_home = mock.Mock()
        client.stop = mock.Mock()
        client.perform("home")
        client.perform("stop")
        client.goto_home.assert_called_once()
        client.stop.assert_called_once()

    def test_unknown_action_raises(self):
        with self.assertRaises(PtzError):
            self.make_client().perform("banana")

    def test_fallback_uses_continuous_and_always_stops(self):
        client = self.make_client()
        with mock.patch.object(client, "relative_move", side_effect=PtzError("nope")), \
             mock.patch.object(client, "continuous_move") as continuous, \
             mock.patch.object(client, "stop") as stop, \
             mock.patch.object(ptz_client.time, "sleep"):
            client._move_with_fallback(0.1, 0.0)
        continuous.assert_called_once_with(0.2, 0.0, 0.0)
        stop.assert_called_once()

    def test_fallback_stops_even_if_continuous_fails(self):
        client = self.make_client()
        with mock.patch.object(client, "relative_move", side_effect=PtzError("a")), \
             mock.patch.object(client, "continuous_move", side_effect=PtzError("b")), \
             mock.patch.object(client, "stop") as stop, \
             mock.patch.object(ptz_client.time, "sleep"):
            with self.assertRaises(PtzError):
                client._move_with_fallback(0.1, 0.0)
        stop.assert_called_once()

    def test_relative_move_success_does_not_stop(self):
        client = self.make_client()
        with mock.patch.object(client, "relative_move") as relative, \
             mock.patch.object(client, "stop") as stop:
            client._move_with_fallback(0.1, 0.0)
        relative.assert_called_once_with(0.1, 0.0, 0.0)
        stop.assert_not_called()


if __name__ == "__main__":
    unittest.main()
