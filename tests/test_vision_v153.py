"""SIMULATED failure geometries from real audit; no invented real measurements."""
import unittest
from vision.tracking import MultiObjectTracker,TrackingConfig
from test_vision_tracking import detection


class MultiAcceptanceTests(unittest.TestCase):
    def tracker(self):
        return MultiObjectTracker(session_id='SIMULATED',setup_id='S',calibration_id='C',
            config=TrackingConfig(expiry_s=.9,recovery_grace_s=.3))

    def step(self,tr,t,ds):
        return tr.update(ds,frame_id=str(t),timestamp_s=t,time_source='SIMULATED_TIME',clock_id='sim',
                         image_size_px=[1280,960],setup_id='S',calibration_id='C')

    def parent(self,x=600,y=700,w=700,h=400):
        return dict(detection(x,y,w,h,roi='REJECT'),class_name='blister_partial')

    def test_nested_current_parent_does_not_create_uid_for_pocket_sized_box(self):
        tr=self.tracker();large=self.parent();small=dict(self.parent(500,750,80,110),class_name='blister_full')
        for ds in ([large,small],[small,large]):
            tr=self.tracker();r=self.step(tr,0,ds)
            self.assertEqual(sum(d['reason']=='NEW_TRACK' for d in r['detections']),1)
            child=next(d for d in r['detections'] if d['detection']['bbox_xyxy_px']==small['bbox_xyxy_px'])
            self.assertIsNone(child['track_id']);self.assertEqual(child['reason'],'NESTED_PARENT_HYPOTHESIS_DEFERRED')

    def test_recent_lost_parent_suppresses_new_nested_id_without_forced_match(self):
        tr=self.tracker();self.step(tr,0,[self.parent()]);self.step(tr,.1,[self.parent()])
        r=self.step(tr,.3,[self.parent(500,750,80,110)])
        self.assertIsNone(r['detections'][0]['track_id']);self.assertEqual(r['active_tracks'][0]['state'],'LOST')
        self.assertIsNone(r['active_tracks'][0]['board_projection_mm'])

    def test_two_established_independent_tracks_not_removed_by_nesting_guard(self):
        tr=self.tracker()
        for t in (0,.1):self.step(tr,t,[self.parent(400,400,400,300),self.parent(680,400,80,80)])
        r=self.step(tr,.2,[self.parent(430,400,600,350),self.parent(650,400,80,80)])
        self.assertEqual({d['track_id'] for d in r['detections']},{'T00001','T00002'})

    def test_first_two_points_do_not_create_unreliable_velocity(self):
        tr=self.tracker();self.step(tr,0,[self.parent(600)]);self.step(tr,.1,[self.parent(625)])
        self.assertEqual(tr._tracks['T00001']['velocity'],[0,0])

    def test_grace_requires_strong_geometry_and_does_not_widen_gate(self):
        tr=self.tracker();self.step(tr,0,[self.parent()]);self.step(tr,.1,[self.parent()])
        r=self.step(tr,1.15,[self.parent(605)])
        self.assertEqual(r['detections'][0]['track_id'],'T00001')
        self.assertEqual(r['config']['gate_px'],100)
        tr=self.tracker();self.step(tr,0,[self.parent()]);self.step(tr,.1,[self.parent()])
        r=self.step(tr,1.15,[self.parent(w=420,h=250)])
        self.assertTrue(all(d['track_id']!='T00001' for d in r['detections']))
        self.assertIn('RECOVERY_GRACE_GEOMETRY',r['association_diagnostics'][0]['nearest_candidate']['gate_failures'])

    def test_grace_ends_and_does_not_apply_to_tentative(self):
        tr=self.tracker();self.step(tr,0,[self.parent()]);self.step(tr,.1,[self.parent()])
        r=self.step(tr,1.31,[self.parent()]);self.assertEqual(r['detections'][0]['track_id'],'T00002')
        self.assertEqual(len(r['expired_tracks']),1)
        tr=self.tracker();self.step(tr,0,[self.parent()])
        r=self.step(tr,.95,[self.parent()]);self.assertEqual(r['detections'][0]['track_id'],'T00002')

    def test_real_two_parent_geometry_not_merged(self):
        tr=self.tracker()
        for i in range(15):
            r=self.step(tr,i*.1,[self.parent(600,350-i*8,700,300),self.parent(550,780-i*8,700,300)])
            self.assertEqual(len({d['track_id'] for d in r['detections']}),2)
        self.assertEqual(r['confirmed_tracks_total'],2)

    def test_far_object_cannot_recover_even_in_grace(self):
        tr=self.tracker();self.step(tr,0,[self.parent(400,400,200,100)]);self.step(tr,.1,[self.parent(400,400,200,100)])
        r=self.step(tr,1.1,[self.parent(800,400,200,100)])
        self.assertEqual(r['detections'][0]['track_id'],'T00002')


if __name__=='__main__':unittest.main()
