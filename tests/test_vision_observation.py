"""Pure detection contracts/store checks. No camera, network or database."""
import copy
from datetime import datetime, timedelta, timezone
from unittest import TestCase
from uuid import uuid4
from fastapi import HTTPException
from pydantic import ValidationError
from core.vision_observation import VisionObservationV0
from backend.vision_observations import ObservationStore, VisionIngestConfig

NOW = datetime(2026, 10, 12, 5, 0, tzinfo=timezone.utc)
TEST_TOKEN = 'offline_test_only_' + 'x' * 43


def observation(**updates):
    data = dict(source='REAL', producer_session_id=str(uuid4()), sequence=0,
                camera_status='STREAMING', detection_status='DETECTED',
                frame_width_px=1280, frame_height_px=960, detection_count=1,
                detections=[dict(class_name='Blister', confidence=0.85,
                                 bbox_xyxy_px=[10, 20, 110, 220], center_px=[60, 120])],
                observed_at=NOW.isoformat())
    data.update(updates)
    return data


class ObservationContractTests(TestCase):
    def test_one_blister_is_not_inspection_or_product(self):
        o = VisionObservationV0(**observation())
        self.assertEqual((o.source, o.quality_status, o.product_id), ('REAL', 'NOT_EVALUATED', None))
        self.assertEqual(o.detections[0].center_px, (60, 120))
        self.assertIsNone(o.fps)
        self.assertIsNone(o.captured_at)
        self.assertIsNone(o.model_version)

    def test_valid_zero_is_not_unavailable(self):
        o = VisionObservationV0(**observation(detection_status='NOT_DETECTED', detection_count=0, detections=[]))
        self.assertEqual(o.detection_count, 0)
        self.assertEqual(o.quality_status, 'NOT_EVALUATED')

    def test_camera_offline_unknown_does_not_report_zero(self):
        for state in ('OFFLINE', 'UNKNOWN'):
            o = VisionObservationV0(**observation(camera_status=state, detection_status='NOT_AVAILABLE',
                                                  detection_count=None, detections=None,
                                                  error={'code': 'CAMERA_UNAVAILABLE'}))
            self.assertIsNone(o.detection_count)
            with self.assertRaises(ValidationError):
                VisionObservationV0(**{**o.model_dump(), 'detection_count': 0, 'detections': []})

    def test_inference_failure_is_not_quality_ng(self):
        o = VisionObservationV0(**observation(detection_status='ERROR', detection_count=None,
                                              detections=None, error={'code': 'INFERENCE_FAILED'}))
        self.assertEqual((o.camera_status, o.quality_status), ('STREAMING', 'NOT_EVALUATED'))
        self.assertIsNone(o.product_id)

    def test_invalid_geometry_confidence_and_taxonomy(self):
        patches = [dict(confidence=float('nan')), dict(confidence=float('inf')), dict(confidence=-0.1),
                   dict(confidence=True), dict(confidence=1.1), dict(class_name='OK'),
                   dict(bbox_xyxy_px=[0,0,1400,960], center_px=[700,480]),
                   dict(bbox_xyxy_px=[10,20,9,220]), dict(center_px=[0,0])]
        for patch in patches:
            data = observation()
            data['detections'][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValidationError):
                VisionObservationV0(**data)

    def test_no_identity_sort_quality_override_or_fake_metadata(self):
        for patch in ({'product_id':'fake'}, {'sorted_to':'OK'}, {'quality_status':'OK'},
                      {'model_stage':'INSPECTION'}, {'model_version':'  '}, {'camera_id':''},
                      {'detection_count':2}, {'observed_at':'2026-10-12T05:00:00'},
                      {'sequence':True}, {'frame_width_px':False}, {'error':{'code':'secret traceback'}}):
            with self.subTest(patch=patch), self.assertRaises(ValidationError):
                VisionObservationV0(**observation(**patch))

    def test_actual_measured_zero_valid_unknown_remains_null(self):
        o = VisionObservationV0(**observation(fps=0.0, inference_ms=0.0))
        self.assertEqual((o.fps, o.inference_ms), (0,0))
        self.assertIsNone(VisionObservationV0(**observation()).inference_ms)


class ObservationStoreTests(TestCase):
    def setUp(self):
        self.time = 10.0
        self.wall = NOW
        self.store = ObservationStore(VisionIngestConfig(True, TEST_TOKEN, 'REAL'),
                                      clock=lambda:self.time, wall_clock=lambda:self.wall)

    def accept(self, **updates):
        self.store.accept(VisionObservationV0(**observation(**updates)))

    def test_fresh_stale_no_renewal_and_backend_restart(self):
        self.assertEqual(self.store.envelope()['status'], 'NO_DATA')
        self.accept()
        self.assertEqual(self.store.envelope()['status'], 'FRESH')
        self.time += 6
        first = self.store.envelope()
        self.assertEqual((first['status'], first['age_seconds']), ('STALE', 6))
        self.assertEqual(first['observation']['server_received_at'], NOW.isoformat().replace('+00:00','Z'))
        self.assertEqual(self.store.envelope()['age_seconds'], 6)
        restarted = ObservationStore()
        self.assertNotEqual(restarted.epoch, self.store.epoch)
        self.assertEqual(restarted.envelope()['status'], 'NO_DATA')

    def test_initial_age_is_preserved(self):
        self.accept(observed_at=(NOW-timedelta(seconds=4)).isoformat())
        self.time += 2
        self.assertEqual(self.store.envelope()['status'], 'STALE')

    def test_duplicates_sequence_frame_timestamp_and_retired_producer_rejected(self):
        sid = str(uuid4())
        self.accept(producer_session_id=sid, frame_id='one')
        for change in ({}, {'sequence':1}, {'sequence':0,'observed_at':NOW+timedelta(seconds=1)},
                       {'sequence':1,'observed_at':NOW+timedelta(seconds=1),'frame_id':'one'}):
            self.wall = NOW+timedelta(seconds=2)
            with self.assertRaises(HTTPException) as error:
                self.accept(producer_session_id=sid, **change)
            self.assertEqual(error.exception.status_code, 409)
        self.accept(sequence=0, observed_at=NOW+timedelta(seconds=1))
        with self.assertRaises(HTTPException):
            self.accept(producer_session_id=sid, sequence=20, observed_at=self.wall)

    def test_source_future_old_receive_time_rejected(self):
        for change in ({'source':'SIMULATION'}, {'observed_at':NOW+timedelta(seconds=1)},
                       {'observed_at':NOW-timedelta(seconds=6)}, {'server_received_at':NOW}):
            with self.assertRaises(HTTPException) as error:
                self.accept(**change)
            self.assertEqual(error.exception.status_code, 422)
        self.assertIsNone(self.store.latest)

    def test_rate_is_bounded_and_store_does_not_mutate_caller(self):
        self.store.reserve_request()
        with self.assertRaises(HTTPException) as error:
            self.store.reserve_request()
        self.assertEqual(error.exception.status_code,429)
        self.time += .21
        self.store.reserve_request()
        data=VisionObservationV0(**observation())
        self.store.accept(data)
        self.assertIsNone(data.server_received_at)
        data.detections.clear()
        self.assertEqual(len(self.store.latest.detections),1)
