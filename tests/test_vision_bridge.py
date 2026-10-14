"""Worker bridge tests with frame/result/OpenCV doubles, no camera/model imports."""
import os
import importlib
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from vision.basler_bridge import BaslerBridge
from vision.observation_publisher import ObservationPublisher
from core.vision_observation import VisionObservationV0
from vision.preview_protocol import unpack_preview
from test_vision_preview import jpeg
from test_vision_observation import TEST_TOKEN


def result(boxes=True, shape=(960,1280)):
    xy=Mock();xy.cpu.return_value.numpy.return_value=[10.,20.,110.,220.]
    return SimpleNamespace(orig_shape=shape,boxes=[SimpleNamespace(cls=[0],conf=[.85],xyxy=[xy])] if boxes else [])


class BridgeTests(TestCase):
    def setUp(self):
        self.sent=[];self.time=0.0
        self.publisher=ObservationPublisher('http://127.0.0.1:8000/internal/vision/observations',TEST_TOKEN,'REAL',send=lambda raw:self.sent.append(raw) or True,clock=lambda:self.time)
        self.addCleanup(self.publisher.close)
        self.cv=Mock(INTER_AREA=3,IMWRITE_JPEG_QUALITY=1)
        self.cv.imencode.return_value=(True,SimpleNamespace(tobytes=lambda:jpeg()))
        self.bridge=BaslerBridge(self.publisher,cv=self.cv,clock=lambda:self.time)
        self.frame=SimpleNamespace(shape=(960,1280,3));self.annotated=SimpleNamespace(shape=(960,1280,3))

    def test_completed_frame_metadata_and_annotated_pixels_are_paired(self):
        self.assertTrue(self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},26.3))
        self.cv.resize.assert_called_once_with(self.annotated,(960,720),interpolation=3)
        self.cv.imencode.assert_called_once_with('.jpg',self.cv.resize.return_value,[1,75])
        self.assertFalse(self.sent)
        self.publisher.send_pending();value,_=unpack_preview(self.sent[0])
        parsed=VisionObservationV0(**value)
        self.assertEqual(parsed.source,'REAL');self.assertEqual(parsed.detections[0].center_px,(60,120))
        self.assertIsNone(parsed.product_id);self.assertEqual(parsed.quality_status,'NOT_EVALUATED')
        self.assertIsNone(parsed.inference_ms);self.assertIsNone(parsed.captured_at)

    def test_valid_empty_frame_and_mismatched_result_rejection(self):
        self.bridge.completed(self.frame,self.annotated,result(False),{0:'Blister'},None)
        self.publisher.send_pending();value,_=unpack_preview(self.sent[0])
        self.assertEqual(value['detection_status'],'NOT_DETECTED');self.assertEqual(value['detection_count'],0)
        self.time=1
        with self.assertRaises(ValueError): self.bridge.completed(self.frame,self.annotated,result(shape=(640,640)),{0:'Blister'},1)

    def test_rate_gate_precedes_encoding_and_has_no_backlog(self):
        self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},1)
        for _ in range(100):self.assertFalse(self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},1))
        self.assertEqual(self.cv.imencode.call_count,1);self.assertFalse(self.sent)

    def test_camera_and_inference_failures_are_unknown_not_zero_or_ng(self):
        import json
        for inference in (False,True):
            self.bridge.unavailable(inference)
            value=VisionObservationV0.model_validate_json(self.publisher._pending)
            self.assertEqual(value.detection_status,'ERROR' if inference else 'NOT_AVAILABLE')
            self.assertIsNone(value.detection_count);self.assertIsNone(value.detections)
            self.assertIsNone(value.product_id)

    def test_import_and_opt_out_have_no_camera_network_or_model_io(self):
        import vision.basler_bridge as bridge_module
        with patch('builtins.open',side_effect=AssertionError('Unexpected file read')),patch('socket.socket.connect',side_effect=AssertionError('Unexpected network')):
            importlib.reload(bridge_module)
            with patch.dict(os.environ,{'BLISTER_VISION_PUBLISH_ENABLED':'false'}):
                self.assertIsNone(bridge_module.BaslerBridge.from_environment('must-not-open.pt'))

    def test_invalid_configuration_encoding_and_geometry_fail_closed(self):
        for fps in (0,11,float('inf')):
            with self.assertRaises(ValueError):BaslerBridge(self.publisher,preview_fps=fps)
        self.cv.imencode.return_value=(False,None)
        with self.assertRaises(ValueError):self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},1)
        self.assertIsNone(self.publisher._pending)


    def test_optional_10_fps_gate_remains_bounded_and_preserves_original_geometry(self):
        bridge=BaslerBridge(self.publisher,preview_fps=10,cv=self.cv,clock=lambda:self.time)
        self.assertTrue(bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30))
        self.time=.099
        self.assertFalse(bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30))
        self.time=.1
        self.assertTrue(bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30))
        self.assertEqual(self.cv.imencode.call_count,2)
        metadata,_=unpack_preview(self.publisher._pending)
        self.assertEqual(metadata['detections'][0]['bbox_xyxy_px'],[10.,20.,110.,220.])
        self.assertEqual(metadata['quality_status'],'NOT_EVALUATED')


    def test_bridge_cadence_does_not_round_every_period_up_to_a_camera_frame(self):
        accepted=0
        for i in range(30):
            self.time=i/30
            accepted+=self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30)
        self.assertEqual(accepted,5)
        self.assertEqual(self.cv.imencode.call_count,5)
        self.time=10
        self.assertTrue(self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30))
        self.time+=.01
        self.assertFalse(self.bridge.completed(self.frame,self.annotated,result(),{0:'Blister'},30))
