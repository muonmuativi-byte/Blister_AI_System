"""SIMULATED TEST CASES; no physical identity or motion acceptance claims."""
from copy import deepcopy
import unittest

from vision.tracking import MultiObjectTracker, TrackingConfig
from vision.object_contract import DiagnosticCrossing
from vision.model_profiles import ambiguous_parents
from scripts.verify_stable_tracking import cadence_indices
from test_vision_tracking import detection


class StableTrackingTests(unittest.TestCase):
    def tracker(self,**config):
        return MultiObjectTracker(session_id='SIMULATED',setup_id='S',calibration_id='C',config=TrackingConfig(**config))

    def step(self,tr,t,ds):
        return tr.update(ds,frame_id=str(t),timestamp_s=t,time_source='SIMULATED_TIME',clock_id='test',
                         image_size_px=[1280,960],setup_id='S',calibration_id='C')

    def obs(self,parents):
        blocked=ambiguous_parents(parents);indices=[i for i in range(len(parents)) if i not in blocked]
        return dict(parent_candidates=parents,blisters=[parents[i] for i in indices],parent_indices=indices,
                    unresolved_blisters=[parents[i] for i in blocked],pockets=[],raw_detections=deepcopy(parents))

    def parent(self,x=300,name='blister_full'):
        return dict(detection(x),class_name=name)

    def test_robust_velocity_rejects_bbox_jitter_without_wider_gate(self):
        for robust,expected in [(False,2),(True,1)]:
            tr=self.tracker(robust_velocity=robust)
            for t,x in [(0,300),(.1,300),(.2,300),(.3,300),(.4,320),(.9,300)]:
                result=self.step(tr,t,[detection(x)])
            self.assertEqual(len(tr._tracks),expected)
            self.assertEqual(result['config']['gate_px'],100)

    def test_label_change_does_not_reset_uid_track(self):
        tr=self.tracker()
        for i,name in enumerate(['blister_full','blister_partial','blister_full']):
            r=self.step(tr,i*.1,[self.parent(300+i*5,name)])
            self.assertEqual(r['detections'][0]['track_id'],'T00001')

    def test_temporal_overlap_preserves_both_evidences_and_raw(self):
        tr=self.tracker();self.step(tr,0,[self.parent()]);self.step(tr,.1,[self.parent()])
        obs=self.obs([self.parent(),self.parent(301,'blister_partial')]);original=deepcopy(obs)
        value=tr.resolve_parents(obs,.2)
        self.assertEqual(obs,original);self.assertEqual(value['raw_detections'],original['raw_detections'])
        self.assertEqual(len(value['blisters']),1)
        self.assertEqual(len(value['blisters'][0]['parent_detection_evidence']),2)
        self.assertEqual(self.step(tr,.2,value['blisters'])['detections'][0]['track_id'],'T00001')

    def test_new_overlap_has_no_temporal_proof_remains_ambiguous(self):
        obs=self.tracker().resolve_parents(self.obs([self.parent(),self.parent(301,'blister_partial')]),0)
        self.assertEqual(obs['blisters'],[]);self.assertEqual(len(obs['unresolved_blisters']),2)

    def test_two_close_physical_candidates_not_merged(self):
        tr=self.tracker()
        for t in (0,.1):self.step(tr,t,[self.parent(300),self.parent(330,'blister_partial')])
        value=tr.resolve_parents(self.obs([self.parent(301),self.parent(331,'blister_partial')]),.2)
        r=self.step(tr,.2,value['blisters'])
        self.assertEqual({d['track_id'] for d in r['detections']},{'T00001','T00002'})
        self.assertEqual(value['parent_resolution_diagnostics'],[])

    def test_competing_track_prevents_temporal_fusion(self):
        tr=self.tracker()
        for t in (0,.1):self.step(tr,t,[self.parent(290),self.parent(310)])
        value=tr.resolve_parents(self.obs([self.parent(),self.parent(301,'blister_partial')]),.2)
        self.assertEqual(value['blisters'],[])

    def test_gap_recovery_and_expiry_900ms(self):
        tr=self.tracker(expiry_s=.9)
        self.step(tr,0,[detection(300)]);self.step(tr,.1,[detection(305)])
        for t in (.2,.3,.4):self.step(tr,t,[])
        self.assertEqual(self.step(tr,.76,[detection(338)])['detections'][0]['track_id'],'T00001')
        r=self.step(tr,1.7,[detection(380)])
        self.assertEqual(r['detections'][0]['track_id'],'T00002')
        self.assertEqual(len(r['expired_tracks']),1)

    def test_slow_cadence_uses_real_timestamps_not_frame_index(self):
        rows=[dict(timestamp_s=i/32) for i in range(64)]
        idx=cadence_indices(rows,1/11)
        self.assertLess(len(idx),30);self.assertEqual(len(idx),len(set(idx)))
        tr=self.tracker()
        for i in idx:
            t=rows[i]['timestamp_s'];r=self.step(tr,t,[detection(300+50*t)])
        self.assertEqual(r['confirmed_tracks_total'],1)
        self.assertAlmostEqual(tr._tracks['T00001']['velocity'][0],50)


class CrossingTests(unittest.TestCase):
    def setUp(self):
        self.line=DiagnosticCrossing(y_px=700,direction=-1,roi_bounds=[95,110,1210,958])

    def obj(self,t,y,uid='one',generation='g1',state='CONFIRMED'):
        return dict(vision_session_id='SIM',tracking_generation=generation,object_uid=uid,
            observed=True,track_state=state,position=dict(pixel=[400,y]),detection_roi_status='PASS',reasons=[],
            capture_time=dict(seconds=t,source='SIMULATED_TIME',clock_id='camera'))

    def test_one_crossing_after_short_loss_no_recount(self):
        self.assertEqual(self.line.update([self.obj(0,730)]),[])
        event=self.line.update([self.obj(.2,680)])
        self.assertEqual(len(event),1);self.assertFalse(event[0]['machine_ready'])
        for t,y in [(.3,740),(.4,680)]:self.assertEqual(self.line.update([self.obj(t,y)]),[])

    def test_two_objects_independent_and_generation_scoped(self):
        for uid in ('one','two'):
            self.line.update([self.obj(0,730,uid)])
            self.assertEqual(len(self.line.update([self.obj(.1,680,uid)])),1)
        self.line.update([self.obj(0,730,generation='g2')])
        self.assertEqual(len(self.line.update([self.obj(.1,680,generation='g2')])),1)

    def test_tentative_large_gap_or_wrong_direction_never_cross(self):
        self.line.update([self.obj(0,730,state='TENTATIVE')])
        self.assertEqual(self.line.update([self.obj(.1,680)]),[])
        self.line.update([self.obj(.2,730)])
        self.assertEqual(self.line.update([self.obj(1,680)]),[])

    def test_roi_reject_and_invalid_clock_do_not_emit(self):
        self.line.update([self.obj(0,730)])
        obj=self.obj(.1,680);obj['detection_roi_status']='REJECT'
        self.assertEqual(self.line.update([obj]),[])
        obj=self.obj(.2,680);obj['capture_time']['clock_id']='other'
        self.assertEqual(self.line.update([obj]),[])


if __name__=='__main__':unittest.main()
