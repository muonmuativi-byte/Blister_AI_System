"""Synthetic input fixtures test boundaries; never evidence of physical LIVE."""
from copy import deepcopy
import json
from pathlib import Path
from uuid import uuid4
import unittest
from unittest.mock import patch

from gateway.job_candidates import JobCandidateAdapter, load_legacy, gateway_admission
from gateway.plc.result_mailbox import encode_record
from scripts.phase09b_candidates import export_candidates
from test_job_observation import fixture


def frame(t=0., state='CONFIRMED', generation='G'):
    s = fixture(t, state, generation)
    for i, o in enumerate(s['objects']):
        seq = int(t*10)+i+1
        o['event_sequence_id'] = seq
        o['event_id'] = f"S/{generation}/{seq}"
    return s


class CandidateTests(unittest.TestCase):
    def setUp(self):
        guard = patch('socket.socket', side_effect=AssertionError('NO NETWORK'))
        guard.start(); self.addCleanup(guard.stop)

    def test_verified_source_projection_and_exact_evidence(self):
        s = frame(); before = deepcopy(s)
        j = JobCandidateAdapter().consume(s)['candidates'][0]
        self.assertEqual(s, before)
        self.assertEqual(j['legacy_projection'], load_legacy()(dict(frame_id='0.0', camera_id='CAMERA',
            detections=[dict(class_name='blister_full', confidence=.8, bbox_xyxy=[0,0,90,90])]))['jobs'][0])
        self.assertEqual(j['source'], 'REAL_LIVE')
        self.assertEqual(j['bbox_xyxy'], j['observation']['bbox_xyxy'])
        self.assertEqual(j['capture_time'], j['observation']['capture_time'])
        self.assertEqual(j['pocket_evidence'], j['observation']['pocket_evidence'])

    def test_dedup_frames_lost_recovery_and_finalize(self):
        a = JobCandidateAdapter()
        initial = frame()
        first = a.consume(initial)['candidates']
        self.assertEqual(len(first), 2)
        self.assertTrue(a.consume(initial)['duplicate_frame'])
        self.assertFalse(a.consume(frame(1))['candidates'])
        self.assertFalse(a.consume(frame(2, 'LOST'))['candidates'])
        self.assertFalse(a.consume(frame(3))['candidates'])
        self.assertEqual(a.jobs[first[0]['object_uid']], first[0])
        self.assertEqual(a.finalize()['candidate_count'], 2)
        with self.assertRaises(ValueError): a.consume(frame(4))

    def test_tentative_not_issued_and_multiobject_pockets_separate(self):
        a = JobCandidateAdapter()
        self.assertEqual(a.consume(frame(state='TENTATIVE'))['candidates'], [])
        x, y = a.consume(frame(1))['candidates']
        self.assertNotEqual(x['job_id'], y['job_id'])
        self.assertEqual(x['pocket_evidence'][0]['class_name'], 'pocket_ok')
        self.assertEqual(y['pocket_evidence'][0]['class_name'], 'pocket_wrong')

    def test_id_stable_across_frame_and_restart_not_generation(self):
        x = JobCandidateAdapter().consume(frame())['candidates'][0]
        y = JobCandidateAdapter().consume(frame(1))['candidates'][0]
        z = JobCandidateAdapter().consume(frame(generation='NEW'))['candidates'][0]
        self.assertEqual(x['job_id'], y['job_id'])
        self.assertNotEqual(x['job_id'], z['job_id'])
        self.assertNotEqual(x['job_id'], x['legacy_projection']['job_id'])

    def test_atomic_reject_invalid_second_object_and_capacity(self):
        a = JobCandidateAdapter(); bad = frame()
        bad['detections'][1]['detection']['confidence'] = float('nan')
        with self.assertRaises(ValueError): a.consume(bad)
        self.assertEqual(a.jobs, {})
        self.assertEqual(len(a.consume(frame())['candidates']), 2)
        b = JobCandidateAdapter(capacity=1)
        with self.assertRaises(ValueError): b.consume(frame())
        self.assertEqual(b.jobs, {})

    def test_invalid_center_and_parent_ownership_rejected(self):
        for mutate in [lambda s: s['detections'][0]['detection'].update(center_px=[99,99]),
                       lambda s: s['objects'][0]['evidence']['latest_pockets'][0].update(parent_track_id='OTHER')]:
            s = frame(); mutate(s)
            with self.assertRaises(ValueError): JobCandidateAdapter().consume(s)

    def test_quality_geometry_unknown_cannot_enter_v2(self):
        j = JobCandidateAdapter().consume(frame())['candidates'][0]
        self.assertEqual(j['raw_yolo_class'], 'blister_full')
        self.assertEqual(j['quality_status'], 'NOT_EVALUATED')
        for key in ['class_code', 'world_mm', 'encoder_count_at_capture', 'protocol_seq']:
            self.assertIsNone(j[key])
        for key in ['eligible_for_motion', 'quality_valid', 'coordinates_valid', 'encoder_snapshot_valid']:
            self.assertIs(j[key], False)
        self.assertFalse(gateway_admission(j)['enqueue_allowed'])
        with self.assertRaises(ValueError): encode_record(j, 1, 1, 1)

    def test_stale_unknown_and_replay_remain_fail_closed(self):
        s = frame()
        s['acquisition'].update(host_clock_id='H', host_clock_name='monotonic', host_clock_resolution_ns=1)
        s.update(host_processing_clock_id='H', host_processing_end_monotonic_ns=3_000_000_000)
        j = JobCandidateAdapter().consume(s)['candidates'][0]
        self.assertEqual(j['timing']['status'], 'STALE_OBSERVATION')
        self.assertFalse(j['eligible_for_motion'])
        s = frame(); s['source'] = 'REPLAY REAL'
        j = JobCandidateAdapter().consume(s)['candidates'][0]
        self.assertEqual(j['source'], 'REAL_REPLAY')
        self.assertEqual(j['timing']['status'], 'TIMING_UNKNOWN')
        self.assertFalse(j['eligible_for_motion'])

    def test_rounding_only_legacy_projection(self):
        s = frame(); s['detections'][0]['detection']['confidence'] = .987654321
        j = JobCandidateAdapter().consume(s)['candidates'][0]
        self.assertEqual(j['confidence'], .987654321)
        self.assertEqual(j['legacy_projection']['confidence'], .987654)

    def test_source_hash_tamper_rejected(self):
        with patch('pathlib.Path.read_bytes', return_value=b'raise RuntimeError("must not execute")'):
            with self.assertRaisesRegex(ValueError, 'hash mismatch'): load_legacy()

    def test_export_partial_tail_and_no_overwrite(self):
        root = Path('.runtime/phase09b3/tests'); root.mkdir(parents=True, exist_ok=True)
        folder = root/uuid4().hex; folder.mkdir()
        source = folder/'frames.jsonl'
        source.write_text(json.dumps(frame())+'\n'+json.dumps(frame(1)))
        r = export_candidates(source, folder/'out')
        self.assertEqual(r['state'], 'ERROR')
        self.assertEqual(r['rejected_frames'], 1)
        self.assertEqual(r['released_jobs'], 0)
        self.assertEqual(r['candidates'], 2)
        with self.assertRaises(FileExistsError): export_candidates(source, folder/'out')

    def test_export_complete_counts_and_trace(self):
        root = Path('.runtime/phase09b3/tests'); root.mkdir(parents=True, exist_ok=True)
        folder = root/uuid4().hex; folder.mkdir()
        source = folder/'frames.jsonl'
        source.write_text(''.join(json.dumps(s)+'\n' for s in [frame(state='TENTATIVE'),frame(1),frame(2)]))
        r = export_candidates(source, folder/'out')
        self.assertEqual(r['state'], 'COMPLETE')
        self.assertEqual((r['candidates'],r['duplicate_observations'],r['nonconfirmed_object_events']), (2,2,2))
        self.assertEqual(len((folder/'out/job_candidates.jsonl').read_text().splitlines()), 2)


if __name__ == '__main__':
    unittest.main()
