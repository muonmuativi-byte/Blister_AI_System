"""Source regression tests; time-variant generated_utc intentionally excluded."""
import json
import unittest
from pathlib import Path
from phase09a_build_jobs import make_jobs

class Phase09AContractTests(unittest.TestCase):
    def setUp(self):
        self.x=json.loads(Path(__file__).with_name('phase09a_detections_demo.json').read_text(encoding='utf-8'))
    def test_source_vector(self):
        result=make_jobs(self.x)
        self.assertEqual(result['jobs'][0]['job_id'],'DEMO_FRAME_001:0')
        self.assertEqual(result['jobs'][0]['center_px'],[170.0,165.0])
        self.assertEqual(result['jobs'][0]['bbox_xyxy'],[100,110,240,220])
        self.assertEqual(result['jobs'][0]['confidence'],0.95)
        self.assertIsNone(result['jobs'][0]['class_code'])
        self.assertIsNone(result['jobs'][0]['world_mm'])
        self.assertIsNone(result['jobs'][0]['encoder_count_at_capture'])
        self.assertIsNone(result['jobs'][0]['protocol_seq'])
        self.assertFalse(result['plc_write_performed'])
        self.assertFalse(result['motion_command_performed'])
    def test_source_queue_capacity_is_report_only(self):
        self.x['detections'] *= 5
        self.assertEqual(make_jobs(self.x)['job_count'],5)
        self.assertTrue(make_jobs(self.x)['queue_overflow'])
    def test_invalid_bbox(self):
        self.x['detections'][0]['bbox_xyxy']=[2,3,1,4]
        with self.assertRaises(ValueError): make_jobs(self.x)
    def test_invalid_confidence(self):
        self.x['detections'][0]['confidence']=1.5
        with self.assertRaises(ValueError): make_jobs(self.x)
    def test_frame_id_required(self):
        del self.x['frame_id']
        with self.assertRaises(ValueError): make_jobs(self.x)

if __name__ == '__main__': unittest.main()
