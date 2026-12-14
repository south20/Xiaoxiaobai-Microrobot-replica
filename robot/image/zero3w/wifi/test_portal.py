import subprocess
import unittest
from unittest.mock import patch, Mock
import portal as p


class TestPortal(unittest.TestCase):
    def test_inputs(self):
        body = b'token=t&ssid=A%26B&password=1234567%20'
        self.assertEqual(p.parse(body, "t"), dict(ssid="A&B", password="1234567 ", hidden=False, sae=False))
        for bad in [body+b"&ssid=x", body[:-3], body.replace(b"token=t", b"token=x")]:
            self.assertRaises(ValueError, p.parse, bad, "t")

    def test_persistence(self):
        for address in (False, True):
            con = Mock()
            with patch.object(p, "temporary", return_value=con), patch.object(p, "activate") as up, \
                 patch.object(p, "active", side_effect=lambda dev: up.call_args.args[1]["connection"]["uuid"]), \
                 patch.object(p, "has_ipv4", return_value=address):
                self.assertEqual(p.join("wlan0", dict(ssid="test", password="12345678")), address)
                self.assertEqual(con.Update.called, address)
                self.assertEqual(con.Delete.called, not address)

    def test_retry(self):
        now = [0]
        def sleep(seconds):
            now[0] += seconds
        with patch.object(p.signal, "signal"), patch.object(p, "cli"), \
             patch.object(p, "wifi_device", return_value="wlan0"), patch.object(p, "online", return_value=False), \
             patch.object(p.time, "monotonic", lambda: now[0]), patch.object(p.time, "sleep", sleep), \
             patch.object(p, "scan", return_value=[]), patch.object(p, "offer", side_effect=[{}, StopIteration]) as offer, \
             patch.object(p, "join", side_effect=subprocess.CalledProcessError(4, "nmcli")):
            self.assertRaises(StopIteration, p.main)
            self.assertEqual([call.args[2] for call in offer.call_args_list], [False, True])


if __name__ == "__main__":
    unittest.main()
