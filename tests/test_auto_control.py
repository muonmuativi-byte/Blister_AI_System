import unittest
from unittest.mock import patch, MagicMock
from backend.auto_control import auto_start, auto_stop, reset_track, pulse_m_bit
from database.auth import Session
from uuid import uuid4


class TestAutoControl(unittest.TestCase):
    def setUp(self):
        self.mock_session = Session(
            id=str(uuid4()),
            user_id=str(uuid4()),
            username="nguyenvanhieu",
            role="MANAGER",
            expires_at=None
        )

    def tearDown(self):
        from pathlib import Path
        req = Path(".runtime/vision_standalone/reset_track.request")
        if req.is_file():
            req.unlink(missing_ok=True)

    def test_pulse_m_bit_frame_encoding(self):
        with patch("socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            # Mock successful MC 3E response with end_code = 0
            mock_sock.recvfrom.return_value = (bytes.fromhex("d0 00 00 ff ff 03 00 02 00 00 00"), ("192.168.0.10", 5040))

            result = pulse_m_bit(500)
            self.assertTrue(result)
            self.assertTrue(mock_sock.sendto.called)
            sent_frame = mock_sock.sendto.call_args[0][0]
            # Verify 3E header
            self.assertEqual(sent_frame[:7], bytes.fromhex("50 00 00 ff ff 03 00"))
            # Verify write bit command 01 14 01 00
            self.assertIn(bytes.fromhex("01 14 01 00"), sent_frame)
            # Verify M device code 0x90
            self.assertIn(b"\x90\x01\x00\x10", sent_frame)

    def test_pulse_m_bit_error_handling(self):
        with patch("socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.sendto.side_effect = TimeoutError("PLC connection timed out")

            with self.assertRaises(TimeoutError):
                pulse_m_bit(500, timeout=0.1)

    def test_auto_start_endpoint_success(self):
        with patch("backend.auto_control.pulse_m_bit", return_value=True):
            res = auto_start(self.mock_session)
            self.assertEqual(res["status"], "SUCCESS")
            self.assertEqual(res["action"], "START")
            self.assertEqual(res["device"], "M500")

    def test_auto_stop_endpoint_success(self):
        with patch("backend.auto_control.pulse_m_bit", return_value=True):
            res = auto_stop(self.mock_session)
            self.assertEqual(res["status"], "SUCCESS")
            self.assertEqual(res["action"], "STOP")
            self.assertEqual(res["device"], "M502")

    def test_reset_track_endpoint_success(self):
        res = reset_track(self.mock_session)
        self.assertEqual(res["status"], "SUCCESS")
        self.assertEqual(res["action"], "RESET_TRACK")
        self.assertIn("T00001", res["detail"])

    def test_auto_start_endpoint_plc_unreachable(self):
        with patch("backend.auto_control.pulse_m_bit", side_effect=RuntimeError("PLC Timeout")):
            res = auto_start(self.mock_session)
            self.assertEqual(res["status"], "WARNING")
            self.assertIn("Không thể gửi lệnh", res["detail"])

    def test_get_daemon_status_endpoint(self):
        from backend.auto_control import get_daemon_status
        data = get_daemon_status()
        self.assertIn("status", data)
        self.assertIn("running", data)
        self.assertIn("speed_mm_min", data)
        self.assertIn("adaptive_lead_times", data)
        self.assertIn("HOME", data["adaptive_lead_times"])
        self.assertIn("stats", data)

    def test_read_plc_live_state_connected(self):
        from backend.auto_control import read_plc_live_state
        with patch("socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            # D200 = 10, M505 = 1
            mock_sock.recvfrom.side_effect = [
                (bytes.fromhex("d0 00 00 ff ff 03 00 04 00 00 00 0a 00"), ("192.168.0.10", 5040)),
                (bytes.fromhex("d0 00 00 ff ff 03 00 03 00 00 00 10"), ("192.168.0.10", 5040))
            ]
            st = read_plc_live_state(timeout=0.1)
            self.assertTrue(st["connected"])
            self.assertEqual(st["d200"], 10)
            self.assertEqual(st["m505"], 1)
            self.assertTrue(st["is_running"])

    def test_read_plc_live_state_unreachable(self):
        from backend.auto_control import read_plc_live_state
        with patch("socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.sendto.side_effect = TimeoutError("Timed out")
            st = read_plc_live_state(timeout=0.1)
            self.assertFalse(st["connected"])
            self.assertFalse(st["is_running"])
            self.assertIn("Timed out", st.get("error", ""))


    def test_daemon_status_includes_latest_pockets(self):
        from backend.auto_control import get_daemon_status
        with patch("backend.auto_control.read_plc_live_state") as mock_read:
            mock_read.return_value = {"connected": True, "d200": 10, "m505": 1, "is_running": True}
            st = get_daemon_status()
            self.assertIn("latest_pockets", st)
            self.assertIn("pocket_ok", st["latest_pockets"])
            self.assertIn("pocket_empty", st["latest_pockets"])
            self.assertIn("pocket_wrong", st["latest_pockets"])


if __name__ == "__main__":
    unittest.main()
