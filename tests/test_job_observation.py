"""Synthetic contracts only; source labels exercise guards, not hardware proof."""
from copy import deepcopy
import unittest
from vision.object_contract import ObjectLedger
from vision.job_observation import VisionObservationAdapter


def fixture(t=0., state='CONFIRMED', generation='G'):
    snap = dict(source='BASLER LIVE', vision_session_id='S', tracking_generation=generation,
                clock_id='CAMERA', time_source='CAPTURE_TIME', timestamp_s=t, frame_id=str(t),
                setup_id='SETUP', calibration_id='CAL', model_info=dict(sha256='MODEL', profile='V1_BLISTER_POCKET'),
                acquisition=dict(frame_id=str(t), timestamp_s=t, clock_id='CAMERA', raw_camera_ticks=100+int(t*100),
                                 tick_frequency_hz=100, camera_block_id=1+int(t*10), host_acquisition_monotonic_ns=999999),
                detections=[], active_tracks=[], expired_tracks=[], raw_detections=[], pockets=[])
    for i in range(2):
        tid=f'T{i+1:05d}'
        pocket=dict(class_name='pocket_wrong' if i else 'pocket_ok', parent_track_id=tid,
                    ownership_status='ASSIGNED', bbox_xyxy_px=[i*100+10,10,i*100+20,20])
        detection=dict(class_name='blister_full', confidence=.8, bbox_xyxy_px=[i*100,0,i*100+90,90],
                       center_px=[i*100+45,45], image_clipping_status='NO_BBOX_EDGE_CONTACT')
        snap['detections'].append(dict(track_id=tid, detection=detection))
        snap['raw_detections'] += [deepcopy(detection),deepcopy(pocket)]
        snap['active_tracks'].append(dict(track_id=tid,state=state,roi_decision='PASS',
            center_px=detection['center_px'],board_projection_mm=[10,20],pockets=[pocket],
            pocket_counts={pocket['class_name']:1},detection_roi_status='PASS'))
    snap['objects']=ObjectLedger('S',generation,'MODEL','CAL').update(snap)['objects']
    return snap


class ObservationTests(unittest.TestCase):
    def test_parent_identity_and_pockets_do_not_mix(self):
        s=fixture();before=deepcopy(s)
        out=VisionObservationAdapter().consume(s)
        self.assertEqual(s,before)
        a,b=out['observations']
        self.assertNotEqual(a['object_uid'],b['object_uid'])
        self.assertEqual(a['pocket_evidence'][0]['class_name'],'pocket_ok')
        self.assertEqual(b['pocket_evidence'][0]['class_name'],'pocket_wrong')
        self.assertEqual(b['center_px'],[145,45])
        self.assertNotIn('job_id',a)
        self.assertEqual(out['raw_snapshot'],s)

    def test_camera_and_host_clocks_separate(self):
        o=VisionObservationAdapter().consume(fixture())['observations'][0]
        self.assertEqual(o['capture_time']['raw_camera_ticks'],100)
        self.assertEqual(o['host_arrival_monotonic_ns'],999999)
        self.assertEqual(o['camera_tick_frequency_hz'],100)

    def test_unknown_quality_machine_encoder_despite_board_projection(self):
        for o in VisionObservationAdapter().consume(fixture())['observations']:
            for k in ('quality_valid','machine_coordinates_valid','encoder_snapshot_valid','eligible_for_motion'):
                self.assertIs(o[k],False)
            for k in ('world_mm','encoder_at_capture','encoder_count_at_capture','class_code'):
                self.assertIsNone(o[k])
            self.assertEqual(o['board_projection_mm'],[10,20])
            self.assertEqual(o['reason'],'NOT_EVALUATED')

    def test_identical_retry_ignored_conflict_rejected(self):
        a=VisionObservationAdapter();s=fixture();a.consume(s)
        self.assertIsNone(a.consume(s))
        s['processing_timestamp_utc']='changed'
        with self.assertRaises(ValueError):a.consume(s)

    def test_new_generation_requires_new_adapter(self):
        a=VisionObservationAdapter();a.consume(fixture())
        with self.assertRaises(ValueError):a.consume(fixture(1,generation='G2'))

    def test_uid_and_pocket_mismatch_atomic_rejection(self):
        for mutate in (lambda s:s['objects'][0].update(object_uid='bad'),
                       lambda s:s['objects'][0]['evidence']['latest_pockets'][0].update(parent_track_id='T99999')):
            a=VisionObservationAdapter();s=fixture();mutate(s)
            with self.assertRaises(ValueError):a.consume(s)
            self.assertEqual(len(a.consume(fixture())['observations']),2)

    def test_capture_mismatch_and_missing_live_time_rejected(self):
        for mutate in (lambda s:s['objects'][0]['capture_time'].update(seconds=123),
                       lambda s:s['acquisition'].pop('host_acquisition_monotonic_ns'),
                       lambda s:s['acquisition'].update(raw_camera_ticks=None)):
            s=fixture();mutate(s)
            with self.assertRaises(ValueError):VisionObservationAdapter().consume(s)

    def test_lost_and_tentative_keep_raw_without_current_observation(self):
        for state in ('LOST','TENTATIVE'):
            out=VisionObservationAdapter().consume(fixture(state=state))
            self.assertEqual(out['observations'],[])
            self.assertEqual(len(out['raw_snapshot']['objects']),2)

    def test_replay_retains_missing_host_as_unknown(self):
        s=fixture();s['source']='REPLAY REAL';s['acquisition'].pop('host_acquisition_monotonic_ns')
        out=VisionObservationAdapter().consume(s)
        self.assertEqual(out['source'],'REAL_REPLAY')
        self.assertIsNone(out['observations'][0]['host_arrival_monotonic_ns'])

    def test_stale_event_rejected(self):
        a=VisionObservationAdapter();a.consume(fixture())
        with self.assertRaises(ValueError):a.consume(fixture(1))

    def test_tick_reset_and_source_change_rejected(self):
        for mutate in (lambda s:s.update(source='REPLAY REAL'),
                       lambda s:s['acquisition'].update(raw_camera_ticks=1)):
            a=VisionObservationAdapter();a.consume(fixture());s=fixture(1);mutate(s)
            with self.assertRaises(ValueError):a.consume(s)


if __name__ == '__main__':
    unittest.main()
