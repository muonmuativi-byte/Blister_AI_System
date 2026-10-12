"""Reusable reader tests: TEST-NET targets and mocked sockets only."""
from dataclasses import FrozenInstanceError, replace
import socket
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

from gateway.plc.mc_udp import MCReadConfig, MCReadError, MitsubishiMCUDPReader
from scripts import mc_udp_probe


CONFIG = MCReadConfig(
    '192.0.2.10', 5040, 'D123', 'uint16', scale=1, offset=0, unit='raw_word',
    expected_raw=833, readback_evidence='MOCK ONLY: approved raw word scope',
    gx_monitor_evidence='MOCK ONLY: recorded word',
    active_open_setting_evidence='MOCK ONLY: UDP/Binary/5040',
    user_approval='MOCK ONLY: one read of the configured word range',
)
ONE = bytes.fromhex('d0 00 00 ff ff 03 00 04 00 00 00 41 03')
ERROR = bytes.fromhex('d0 00 00 ff ff 03 00 0b 00 51 c0 00 ff ff 03 00 01 04 00 00')


class MCUDPAdapterTests(unittest.TestCase):
    def setUp(self):
        guard = patch('socket.socket', side_effect=AssertionError('Unmocked network forbidden'))
        self.socket_factory = guard.start()
        self.addCleanup(guard.stop)

    def fake_socket(self, raw=ONE, sender=None):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.sendto.return_value = 21
        sock.recvfrom.return_value = (raw, sender or (CONFIG.ip, CONFIG.port))
        self.socket_factory.side_effect = None
        self.socket_factory.return_value = sock
        return sock

    def test_construct_preview_and_cli_share_protocol_without_network(self):
        reader = MitsubishiMCUDPReader(CONFIG)
        self.assertIs(mc_udp_probe.ProbeConfig, MCReadConfig)
        self.assertIs(mc_udp_probe.ProbeError, MCReadError)
        self.assertEqual(reader.preview(), mc_udp_probe.build_read_request(CONFIG))
        self.assertEqual(reader.preview().hex(' '),
                         '50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 7b 00 00 a8 01 00')
        self.socket_factory.assert_not_called()

    def test_valid_uint16_result_includes_transport_evidence(self):
        sock = self.fake_socket()
        reader = MitsubishiMCUDPReader(CONFIG)
        result = reader.read_once()
        self.assertEqual(result['decoded_raw'], 833)
        self.assertEqual(result['engineering_value'], 833)
        self.assertEqual(result['words'], [833])
        self.assertEqual(result['sender'], {'ip': CONFIG.ip, 'port': 5040})
        self.assertEqual(result['request_hex'], reader.preview().hex(' '))
        self.assertEqual(result['raw_response_hex'], ONE.hex(' '))
        self.assertEqual(result['end_code'], '0x0000')
        self.assertEqual(result['transport'], 'UDP')
        self.assertEqual(result['command'], '0401/0000')
        self.assertEqual(result['hardware_validation'], 'REQUIRES_GX_WORKS2_CROSS_CHECK')
        self.socket_factory.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout.assert_called_once_with(3.0)
        sock.sendto.assert_called_once_with(reader.preview(), (CONFIG.ip, 5040))
        sock.recvfrom.assert_called_once_with(65535)
        sock.__exit__.assert_called_once()

    def test_signed_unsigned_32_bit_and_negative_16_bit_over_transport(self):
        for datatype, payload, value, words in (
            ('int16', 'ec ff', -20, [65516]),
            ('int32', 'ec ff ff ff', -20, [65516, 65535]),
            ('uint32', 'ff ff ff ff', 4294967295, [65535, 65535]),
            ('int32', '41 03 01 00', 66369, [833, 1]),
        ):
            with self.subTest(datatype=datatype, value=value):
                data = bytes.fromhex(payload)
                raw = ONE[:7] + (2 + len(data)).to_bytes(2, 'little') + b'\x00\x00' + data
                sock = self.fake_socket(raw)
                config = replace(CONFIG, datatype=datatype, expected_raw=value)
                result = MitsubishiMCUDPReader(config).read_once()
                self.assertEqual(result['decoded_raw'], value)
                self.assertEqual(result['words'], words)
                request = sock.sendto.call_args.args[0]
                self.assertEqual(request[11:15], b'\x01\x04\x00\x00')
                self.assertEqual(request[19:21], config.word_count.to_bytes(2, 'little'))
                sock.sendto.assert_called_once()

    def test_protocol_errors_preserve_request_response_and_sender(self):
        for raw in (b'\x50' + ONE[1:], ONE[:2] + b'\x01' + ONE[3:], ONE[:-1],
                    ONE + b'\x00', ONE[:7] + b'\x02\x00\x00\x00', ERROR):
            with self.subTest(raw=raw):
                sock = self.fake_socket(raw)
                reader = MitsubishiMCUDPReader(CONFIG)
                with self.assertRaises(MCReadError) as caught:
                    reader.read_once()
                error = caught.exception
                self.assertEqual(error.kind, 'PROTOCOL_ERROR')
                self.assertEqual(error.raw, raw)
                self.assertEqual(error.sender, (CONFIG.ip, CONFIG.port))
                self.assertEqual(error.request, reader.preview())
                if raw == ERROR:
                    self.assertEqual(error.end_code, 0xC051)
                sock.sendto.assert_called_once()
                sock.recvfrom.assert_called_once()
                sock.__exit__.assert_called_once()

    def test_timeout_is_explicit_without_retry_or_fabricated_data(self):
        sock = self.fake_socket()
        sock.recvfrom.side_effect = socket.timeout('MOCK timeout')
        with self.assertRaises(MCReadError) as caught:
            MitsubishiMCUDPReader(CONFIG).read_once()
        self.assertEqual(caught.exception.kind, 'TIMEOUT')
        self.assertIsNone(caught.exception.raw)
        self.assertIsNone(caught.exception.end_code)
        self.assertIsNone(caught.exception.sender)
        sock.sendto.assert_called_once()
        sock.recvfrom.assert_called_once()
        sock.__exit__.assert_called_once()

    def test_sender_mismatch_is_explicit(self):
        sock = self.fake_socket(sender=('192.0.2.11', 5040))
        with self.assertRaises(MCReadError) as caught:
            MitsubishiMCUDPReader(CONFIG).read_once()
        self.assertEqual(caught.exception.kind, 'SENDER_MISMATCH')
        self.assertEqual(caught.exception.sender, ('192.0.2.11', 5040))
        self.assertEqual(caught.exception.raw, ONE)
        sock.recvfrom.assert_called_once()

    def test_socket_failure_and_short_send_have_distinct_errors(self):
        for failure in ('SOCKET_ERROR', 'INCOMPLETE_SEND'):
            with self.subTest(failure=failure):
                sock = self.fake_socket()
                if failure == 'SOCKET_ERROR':
                    sock.sendto.side_effect = OSError('MOCK network unavailable')
                else:
                    sock.sendto.return_value = 20
                with self.assertRaises(MCReadError) as caught:
                    MitsubishiMCUDPReader(CONFIG).read_once()
                self.assertEqual(caught.exception.kind, failure)
                self.assertIsNotNone(caught.exception.request)
                sock.sendto.assert_called_once()
                sock.recvfrom.assert_not_called()

    def test_approval_cannot_be_bypassed_through_reusable_api(self):
        for name in ('scale', 'offset', 'unit', 'expected_raw', 'readback_evidence',
                     'gx_monitor_evidence', 'active_open_setting_evidence', 'user_approval'):
            with self.subTest(field=name):
                missing = '' if name.endswith('evidence') or name == 'user_approval' else None
                reader = MitsubishiMCUDPReader(replace(CONFIG, **{name: missing}))
                reader.preview()  # Offline preview is permitted without live evidence.
                with self.assertRaisesRegex(ValueError, name):
                    reader.read_once()
        self.socket_factory.assert_not_called()

    def test_invalid_configuration_rejected_before_io(self):
        for fields in ({'device': 'Y0'}, {'device': 'D01'}, {'datatype': 'float32'},
                       {'timeout_seconds': 11}, {'timeout_seconds': float('nan')},
                       {'ip': 'plc.local'}, {'port': 5000},
                       {'device': 'D16777215', 'datatype': 'int32'}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                MitsubishiMCUDPReader(replace(CONFIG, **fields))
        with self.assertRaises(ValueError):
            MitsubishiMCUDPReader({})
        self.socket_factory.assert_not_called()

    def test_scope_immutable_no_generic_command_or_write_api(self):
        reader = MitsubishiMCUDPReader(CONFIG)
        with self.assertRaises(FrozenInstanceError):
            reader.config = replace(CONFIG, device='D124')
        with self.assertRaises(FrozenInstanceError):
            CONFIG.device = 'D124'
        with self.assertRaises(TypeError):
            reader.read_once(device='D124')
        with self.assertRaises(TypeError):
            replace(CONFIG, command=0x1401)
        self.assertEqual({name for name in dir(reader) if not name.startswith('_')},
                         {'config', 'preview', 'read_once'})
        self.socket_factory.assert_not_called()

    def test_fresh_import_and_preview_do_not_load_runtime_or_touch_network(self):
        # Separate interpreter ensures imports are not satisfied by the test runner cache.
        code = '''
import sys
from pathlib import Path
from unittest.mock import patch
with patch('socket.socket', side_effect=AssertionError('Unexpected socket')), \\
     patch('socket.getaddrinfo', side_effect=AssertionError('Unexpected DNS')), \\
     patch.object(Path, 'read_text', side_effect=AssertionError('Unexpected config read')):
    from gateway.plc.mc_udp import MCReadConfig, MitsubishiMCUDPReader
    from scripts import mc_udp_probe
    reader = MitsubishiMCUDPReader(MCReadConfig('192.0.2.10', 5040, 'D123', 'uint16'))
    assert len(reader.preview()) == 21
assert not any(name.startswith(('database', 'core.settings', 'gateway.main',
                                'gateway.plc.factory', 'vision')) for name in sys.modules)
'''
        result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True,
                                text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
