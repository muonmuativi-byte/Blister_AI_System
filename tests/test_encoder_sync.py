"""SIMULATED clock/source evidence, no hardware or shared clock assumed."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from uuid import uuid5, NAMESPACE_URL
from vision.encoder_sync import associate_capture, diagnostic_rows, object_encoder_displacement


def fixtures():
    event = dict(vision_session_id='sim-vision', tracking_generation='g1', track_id='T00001',
                 observed=True, capture_time=dict(seconds=5., source='SIMULATED_TIME', clock_id='sim-camera'))
    event['object_uid'] = str(uuid5(NAMESPACE_URL, json.dumps(['sim-vision', 'g1', 'T00001'])))
    mapping = dict(vision_session_id='sim-vision', tracking_generation='g1', camera_clock_id='sim-camera',
                   encoder_clock_id='sim-encoder', encoder_epoch='epoch1', scale=1., offset_s=100.,
                   valid_from_s=0., valid_to_s=10., uncertainty_s=.001, evidence_kind='SIMULATED', revision='fixture1')
    samples = [dict(sample_id=str(i), clock_id='sim-encoder', encoder_epoch='epoch1', reset=False,
                    valid=True, coherent=True, evidence_kind='SIMULATED', source_time_s=t,
                    source_age_s=.005, time_uncertainty_s=.001, position_mm=p,
                    raw_position_signed32=int(p*10000)) for i,t,p in [(0,104.9,10.),(1,105.1,12.)]]
    return event,samples,mapping


class EncoderSyncTests(unittest.TestCase):
    def setUp(self):
        guard=patch('socket.socket', side_effect=AssertionError('Network forbidden'))
        guard.start(); self.addCleanup(guard.stop)
        self.event,self.samples,self.mapping=fixtures()

    def run_sync(self):
        return associate_capture(self.event,self.samples,self.mapping,max_gap_s=.5,max_age_s=.02,max_uncertainty_s=.01)

    def test_simulated_alignment_and_machine_block(self):
        before=deepcopy((self.event,self.samples,self.mapping))
        r=self.run_sync()
        self.assertEqual(r['sync_status'],'SIMULATED_ALIGNED')
        self.assertAlmostEqual(r['encoder_at_capture_mm'],11)
        self.assertFalse(r['machine_ready']); self.assertFalse(r['handoff_valid'])
        self.assertIsNone(r['predicted_pick_mm']); self.assertIsNone(r['belt_displacement_mm'])
        self.assertEqual(before,(self.event,self.samples,self.mapping))

    def test_no_clock_mapping(self):
        self.mapping=None
        self.assertEqual(self.run_sync()['sync_status'],'UNSYNCHRONIZED')

    def test_real_status_and_roi_cannot_be_assumed_from_verified_map(self):
        self.mapping['evidence_kind']='VERIFIED'
        self.event['capture_time']['source']='CAPTURE_TIME'
        for s in self.samples:s['evidence_kind']='REAL'
        self.assertEqual(self.run_sync()['reason'],'REAL_ROI_NOT_VERIFIED')
        self.event.update(detection_roi_status='PASS',calibration_roi_status='PASS')
        self.assertEqual(self.run_sync()['reason'],'PLC_SERVO_STATUS_UNVERIFIED')
        for s in self.samples:s.update(cpu_status='STOP',servo_alarm=False,status_verified=True)
        self.assertEqual(self.run_sync()['sync_status'],'UNSYNCHRONIZED')
        for s in self.samples:s.update(cpu_status='RUN',servo_alarm=True)
        self.assertEqual(self.run_sync()['sync_status'],'UNSYNCHRONIZED')

    def test_independent_sessions_and_clock(self):
        for key in ('vision_session_id','tracking_generation','camera_clock_id'):
            old=self.mapping[key]; self.mapping[key]='unrelated'
            self.assertEqual(self.run_sync()['sync_status'],'UNSYNCHRONIZED');self.mapping[key]=old

    def test_uid_reused_in_new_generation(self):
        self.event['tracking_generation']='g2'
        self.assertEqual(self.run_sync()['reason'],'OBJECT_UID_REUSED_OR_MISMATCH')

    def test_inference_not_capture(self):
        self.event['capture_time']['source']='INFERENCE_TIME'
        self.assertEqual(self.run_sync()['reason'],'CAPTURE_TIME_REQUIRED')

    def test_epoch_reset_rollover(self):
        for key,val in [('encoder_epoch','other'),('reset',True)]:
            old=self.samples[1][key];self.samples[1][key]=val
            self.assertEqual(self.run_sync()['sync_status'],'INVALID');self.samples[1][key]=old
        for s,raw in zip(self.samples,[2**31-1,-2**31]):
            s['raw_position_signed32']=raw;s['position_mm']=raw*.0001
        self.assertEqual(self.run_sync()['reason'],'ROLLOVER_OR_RESET_UNRESOLVED')

    def test_unknown_or_stale_encoder_evidence(self):
        for key,val in [('valid',False),('coherent',False),('source_age_s',None),('source_age_s',.1),('source_time_s',None)]:
            old=self.samples[0][key];self.samples[0][key]=val
            self.assertIsNone(self.run_sync()['encoder_at_capture_mm']);self.samples[0][key]=old

    def test_gap_uncertainty_brackets(self):
        self.samples[1]['source_time_s']=106.
        self.assertEqual(self.run_sync()['reason'],'GAP_OR_UNCERTAINTY_EXCEEDED')
        self.samples[1]['source_time_s']=105.1;self.mapping['uncertainty_s']=.1
        self.assertEqual(self.run_sync()['reason'],'GAP_OR_UNCERTAINTY_EXCEEDED')
        self.mapping['uncertainty_s']=.001; self.event['capture_time']['seconds']=5.0999
        self.assertEqual(self.run_sync()['reason'],'UNCERTAINTY_OUTSIDE_BRACKETS')

    def test_missing_brackets_and_expired_mapping(self):
        self.event['capture_time']['seconds']=8.
        self.assertEqual(self.run_sync()['reason'],'MISSING_BRACKETS_NO_EXTRAPOLATION')
        self.event['capture_time']['seconds']=11.
        self.assertEqual(self.run_sync()['reason'],'CLOCK_MAPPING_EXPIRED')

    def test_duplicate_order_and_mixed_evidence(self):
        self.samples.reverse()
        self.assertEqual(self.run_sync()['reason'],'DUPLICATE_OR_NONMONOTONIC_SAMPLE')
        self.samples.reverse();self.samples[0]['evidence_kind']='REAL'
        self.assertIsNone(self.run_sync()['encoder_at_capture_mm'])

    def test_bad_numbers_not_current(self):
        self.mapping['offset_s']=float('nan')
        self.assertEqual(self.run_sync()['reason'],'INVALID_CLOCK_MAPPING')
        self.event['observed']=False
        self.assertEqual(self.run_sync()['reason'],'OBJECT_NOT_CURRENT')

    def test_diagnostic_conversion_preserves_unknown(self):
        row=dict(clock_id='real-session',sample_index=0,sample_age=None,position_mm=1.,raw_position_signed32=10000,
                 encoder_epoch=None,reset=False,coherent=False,validity=False,request_start=1.,request_end=1.01)
        converted=diagnostic_rows([row])[0]
        self.assertIsNone(converted['source_time_s']);self.assertIsNone(converted['encoder_epoch'])
        self.assertFalse(converted['valid'])

    def test_object_motor_delta_signed_and_duplicate_rejected(self):
        later = deepcopy(self.event)
        later['capture_time']['seconds'] = 5.05
        policy = dict(max_gap_s=.5, max_age_s=.02, max_uncertainty_s=.01)
        for sign in (1, -1):
            samples = deepcopy(self.samples)
            for row in samples:
                row['position_mm'] *= sign
                row['raw_position_signed32'] *= sign
            result = object_encoder_displacement(self.event, later, samples, self.mapping, **policy)
            self.assertAlmostEqual(result['motor_displacement_mm'], .5*sign)
            self.assertIsNone(result['belt_displacement_mm'])
        result = object_encoder_displacement(self.event, self.event, self.samples, self.mapping, **policy)
        self.assertIsNone(result['motor_displacement_mm'])
        later['tracking_generation'] = 'other'
        result = object_encoder_displacement(self.event, later, self.samples, self.mapping, **policy)
        self.assertIsNone(result['motor_displacement_mm'])

    def test_object_delta_no_map_stays_unsynchronized(self):
        result = object_encoder_displacement(self.event, self.event, self.samples, None,
            max_gap_s=.5, max_age_s=.02, max_uncertainty_s=.01)
        self.assertEqual(result['sync_status'], 'UNSYNCHRONIZED')
        self.assertIsNone(result['motor_displacement_mm'])


if __name__=='__main__':
    unittest.main()
