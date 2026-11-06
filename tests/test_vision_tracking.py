"""SIMULATED TEST CASES. No physical trajectory/encoder/metric accuracy claims."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vision.tracking import MultiObjectTracker, TrackingConfig


def detection(x, y=400, w=80, h=50, roi="PASS"):
    return dict(class_name="Blister", confidence=.9, bbox_xyxy_px=[x-w/2, y-h/2, x+w/2, y+h/2],
                center_px=[x, y], roi_decision=roi, center_in_calibration_roi=roi == "PASS",
                bbox_fully_inside_calibration_roi=roi == "PASS", image_clipping_status="NO_BBOX_EDGE_CONTACT",
                board_projection_mm=[1., 2.] if roi == "PASS" else None, quality_status="NOT_EVALUATED")


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.tracker = MultiObjectTracker(session_id="SIMULATED", setup_id="S", calibration_id="C")

    def step(self, t, detections, **kwargs):
        meta = dict(frame_id=str(t), timestamp_s=t, time_source="SIMULATED_TIME", clock_id="test",
                    image_size_px=[1280, 960], setup_id="S", calibration_id="C")
        meta.update(kwargs)
        return self.tracker.update(detections, **meta)

    def test_one_moving_object_counted_once(self):
        for i in range(20):
            result = self.step(i/10, [detection(250+20*i)])
            self.assertEqual(result["active_tracks"][0]["track_id"], "T00001")
        self.assertEqual(result["confirmed_tracks_total"], 1)
        self.assertIsNone(result["capture_timestamp_s"])
        self.assertIsNone(result["conveyor_speed_mm_s"])

    def test_association_diagnostics_do_not_change_gates_or_roi_identity(self):
        self.step(0, [detection(300, roi='REJECT')])
        same = self.step(.1, [detection(302, roi='REJECT')])
        self.assertEqual(same['active_tracks'][0]['track_id'], 'T00001')
        self.assertIsNone(same['active_tracks'][0]['board_projection_mm'])
        self.assertEqual(same['association_diagnostics'], [])
        missing = self.step(.2, [])
        self.assertEqual(missing['association_diagnostics'][0]['reason'], 'NO_DETECTIONS')
        far = self.step(.3, [detection(900)])
        d = next(x for x in far['association_diagnostics'] if x['track_id'] == 'T00001')
        self.assertEqual(d['reason'], 'NO_GATED_CANDIDATE')
        self.assertEqual(d['gate_px'], 100)
        self.assertGreater(d['nearest_candidate']['predicted_distance_px'], 100)
        expired = self.step(.8, [])
        self.assertIn('EXPIRED_UNOBSERVED', [x['reason'] for x in expired['association_diagnostics']])

    def test_multiple_objects_order_changes_and_nearby(self):
        # 30px separation, distinct boxes; list order must not become identity.
        for i in range(10):
            detections = [detection(300+8*i), detection(330+8*i), detection(700+8*i, 700)]
            if i % 2:
                detections.reverse()
            r = self.step(i/10, detections)
            by_id = {t['track_id']: t for t in r['active_tracks']}
            self.assertEqual(by_id['T00001']['center_px'], [300+8*i, 400])
            self.assertEqual(by_id['T00002']['center_px'], [330+8*i, 400])
        self.assertEqual(r['confirmed_tracks_total'], 3)

    def test_short_detection_loss_recovers_same_id_no_stale_coordinates(self):
        self.step(0, [detection(300)])
        self.step(.1, [detection(310)])
        lost = self.step(.2, [])['active_tracks'][0]
        self.assertEqual(lost['state'], 'LOST')
        self.assertIsNone(lost['center_px'])
        self.assertIsNone(lost['board_projection_mm'])
        result = self.step(.4, [detection(340)])
        self.assertEqual(result['active_tracks'][0]['track_id'], 'T00001')
        self.assertEqual(result['confirmed_tracks_total'], 1)

    def test_exit_fov_expiry_emitted_once_reentry_is_new_track(self):
        self.step(0, [detection(1200)])
        self.step(.1, [detection(1220)])
        r = self.step(.8, [])
        self.assertEqual(r['active_tracks'], [])
        self.assertEqual(r['expired_tracks'][0]['state'], 'EXPIRED')
        self.assertIsNone(r['expired_tracks'][0]['center_px'])
        self.assertEqual(self.step(.9, [])['expired_tracks'], [])
        r = self.step(1., [detection(300)])
        self.assertEqual(r['active_tracks'][0]['track_id'], 'T00002')
        self.assertEqual(r['confirmed_tracks_total'], 1)  # New track is tentative.

    def test_ambiguous_pair_defers_instead_of_swapping_or_counting_again(self):
        self.step(0, [detection(300), detection(360)])
        self.step(.1, [detection(300), detection(360)])
        r = self.step(.2, [detection(330)])
        self.assertEqual(r['detections'][0]['reason'], 'AMBIGUOUS_DEFERRED')
        self.assertIsNone(r['detections'][0]['track_id'])
        self.assertTrue(all(t['state'] == 'LOST' for t in r['active_tracks']))
        r = self.step(.3, [detection(300), detection(360)])
        self.assertEqual({d['track_id'] for d in r['detections']}, {'T00001', 'T00002'})
        self.assertEqual(r['confirmed_tracks_total'], 2)

    def test_duplicate_near_coincident_detections_not_two_new_ids(self):
        r = self.step(0, [detection(300), detection(301)])
        self.assertEqual(r['active_tracks'], [])
        self.assertTrue(all(d['reason'] == 'AMBIGUOUS_DEFERRED' for d in r['detections']))

    def test_distance_and_size_gating(self):
        self.step(0, [detection(300)])
        r = self.step(.1, [detection(900)])
        self.assertEqual(r['detections'][0]['track_id'], 'T00002')
        r = self.step(.2, [detection(300, w=300)])
        self.assertEqual(r['detections'][0]['track_id'], 'T00003')

    def test_roi_reject_and_flags_never_become_pick(self):
        for i, roi in enumerate(['PASS', 'REJECT', 'PASS']):
            d = detection(300, roi=roi)
            d['board_projection_mm'] = [1., 2.]  # P3 may retain rejected diagnostic center projection.
            r = self.step(i/10, [d])
            tr = r['active_tracks'][0]
            if roi == 'REJECT':
                self.assertIsNone(tr['board_projection_mm'])
            self.assertFalse(tr['machine_ready'])
            self.assertFalse(tr['calibration_valid'])
            self.assertIsNone(tr['pick_position'])
            self.assertIsNone(tr['product_id'])
            self.assertEqual(tr['quality_status'], 'NOT_EVALUATED')

    def test_timestamp_errors_do_not_mutate_state(self):
        self.step(.1, [detection(300)])
        for values in [dict(timestamp_s=None), dict(timestamp_s=float('nan')), dict(timestamp_s=float('inf')),
                       dict(timestamp_s=-1), dict(timestamp_s=.1), dict(timestamp_s=.05),
                       dict(time_source='INFERENCE_TIME'), dict(time_source='CAPTURE_TIME'),
                       dict(clock_id='other'), dict(frame_id='0.1')]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.step(.2, [detection(310)], **values)
        self.assertEqual(self.step(.2, [detection(310)])['confirmed_tracks_total'], 1)

    def test_capture_clock_preserved_not_inference_clock(self):
        r = self.step(1234.5, [], time_source='CAPTURE_TIME', clock_id='camera-ticks-converted-seconds')
        self.assertEqual(r['capture_timestamp_s'], 1234.5)
        self.assertIsNone(r['encoder_position_mm'])

    def test_bad_setup_size_calibration_and_geometry_rejected_atomically(self):
        for meta in [dict(setup_id='OTHER'), dict(calibration_id='OTHER'), dict(image_size_px=[640, 480])]:
            with self.subTest(meta=meta), self.assertRaises(ValueError):
                self.step(0, [detection(300)], **meta)
        for d in [detection(-50), dict(detection(300), center_px=[float('nan'), 400]),
                  dict(detection(300), confidence=float('nan')), dict(detection(300), class_name='OK')]:
            with self.assertRaises(ValueError):
                self.step(0, [d])
        self.assertEqual(self.step(0, [detection(300)])['active_tracks'][0]['track_id'], 'T00001')

    def test_unconfirmed_false_positive_and_snapshot_isolation(self):
        d = detection(300)
        first = self.step(0, [d])
        d['center_px'][0] = 1000
        first['active_tracks'][0]['center_px'][0] = 1200
        r = self.step(.1, [detection(310)])
        self.assertEqual(r['active_tracks'][0]['track_id'], 'T00001')
        self.assertEqual(r['confirmed_tracks_total'], 1)
        self.step(.2, [detection(700)])  # Single-frame false positive, never confirmed.
        self.assertEqual(self.step(1., [])['confirmed_tracks_total'], 1)

    def test_config_invalid(self):
        for kwargs in [dict(gate_px=0), dict(expiry_s=float('nan')), dict(confirm_hits=0),
                       dict(confirm_hits=2.5), dict(ambiguity_px=101), dict(max_size_ratio=.9)]:
            with self.assertRaises(ValueError):
                TrackingConfig(**kwargs)

    def test_actual_p3_mapping_into_tracker_preserves_roi_guards(self):
        from vision.calibration import core as c
        from vision.offline_board_demo import map_result
        from ultralytics.engine.results import Results
        import torch
        frame = c.np.zeros((960, 1280, 3), dtype=c.np.uint8)
        grid = c.grid(15, 9, cell_width_mm=6, cell_height_mm=7)
        cal = c.fit_plane(grid*10+[200, 200], grid, (1280, 960), 'REAL', 'S', 'SYNTHETIC_TEST_ONLY', None)
        self.tracker = MultiObjectTracker(session_id='SIMULATED', setup_id='S', calibration_id=cal['calibration_id'])
        for i, box in enumerate([[300, 300, 400, 400], [150, 300, 250, 400], [5, 5, 25, 25]]):
            result = Results(frame, path='SIMULATED', names={0: 'Blister'},
                             boxes=torch.tensor([[*box, .9, 0]], dtype=torch.float32))
            r = self.step(i/10, map_result(frame, result, cal, 'S'), calibration_id=cal['calibration_id'])
            if i > 0:
                self.assertTrue(all(t['board_projection_mm'] is None for t in r['active_tracks']))
            self.assertFalse(r['machine_ready'])

    def test_manifest_requires_real_sequence_provenance_and_time(self):
        from vision.tracking_offline import load_sequence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Only parser fixtures, not images or physical evidence.
            (root/'one.bmp').write_bytes(b'fixture')
            (root/'two.bmp').write_bytes(b'fixture')
            data = dict(setup_id='S', calibration_id='C', image_size_px=[1280, 960],
                        setup_operator_confirmed=True, sequence_operator_confirmed=True, timestamp_unit='seconds',
                        time_source='SIMULATED_TIME', clock_id='test', time_description='SIMULATED TEST ONLY',
                        frames=[dict(frame_id='1', timestamp_s=0, path='one.bmp'),
                                dict(frame_id='2', timestamp_s=.1, path='two.bmp')])
            path = root/'sequence.json'
            path.write_text(json.dumps(data))
            self.assertEqual(len(load_sequence(path, 'S', 'C')['frames']), 2)
            for key, value in [('time_source', 'INFERENCE_TIME'), ('timestamp_unit', 'ticks'),
                               ('setup_operator_confirmed', False), ('frames', data['frames'][:1])]:
                path.write_text(json.dumps(dict(data, **{key: value})))
                with self.assertRaises(ValueError):
                    load_sequence(path, 'S', 'C')
            data['frames'][1]['timestamp_s'] = None
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                load_sequence(path, 'S', 'C')

    def test_saved_sequence_runner_uses_one_model_and_original_frames(self):
        # Generated BMPs + mocked inference, NOT a real Basler tracking test.
        from vision.calibration import core as c
        from vision.tracking_offline import main
        from ultralytics.engine.results import Results
        import torch
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            grid = c.grid(15, 9, cell_width_mm=6, cell_height_mm=7)
            cal = c.fit_plane(grid*10+[200, 200], grid, (1280, 960), 'REAL', 'S', 'SYNTHETIC_TEST_ONLY', None)
            c.write_json(root/'plane.json', cal)
            (root/'best.pt').write_bytes(b'MOCK_ONLY')
            frames = []
            for i in range(2):
                frame = c.np.full((960, 1280, 3), i, dtype=c.np.uint8)
                (root/f'{i}.bmp').write_bytes(c.cv2.imencode('.bmp', frame)[1].tobytes())
                frames.append(dict(frame_id=str(i), path=f'{i}.bmp', timestamp_s=i/10))
            c.write_json(root/'sequence.json', dict(setup_id='S', calibration_id=cal['calibration_id'],
                         image_size_px=[1280, 960], setup_operator_confirmed=True, sequence_operator_confirmed=True,
                         timestamp_unit='seconds', time_source='SIMULATED_TIME', clock_id='TEST_ONLY',
                         time_description='SYNTHETIC TEST FIXTURE, not physical evidence', frames=frames))
            def predict(*, source, **kwargs):
                self.assertEqual(source.shape, (960, 1280, 3))
                self.assertEqual(kwargs['imgsz'], 640)
                return [Results(source, path='TEST_ONLY', names={0: 'Blister'},
                                boxes=torch.tensor([[300., 300., 400., 400., .9, 0.]]))]
            with patch('ultralytics.YOLO') as factory, patch('socket.socket.connect', side_effect=AssertionError('No network')):
                factory.return_value.names = {0: 'Blister'}
                factory.return_value.predict.side_effect = predict
                self.assertEqual(main(['--manifest', str(root/'sequence.json'), '--model', str(root/'best.pt'),
                                       '--calibration', str(root/'plane.json'), '--setup-id', 'S',
                                       '--output-root', str(root/'out')]), 0)
                factory.assert_called_once()
                self.assertEqual(factory.return_value.predict.call_count, 2)
            output = next((root/'out').iterdir())
            data = json.loads((output/'track-history.json').read_text())
            self.assertFalse(data['real_tracking_accepted'])
            self.assertEqual(data['frames'][-1]['confirmed_tracks_total'], 1)
            self.assertEqual(len(list(output.glob('frame-*.png'))), 2)
            self.assertTrue((output/'track-history.csv').is_file())


if __name__ == '__main__':
    unittest.main()
