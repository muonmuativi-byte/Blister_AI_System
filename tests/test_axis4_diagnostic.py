"""All sockets blocked unless replaced by a synthetic MC socket."""
import csv
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import uuid
import unittest
from unittest.mock import MagicMock, patch

from scripts import axis4_readonly_diagnostic as diag

FLAGS = ['--live', '--confirm-stationary-d400-d401-read-only']


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / '.runtime' / 'axis4_encoder' / 'offline-tests'
        base.mkdir(parents=True, exist_ok=True)
        # Python3.14 TemporaryDirectory mode0700 conflicts with this Windows sandbox ACL.
        # Keep tiny, uniquely named SIMULATED fixtures for audit; no recursive deletion.
        self.root = base / ('SIMULATED-' + uuid.uuid4().hex)
        self.root.mkdir()
        for target, options in (
            ('scripts.axis4_readonly_diagnostic.ROOT', dict(new=self.root)),
            ('socket.socket', dict(side_effect=AssertionError('Network forbidden'))),
        ):
            p = patch(target, **options)
            p.start()
            self.addCleanup(p.stop)

    def run_cli(self, flags):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return diag.main(flags)

    def socket(self, raw=56406):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.sendto.return_value = 21
        packet = bytes.fromhex('d0 00 00 ff ff 03 00 06 00 00 00') + raw.to_bytes(4, 'little', signed=True)
        sock.recvfrom.return_value = (packet, ('192.168.0.10', 5040))
        return sock

    def test_default_and_partial_confirmation_no_network(self):
        self.assertEqual(self.run_cli([]), 0)
        self.assertFalse((self.root / '.runtime').exists())
        for flags in ([FLAGS[0]], [FLAGS[1]], ['--device', 'D100']):
            with self.assertRaises(SystemExit):
                self.run_cli(flags)

    def test_fixed_read_frame(self):
        reader = diag.MitsubishiMCUDPReader(diag.config_for_operator())
        frame = reader.preview()
        self.assertEqual(frame[11:15], bytes.fromhex('01 04 00 00'))
        self.assertEqual(int.from_bytes(frame[15:18], 'little'), 400)
        self.assertEqual(frame[18:], bytes.fromhex('a8 02 00'))
        with self.assertRaises(ValueError):
            reader.read_once()

    def test_explicit_high_resolution_clock_and_backwards_rejected(self):
        with patch('socket.socket', return_value=self.socket()):
            reader = diag.MitsubishiMCUDPReader(diag.config_for_operator(True))
            values = iter([1000000000,1000321000,1000400000])
            row = diag.read_sample(reader, 'PERF:SIMULATED', clock_ns=lambda: next(values))
            self.assertEqual(row['request_start_ns'], 1000000000)
            self.assertAlmostEqual(row['rtt_ms'], .321)
            self.assertFalse(row['validity'])
            values = iter([1000000000,999000000,1000400000])
            with self.assertRaises(ValueError):
                diag.read_sample(reader, 'PERF:SIMULATED', clock_ns=lambda: next(values))

    def test_signed_scaling_and_unknown_freshness(self):
        for raw in (56406, -20):
            with patch('socket.socket', return_value=self.socket(raw)), \
                    patch.object(diag.time, 'monotonic', side_effect=[1, 1.01, 1.02]):
                row = diag.read_sample(diag.MitsubishiMCUDPReader(diag.config_for_operator(True)), 'MOCK')
            self.assertAlmostEqual(row['position_mm'], raw*.0001)
            self.assertAlmostEqual(row['rtt_ms'], 10)
            self.assertIsNone(row['sample_age'])
            self.assertIsNone(row['encoder_epoch'])
            self.assertFalse(row['validity'])
            self.assertEqual(row['stale_reason'], 'CONSISTENCY_UNVERIFIED')
            self.assertEqual(row['camera_sync_status'], 'UNSYNCHRONIZED')

    def test_session_bounded_and_logs(self):
        clock = [0.0]
        sock = self.socket()
        with patch('socket.socket', return_value=sock), \
                patch.object(diag.time, 'monotonic', side_effect=lambda: clock[0]), \
                patch.object(diag.time, 'sleep', side_effect=lambda seconds: clock.__setitem__(0, clock[0]+seconds)):
            self.assertEqual(self.run_cli(FLAGS), 0)
        self.assertEqual(sock.sendto.call_count, 20)
        self.assertEqual(clock[0], 10)
        for call in sock.sendto.call_args_list:
            self.assertEqual(call.args[0][11:15], bytes.fromhex('01 04 00 00'))
        result_path = next(self.root.rglob('result.json'))
        result = json.loads(result_path.read_text())
        self.assertEqual(len(result['samples']), 20)
        with result_path.with_name('samples.csv').open(newline='') as file:
            self.assertEqual(len(list(csv.DictReader(file))), 20)
        self.assertFalse(list(self.root.rglob('diagnostic.lock')))

    def test_timeout_stops_no_retry(self):
        sock = self.socket()
        sock.recvfrom.side_effect = TimeoutError('SIMULATED')
        with patch('socket.socket', return_value=sock):
            self.assertEqual(self.run_cli(FLAGS), 1)
        sock.sendto.assert_called_once()
        result = json.loads(next(self.root.rglob('result.json')).read_text())
        self.assertEqual(result['status'], 'READ_FAILED')
        self.assertEqual(result['samples'][0]['read_result'], 'TIMEOUT')
        self.assertIsNone(result['samples'][0]['position_mm'])

    def test_interrupt_cleanup(self):
        with patch.object(diag, 'read_sample', side_effect=KeyboardInterrupt):
            self.assertEqual(self.run_cli(FLAGS), 1)
        self.assertFalse(list(self.root.rglob('diagnostic.lock')))
        self.assertEqual(json.loads(next(self.root.rglob('result.json')).read_text())['status'], 'OPERATOR_STOPPED')

    def test_existing_owner_blocks_read(self):
        folder = self.root / '.runtime' / 'axis4_encoder'
        folder.mkdir(parents=True)
        (folder / 'diagnostic.lock').write_text('OTHER_OWNER')
        self.assertEqual(self.run_cli(FLAGS), 2)
        self.assertEqual((folder / 'diagnostic.lock').read_text(), 'OTHER_OWNER')

    def test_dynamic_confirmation_is_separate_and_default_offline(self):
        self.assertEqual(self.run_cli(['--mode', 'dynamic']), 0)
        for flags in (['--mode', 'dynamic', *FLAGS],
                      ['--live', '--confirm-dynamic-observation-safe'],
                      ['--mode', 'dynamic', '--live']):
            with self.assertRaises(SystemExit):
                self.run_cli(flags)

    def test_dynamic_delta_diagnostic_guards(self):
        base = dict(raw_position_signed32=100, read_result='VALID_READ_RESPONSE',
                    host_request_fresh=True, clock_id='SIMULATED', request_start=1, request_end=1.01)
        for raw, direction, delta in ((200, 'T+', .01), (0, 'T-', -.01), (100, 'UNCHANGED', 0)):
            row = dict(base, raw_position_signed32=raw, request_start=1.5, request_end=1.51)
            diag.observed_delta(row, base)
            self.assertEqual(row['observed_direction'], direction)
            self.assertAlmostEqual(row['delta_mm'], delta)
            self.assertFalse(row['delta_valid'])
        for change in (dict(read_result='TIMEOUT'), dict(host_request_fresh=False),
                       dict(clock_id='OTHER'), dict(request_start=1), dict(request_start=3),
                       dict(raw_position_signed32=-2147483648)):
            row = dict(base, request_start=1.5, request_end=1.51)
            row.update(change)
            diag.observed_delta(row, base)
            self.assertIsNone(row['delta_mm'])

    def test_dynamic_session_same_limits_and_cleanup(self):
        clock = [0.0]
        sock = self.socket()
        with patch('socket.socket', return_value=sock), \
                patch.object(diag.time, 'monotonic', side_effect=lambda: clock[0]), \
                patch.object(diag.time, 'sleep', side_effect=lambda s: clock.__setitem__(0, clock[0]+s)):
            self.assertEqual(self.run_cli(['--mode', 'dynamic', '--live',
                                           '--confirm-dynamic-observation-safe']), 0)
        self.assertEqual(sock.sendto.call_count, 20)
        self.assertEqual(sock.__exit__.call_count, 20)
        self.assertEqual(clock[0], 10)
        result = json.loads(next(self.root.rglob('result.json')).read_text())
        self.assertIsNone(result['samples'][0]['delta_mm'])
        self.assertEqual(result['samples'][1]['delta_mm'], 0)
        self.assertFalse(result['samples'][1]['validity'])
        self.assertFalse(list(self.root.rglob('diagnostic.lock')))


if __name__ == '__main__':
    unittest.main()
