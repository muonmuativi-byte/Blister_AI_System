"""Binary fixtures and socket mocks only: never contact hardware or a database."""
from contextlib import redirect_stdout
from dataclasses import asdict, replace
import io
import json
import socket
import unittest
from unittest.mock import MagicMock, patch

from scripts.mc_udp_probe import ProbeConfig, ProbeError, build_read_request, main, parse_read_response, read_once


# D123 below is a synthetic fixture address, NOT a machine mapping or approval.
CONFIG = ProbeConfig('192.0.2.10', 5040, 'D123', 'uint16')
ONE = bytes.fromhex('d0 00 00 ff ff 03 00 04 00 00 00 34 12')
TWO = bytes.fromhex('d0 00 00 ff ff 03 00 06 00 00 00 34 12 02 00')
ERROR = bytes.fromhex('d0 00 00 ff ff 03 00 0b 00 51 c0 00 ff ff 03 00 01 04 00 00')


def approved_fixture(**changes):
    return replace(CONFIG, scale=0.1, offset=0.0, unit='fixture-unit', expected_raw=0x1234,
                   readback_evidence='MOCK: existing non-command/non-safety readback, unsigned 16-bit',
                   gx_monitor_evidence='MOCK: timestamped GX monitor value',
                   active_open_setting_evidence='MOCK: active UDP Binary 5040',
                   user_approval='MOCK ONLY: one request', **changes)


class MCUDPProbeTests(unittest.TestCase):
    def setUp(self):
        # Any accidental unmocked socket creation in this suite fails immediately.
        self.socket_guard = patch('scripts.mc_udp_probe.socket.socket', side_effect=AssertionError('Real socket forbidden'))
        self.socket_guard.start()
        self.addCleanup(self.socket_guard.stop)

    def test_exact_read_request_matches_documented_layout(self):
        self.assertEqual(build_read_request(CONFIG), bytes.fromhex(
            '50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 7b 00 00 a8 01 00'))

    def test_valid_response_preserves_raw_and_unknown_scaling(self):
        result = parse_read_response(ONE, CONFIG)
        self.assertEqual(result['decoded_raw'], 0x1234)
        self.assertEqual(result['words'], [0x1234])
        self.assertEqual(result['raw_response_hex'], ONE.hex(' '))
        self.assertIsNone(result['engineering_value'])
        self.assertIsNone(result['matches_recorded_gx_value'])
        self.assertEqual(result['end_code'], '0x0000')

    def test_decode_word_order_and_width(self):
        result = parse_read_response(TWO, replace(CONFIG, datatype='uint32'))
        self.assertEqual(result['decoded_raw'], 0x00021234)
        self.assertEqual(result['words'], [0x1234, 2])

    def test_signed_and_unsigned_boundaries(self):
        for datatype, payload, expected in (
            ('uint16', 'ff ff', 65535), ('int16', '00 80', -32768),
            ('int16', 'ff 7f', 32767), ('uint32', 'ff ff ff ff', 4294967295),
            ('int32', '00 00 00 80', -2147483648), ('int32', 'ff ff ff 7f', 2147483647),
            ('int32', 'ff ff ff ff', -1), ('uint16', '00 00', 0),
        ):
            with self.subTest(datatype=datatype, payload=payload):
                data = bytes.fromhex(payload)
                raw = ONE[:7] + (2 + len(data)).to_bytes(2, 'little') + b'\x00\x00' + data
                self.assertEqual(parse_read_response(raw, replace(CONFIG, datatype=datatype))['decoded_raw'], expected)

    def test_scaling_and_recorded_gx_match_do_not_claim_hardware_pass(self):
        result = parse_read_response(ONE, approved_fixture())
        self.assertAlmostEqual(result['engineering_value'], 466.0)
        self.assertTrue(result['matches_recorded_gx_value'])
        self.assertEqual(result['hardware_validation'], 'REQUIRES_GX_WORKS2_CROSS_CHECK')
        result = parse_read_response(ONE, replace(approved_fixture(), expected_raw=7, offset=2))
        self.assertFalse(result['matches_recorded_gx_value'])
        self.assertAlmostEqual(result['engineering_value'], 468.0)

    def test_nonzero_end_code_preserved(self):
        with self.assertRaisesRegex(ProbeError, '0xC051') as caught:
            parse_read_response(ERROR, CONFIG)
        self.assertEqual(caught.exception.end_code, 0xC051)
        self.assertEqual(caught.exception.raw, ERROR)

    def test_malformed_error_information_never_decodes(self):
        for raw in (ERROR[:-1], ERROR[:7] + b'\x02\x00' + ERROR[9:11],
                    ERROR[:-4] + b'\x01\x14\x00\x00',
                    ERROR[:11] + b'\x01' + ERROR[12:]):
            with self.subTest(raw=raw), self.assertRaises(ProbeError):
                parse_read_response(raw, CONFIG)

    def test_all_truncated_frames(self):
        for length in range(len(ONE)):
            with self.subTest(length=length), self.assertRaises(ProbeError):
                parse_read_response(ONE[:length], CONFIG)

    def test_invalid_header_and_each_route_byte(self):
        for index in range(7):
            raw = bytearray(ONE)
            raw[index] ^= 1
            with self.subTest(index=index), self.assertRaises(ProbeError):
                parse_read_response(bytes(raw), CONFIG)

    def test_invalid_length_trailing_and_concatenated_datagrams(self):
        for raw in (ONE[:7] + b'\x03\x00' + ONE[9:], ONE[:7] + b'\x04\x01' + ONE[9:],
                    ONE + b'\x00', ONE + ONE):
            with self.subTest(raw=raw), self.assertRaisesRegex(ProbeError, 'length'):
                parse_read_response(raw, CONFIG)

    def test_payload_size_must_match_requested_word_count(self):
        for raw, config in ((ONE, replace(CONFIG, datatype='int32')), (TWO, CONFIG),
                            (ONE[:7] + b'\x02\x00\x00\x00', CONFIG)):
            with self.subTest(raw=raw), self.assertRaisesRegex(ProbeError, 'payload size'):
                parse_read_response(raw, config)

    def test_invalid_configuration(self):
        cases = {
            'ip': ['plc.local', '::1', '0.0.0.0', '224.0.0.1', '255.255.255.255', 123],
            'port': [0, 1024, 5000, 5009, 65535, True, 5040.0],
            'device': ['D-1', 'D1.0', 'D0x20', 'D01', 'D16777216', 'M0', 'X40', 'Y0', '', None],
            'datatype': ['float32', 'bool', '', None, []],
            'timeout_seconds': [0, -1, 11, float('nan'), float('inf'), True, '3'],
            'scale': [0, float('nan'), float('inf'), True], 'offset': [float('inf'), '0'],
            'unit': ['', 1], 'expected_raw': [-1, 65536, 1.0, True], 'user_approval': [True],
        }
        for name, values in cases.items():
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    replace(CONFIG, **{name: value})
        with self.assertRaisesRegex(ValueError, 'range exceeds'):
            replace(CONFIG, device='D16777215', datatype='int32')

    def test_read_evidence_required_before_socket_creation(self):
        with self.assertRaisesRegex(ValueError, 'Live request blocked'):
            read_once(CONFIG)
        ready = approved_fixture()
        for field in ('scale', 'offset', 'unit', 'expected_raw', 'readback_evidence',
                      'gx_monitor_evidence', 'active_open_setting_evidence', 'user_approval'):
            missing = '' if isinstance(getattr(ready, field), str) else None
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                read_once(replace(ready, **{field: missing}))

    def fake_socket(self, response=ONE, sender=None, failure=None):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.sendto.return_value = 21
        sock.recvfrom.return_value = (response, sender or (CONFIG.ip, CONFIG.port))
        sock.recvfrom.side_effect = failure
        return sock

    def test_udp_single_send_and_receive_close_no_write_for_every_type(self):
        for datatype in ('uint16', 'int16', 'uint32', 'int32'):
            cfg = approved_fixture(datatype=datatype)
            sock = self.fake_socket(ONE if cfg.word_count == 1 else TWO)
            with patch('scripts.mc_udp_probe.socket.socket', return_value=sock) as factory:
                result = read_once(cfg)
            factory.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout.assert_called_once_with(3.0)
            sock.sendto.assert_called_once_with(build_read_request(cfg), (cfg.ip, 5040))
            request = sock.sendto.call_args.args[0]
            self.assertEqual(request[11:15], bytes.fromhex('01 04 00 00'))
            self.assertEqual(len(request), 21)  # No write data and no command API.
            self.assertEqual(int.from_bytes(request[19:21], 'little'), cfg.word_count)
            sock.recvfrom.assert_called_once_with(65535)
            sock.connect.assert_not_called()
            sock.send.assert_not_called()
            sock.__exit__.assert_called_once()
            self.assertEqual(result['status'], 'VALID_READ_RESPONSE')

    def test_timeout_no_retry_or_success(self):
        sock = self.fake_socket(failure=socket.timeout())
        with patch('scripts.mc_udp_probe.socket.socket', return_value=sock), self.assertRaisesRegex(ProbeError, 'timeout'):
            read_once(approved_fixture())
        sock.sendto.assert_called_once()
        sock.recvfrom.assert_called_once()
        sock.__exit__.assert_called_once()

    def test_unexpected_sender_ip_or_port_is_rejected_without_retry(self):
        for sender in (('192.0.2.11', 5040), (CONFIG.ip, 5041)):
            sock = self.fake_socket(sender=sender)
            with patch('scripts.mc_udp_probe.socket.socket', return_value=sock), self.assertRaisesRegex(ProbeError, 'Unexpected sender') as caught:
                read_once(approved_fixture())
            self.assertEqual(caught.exception.raw, ONE)
            sock.sendto.assert_called_once()
            sock.recvfrom.assert_called_once()

    def test_os_error_and_short_send(self):
        for mode in ('os_error', 'short_send'):
            sock = self.fake_socket()
            if mode == 'os_error':
                sock.sendto.side_effect = OSError('network unavailable')
            else:
                sock.sendto.return_value = 20
            with patch('scripts.mc_udp_probe.socket.socket', return_value=sock), self.assertRaises(ProbeError):
                read_once(approved_fixture())
            sock.recvfrom.assert_not_called()
            sock.__exit__.assert_called_once()

    def run_cli(self, config, live=False):
        output = io.StringIO()
        with patch('scripts.mc_udp_probe.Path.read_text', return_value=json.dumps(asdict(config))), redirect_stdout(output):
            code = main(['--config', 'mock-only.json'] + (['--live'] if live else []))
        return code, [json.loads(line) for line in output.getvalue().splitlines()]

    def test_cli_preview_default_never_creates_socket_even_with_evidence(self):
        code, lines = self.run_cli(approved_fixture())
        self.assertEqual(code, 0)
        self.assertEqual(lines[0]['mode'], 'OFFLINE_PREVIEW')
        self.assertEqual(lines[0]['max_attempts'], 1)

    def test_cli_live_blocked_without_approval(self):
        code, lines = self.run_cli(CONFIG, live=True)
        self.assertEqual(code, 2)
        self.assertEqual(lines[-1]['status'], 'CONFIGURATION_ERROR')

    def test_cli_reports_raw_error_and_no_decoded_value(self):
        sock = self.fake_socket(ERROR)
        with patch('scripts.mc_udp_probe.socket.socket', return_value=sock):
            code, lines = self.run_cli(approved_fixture(), live=True)
        self.assertEqual(code, 1)
        self.assertEqual(lines[-1]['raw_response_hex'], ERROR.hex(' '))
        self.assertEqual(lines[-1]['end_code'], '0xC051')
        self.assertIsNone(lines[-1]['decoded_raw'])

    def test_cli_mismatch_is_nonzero_and_match_still_requires_cross_check(self):
        for value, expected_code in ((0x1234, 0), (7, 3)):
            sock = self.fake_socket()
            with patch('scripts.mc_udp_probe.socket.socket', return_value=sock):
                code, lines = self.run_cli(replace(approved_fixture(), expected_raw=value), live=True)
            self.assertEqual(code, expected_code)
            self.assertEqual(lines[-1]['hardware_validation'], 'REQUIRES_GX_WORKS2_CROSS_CHECK')


if __name__ == '__main__':
    unittest.main()
