import unittest
from scripts.phase09b_timing_audit import stats


class AuditStatsTests(unittest.TestCase):
    def test_linear_percentiles(self):
        s = stats([100, 0, 20, 10])
        self.assertEqual(s['p50'], 15)
        self.assertAlmostEqual(s['p95'], 88)
        self.assertAlmostEqual(s['p99'], 97.6)
        self.assertEqual(s['max'], 100)

    def test_empty_single(self):
        self.assertIsNone(stats([]))
        self.assertEqual(stats([5])['p99'], 5)
