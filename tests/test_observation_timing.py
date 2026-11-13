import unittest
from vision.observation_timing import assess_timing
from vision.job_observation import VisionObservationAdapter
from test_job_observation import fixture


def timed(age=100):
    s = fixture()
    start = 1_000_000_000
    s['acquisition'].update(host_acquisition_monotonic_ns=start, host_clock_id='session-clock',
                            host_clock_name='monotonic', host_clock_resolution_ns=1)
    s.update(host_processing_end_monotonic_ns=start+int(age*1e6), host_processing_clock_id='session-clock')
    return s


class TimingTests(unittest.TestCase):
    def test_stale_observation_preserves_evidence_and_blocks_motion(self):
        s = timed(2800)
        e = VisionObservationAdapter().consume(s)
        self.assertEqual(e['raw_snapshot'], s)
        self.assertEqual(e['timing']['status'], 'STALE_OBSERVATION')
        self.assertTrue(e['observations'])
        for o in e['observations']:
            self.assertFalse(o['eligible_for_motion'])
            self.assertFalse(o['timing']['freshness_valid'])

    def test_fresh_does_not_authorize_motion(self):
        r = assess_timing(timed())
        self.assertTrue(r['freshness_valid'])
        self.assertFalse(r['eligible_for_motion'])

    def test_boundary_includes_resolution(self):
        self.assertFalse(assess_timing(timed(250))['freshness_valid'])
        self.assertTrue(assess_timing(timed(249.99))['freshness_valid'])

    def test_queue_age_rechecked(self):
        s = timed()
        self.assertTrue(assess_timing(s)['freshness_valid'])
        r = assess_timing(s, now_ns=1_300_000_000, clock_id='session-clock')
        self.assertEqual(r['status'], 'STALE_OBSERVATION')

    def test_unknown_clock_and_future_fail_closed(self):
        for now, clock in [(1_200_000_000, 'another-session'), (1_050_000_000, 'session-clock')]:
            self.assertEqual(assess_timing(timed(), now_ns=now, clock_id=clock)['status'], 'TIMING_UNKNOWN')
        s = timed(); s['host_processing_clock_id'] = 'perf_counter'
        self.assertFalse(assess_timing(s)['freshness_valid'])

    def test_legacy_replay_missing_resolution_unknown(self):
        self.assertEqual(assess_timing(fixture())['status'], 'TIMING_UNKNOWN')
        s = timed(); s['source'] = 'REPLAY REAL'
        self.assertFalse(assess_timing(s)['freshness_valid'])
        s = timed(); del s['acquisition']['host_clock_resolution_ns']
        self.assertFalse(assess_timing(s)['freshness_valid'])

    def test_invalid_limit(self):
        for v in [0, -1, float('nan'), float('inf'), True, '250']:
            with self.assertRaises(ValueError):
                VisionObservationAdapter(v)


if __name__ == '__main__':
    unittest.main()

