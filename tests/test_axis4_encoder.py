"""Synthetic MC packets; reported belt values are arithmetic evidence, not LIVE."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from gateway.plc.axis4_encoder import encoder_sample
from gateway.plc.mc_udp import MCReadConfig, MCReadError

# TEST-NET and synthetic address, never a proposed machine map.
CONFIG = MCReadConfig('192.0.2.10', 5040, 'D123', 'int32', scale=.0001,
                      offset=0, unit='mm')


def packet(raw):
    return bytes.fromhex('d0 00 00 ff ff 03 00 06 00 00 00') + raw.to_bytes(4, 'little', signed=True)


class Axis4EncoderTests(unittest.TestCase):
    def setUp(self):
        guard = patch('socket.socket', side_effect=AssertionError('Network forbidden'))
        guard.start()
        self.addCleanup(guard.stop)

    def sample(self, raw=3839, **kwargs):
        args = dict(request_start=1, request_end=1.01, now=1.02,
                    max_age_seconds=10, clock_id='MOCK_HOST_BOOT', encoder_epoch='e1',
                    sequence_before=2, sequence_after=2)
        args.update(kwargs)
        return encoder_sample(packet(raw), CONFIG, **args)

    def test_reported_belt_measurements(self):
        first = self.sample()
        for raw, delta in ((1004906, 100.1067), (1300728, 129.6889)):
            s = self.sample(raw, request_start=2, request_end=2.01, now=2.02, previous=first)
            self.assertAlmostEqual(s['signed_delta_mm'], delta)
            self.assertEqual(s['direction'], 'T+')
        self.assertAlmostEqual(first['position_mm'], .3839)

    def test_signed_and_reverse(self):
        for value in (-2147483648, -20, 0, 2147483647):
            self.assertEqual(self.sample(value)['raw_position_signed32'], value)
        s = self.sample(-20, previous=self.sample(), request_start=2, request_end=2.01, now=2.02)
        self.assertEqual(s['direction'], 'T-')

    def test_stationary_and_unsynchronized(self):
        s = self.sample(previous=self.sample(), request_start=2, request_end=2.01, now=2.02)
        self.assertEqual(s['direction'], 'STATIONARY')
        self.assertEqual(s['camera_sync_status'], 'UNSYNCHRONIZED')
        self.assertIsNone(s['encoder_at_capture'])
        self.assertFalse(s['validity'])
        self.assertFalse(s['machine_ready'])
        self.assertIsNone(s['cpu_status'])
        self.assertAlmostEqual(s['round_trip_latency_ms'], 10)

    def test_torn_or_unknown_sequences(self):
        for a, b in ((None, None), (2, 4), (3, 3)):
            s = self.sample(sequence_before=a, sequence_after=b)
            self.assertFalse(s['coherent'])
            self.assertIsNone(s['signed_delta_mm'])

    def test_stale(self):
        self.assertEqual(self.sample(now=12)['stale_reason'], 'HOST_READ_STALE')
        s = self.sample(previous=self.sample(), request_start=12, request_end=12.01, now=12.02)
        self.assertEqual(s['delta_reason'], 'STALE_BASELINE')

    def test_reset_requires_new_epoch(self):
        old = self.sample()
        self.assertFalse(self.sample(reset=True, previous=old)['coherent'])
        new = self.sample(0, reset=True, previous=old, encoder_epoch='e2')
        self.assertTrue(new['coherent'])
        self.assertIsNone(new['signed_delta_mm'])
        self.assertEqual(self.sample(previous=old, encoder_epoch='e2')['delta_reason'], 'EPOCH_CHANGED')

    def test_wrap_is_not_motion(self):
        s = self.sample(-2147483648, previous=self.sample(2147483647),
                        request_start=2, request_end=2.01, now=2.02)
        self.assertEqual(s['delta_reason'], 'WRAP_OR_RESET_UNRESOLVED')
        self.assertIsNone(s['signed_delta_mm'])
        self.assertFalse(s['coherent'])

    def test_clock_and_order(self):
        old = self.sample()
        self.assertEqual(self.sample(previous=old, clock_id='OTHER')['delta_reason'], 'CLOCK_CHANGED')
        self.assertEqual(self.sample(previous=old)['delta_reason'], 'NON_MONOTONIC_OR_OVERLAPPING_READ')

    def test_errors_never_zero(self):
        errors = [MCReadError('mock timeout', kind='TIMEOUT'), b'bad',
                  bytes.fromhex('d0 00 00 ff ff 03 00 0b 00 51 c0 00 ff ff 03 00 01 04 00 00')]
        for error in errors:
            s = encoder_sample(error, CONFIG, request_start=1, request_end=2, now=2,
                               max_age_seconds=10, clock_id='MOCK', encoder_epoch='e1')
            self.assertIsNone(s['position_mm'])
            self.assertIsNone(s['raw_position_signed32'])
            self.assertFalse(s['validity'])
        self.assertEqual(s['end_code'], '0xC051')

    def test_bad_config_times_sequences(self):
        for kwargs in (dict(now=float('nan')), dict(request_end=0), dict(max_age_seconds=0),
                       dict(clock_id=''), dict(encoder_epoch=''), dict(sequence_before=True)):
            with self.assertRaises(ValueError):
                self.sample(**kwargs)
        with self.assertRaises(ValueError):
            encoder_sample(packet(1), replace(CONFIG, scale=1), request_start=1,
                           request_end=2, now=2, max_age_seconds=10, clock_id='x', encoder_epoch='e')


if __name__ == '__main__':
    unittest.main()
