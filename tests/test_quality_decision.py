"""Synthetic quality rules only; these tests do not measure physical accuracy."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from uuid import uuid4

from gateway.job_candidates import JobCandidateAdapter, attach_quality_result
from gateway.job_gateway import LifecycleLedger, MailboxWriterOwner, OfflineJobGateway
from gateway.plc.result_mailbox import MailboxWriter, Sender
from gateway.plc.result_mailbox_sim import SimulatedMailbox
from scripts.quality_decisions import export_quality
from test_job_candidates import frame
from vision.job_observation import VisionObservationAdapter
from vision.quality_decision import InspectionDecisionGate, QualityDecisionEngine, QualityRecipe
from vision.product_recipe import load_recipe, save_approved_recipe, save_recipe_draft
from vision.quality_ground_truth import validate_ground_truth_record


def recipe():
    return dict(schema_version='vision-quality-recipe/v1', recipe_id='SYNTHETIC-TEST-ONLY',
        revision='TEST-R1', approval_status='APPROVED', model_profile='V1_BLISTER_POCKET',
        expected_pocket_count=2,
        pocket_slots=[dict(slot_id='A', center_normalized=[.25,.5]),
                      dict(slot_id='B', center_normalized=[.75,.5])],
        decision_policy=dict(min_consistent_frames=2, min_detection_confidence=.7,
                             slot_match_tolerance_normalized=.2),
        class_mapping=dict(blister_full='EVIDENCE_ONLY', blister_partial='BROKEN', pocket_empty='MISSING',
                           pocket_wrong='WRONG_MODEL', pocket_ok='OK'),
        class_semantics=dict(pocket_wrong='WRONG_MODEL_OPERATOR_VALIDATED'))


def recipe_document(status='PROPOSED'):
    value=recipe(); value.update(approval_status=status,
        product_identity=dict(product_code=None,status='OPERATOR_APPROVAL_REQUIRED'),
        model_identity=dict(profile='V1_BLISTER_POCKET',sha256='a'*64),
        review_status=dict(production_release='BLOCKED'), source_evidence=dict(source='TEST_FIXTURE'),
        approval=dict(approved_by=None,approved_at_utc=None,approval_evidence=None))
    return value


def affine_recipe():
    slots=[]
    for row,y in enumerate((.3,.7),1):
        for col,x in enumerate((.1,.3,.5,.7,.9),1):
            slots.append(dict(slot_id=f'R{row}C{col}',center_normalized=[x,y]))
    value=recipe()
    value.update(revision='TEST-AFFINE-2X5',expected_pocket_count=10,pocket_slots=slots,
                 slot_registration=dict(policy='PARENT_LOCAL_AFFINE_2X5',rows=2,columns=5,
                    requires_exact_pocket_count=True,max_residual_normalized=.015))
    value['decision_policy'].update(min_consistent_frames=2,
                                    slot_match_tolerance_normalized=.015)
    return value


def affine_observation(t=0, *, missing=False, extra=False, parent_bbox=(100,100,500,300)):
    x1,y1,x2,y2=parent_bbox; width=x2-x1; height=y2-y1
    pockets=[]
    for row,y in enumerate((.3,.7),1):
        for col,x in enumerate((.1,.3,.5,.7,.9),1):
            if missing and row == 2 and col == 5:
                continue
            # A bounded affine pose/deformation in parent-normalized space.  The
            # expected grid no longer fits by fixed nearest-centre distance, but
            # the 2x5 topology remains unchanged.
            observed_x=.04 + .92*x + .035*y
            observed_y=.06 - .025*x + .84*y
            cx=x1+observed_x*width; cy=y1+observed_y*height
            pockets.append(dict(class_name='pocket_ok',confidence=.9,parent_track_id='T1',
                ownership_status='ASSIGNED',bbox_xyxy_px=[cx-5,cy-5,cx+5,cy+5]))
    if extra:
        pockets.append(dict(class_name='pocket_ok',confidence=.9,parent_track_id='T1',
            ownership_status='ASSIGNED',bbox_xyxy_px=[x1+.5*width-5,y1+.5*height-5,
                                                       x1+.5*width+5,y1+.5*height+5]))
    return dict(vision_session_id='S',tracking_generation='G',object_uid='U',track_id='T1',
        parent_class='blister_full',parent_confidence=.9,bbox_xyxy=list(parent_bbox),
        pocket_evidence=pockets,calibration_roi_status='REJECT',detection_roi_status='PASS',
        bbox_inside_detection_roi=True,image_clipping_status='NO_BBOX_EDGE_CONTACT',
        center_px=[(x1+x2)/2,(y1+y2)/2],camera_block_id=int(t)+1,
        capture_time=dict(frame_id=str(t),seconds=t,clock_id='C',raw_camera_ticks=int(t)+1,
                          source='CAPTURE_TIME'),
        timing=dict(status='WITHIN_HOST_AGE_LIMIT',freshness_valid=True),
        metadata=dict(source='TEST_FIXTURE'))


def observation(t=0, labels=('pocket_ok','pocket_ok'), parent='blister_full', confidences=(.9,.9)):
    pockets=[]
    for x, label, confidence in zip((20,70), labels, confidences):
        pockets.append(dict(class_name=label, confidence=confidence, parent_track_id='T1',
            ownership_status='ASSIGNED', bbox_xyxy_px=[x,40,x+10,60]))
    return dict(vision_session_id='S', tracking_generation='G', object_uid='U', track_id='T1',
        parent_class=parent, parent_confidence=.9, bbox_xyxy=[0,0,100,100], pocket_evidence=pockets,
        calibration_roi_status='REJECT', detection_roi_status='PASS',
        bbox_inside_detection_roi=True, image_clipping_status='NO_BBOX_EDGE_CONTACT',
        center_px=[50, 80-t*10], camera_block_id=int(t)+1,
        capture_time=dict(frame_id=str(t), seconds=t, clock_id='C', raw_camera_ticks=int(t)+1,
            source='CAPTURE_TIME'),
        timing=dict(status='WITHIN_HOST_AGE_LIMIT', freshness_valid=True),
        metadata=dict(source='TEST_FIXTURE'))


def audit(**updates):
    value=dict(unresolved_blisters=[], unlinked_pockets=0, pocket_ownership_counts={'ASSIGNED':2})
    value.update(updates); return value


class QualityDecisionTests(unittest.TestCase):
    def decide(self, observations):
        engine=QualityDecisionEngine(recipe())
        for item in observations: engine.consume(item, frame_audit=audit())
        return engine.finalize(('S','G','U'))

    def test_no_recipe_is_unknown_and_blister_full_never_ok(self):
        engine=QualityDecisionEngine(); engine.consume(observation(), frame_audit=audit())
        result=engine.finalize(('S','G','U'))
        self.assertEqual((result['quality_label'],result['class_code'],result['quality_valid']), ('UNKNOWN',0,False))
        self.assertEqual(result['rejection_reason'],'RECIPE_NOT_APPROVED')

    def test_ok_requires_all_registered_slots_and_temporal_support(self):
        result=self.decide([observation(1),observation(2)])
        self.assertEqual((result['quality_label'],result['class_code'],result['quality_valid']), ('OK',1,True))
        self.assertEqual(result['recipe_revision'],'TEST-R1')

    def test_affine_2x5_registration_preserves_slot_identity_across_parent_geometry(self):
        engine=QualityDecisionEngine(affine_recipe())
        first=engine.consume(affine_observation(1,parent_bbox=(100,100,500,300)),
                             frame_audit=audit(pocket_ownership_counts={'ASSIGNED':10}))
        second=engine.consume(affine_observation(2,parent_bbox=(180,70,700,360)),
                              frame_audit=audit(pocket_ownership_counts={'ASSIGNED':10}))
        self.assertEqual((first['status'],second['status']),('EVIDENCE_ACCEPTED','EVIDENCE_ACCEPTED'))
        result=engine.finalize(('S','G','U'))
        self.assertEqual((result['quality_label'],result['quality_valid']),('OK',True))
        self.assertEqual(set(result['evidence']['slot_evidence']),
                         {f'R{row}C{col}' for row in (1,2) for col in range(1,6)})
        registrations=result['evidence']['registration_diagnostics']
        self.assertEqual([item['reason'] for item in registrations],['PASS','PASS'])
        self.assertTrue(all(item['max_residual'] <= .015 for item in registrations))

    def test_affine_2x5_missing_detection_is_unknown_not_empty(self):
        engine=QualityDecisionEngine(affine_recipe())
        status=engine.consume(affine_observation(1,missing=True),
            frame_audit=audit(pocket_ownership_counts={'ASSIGNED':9}))['status']
        self.assertEqual(status,'FRAME_REJECTED_INCOMPLETE_SLOT_VISIBILITY')
        result=engine.finalize(('S','G','U'))
        self.assertEqual((result['quality_label'],result['quality_valid']),('UNKNOWN',False))
        self.assertEqual(result['rejection_reason'],'INSUFFICIENT_COMPLETE_VISIBLE_FRAMES')

    def test_affine_2x5_extra_detection_fails_closed(self):
        engine=QualityDecisionEngine(affine_recipe())
        status=engine.consume(affine_observation(1,extra=True),
            frame_audit=audit(pocket_ownership_counts={'ASSIGNED':11}))['status']
        self.assertEqual(status,'FRAME_REJECTED_DUPLICATE_SLOT')
        result=engine.finalize(('S','G','U'))
        self.assertEqual(result['evidence']['registration_diagnostics'][0]['reason'],
                         'EXTRA_OR_DUPLICATE_POCKET_DETECTIONS')
        self.assertFalse(result['quality_valid'])

    def test_explicit_empty_wrong_and_partial_map_separately(self):
        cases=[(('pocket_ok','pocket_empty'),'blister_full','MISSING',2),
               (('pocket_ok','pocket_wrong'),'blister_full','WRONG_MODEL',4),
               (('pocket_ok','pocket_ok'),'blister_partial','BROKEN',3)]
        for labels,parent,expected,code in cases:
            with self.subTest(expected=expected):
                result=self.decide([observation(1,labels,parent),observation(2,labels,parent)])
                self.assertEqual((result['quality_label'],result['class_code']), (expected,code))

    def test_partial_parent_does_not_require_intact_slot_completeness(self):
        engine=QualityDecisionEngine(recipe())
        for t in (1,2):
            status=engine.consume(observation(t,('pocket_ok',),parent='blister_partial'),
                                  frame_audit=audit())['status']
            self.assertEqual(status,'FRAME_REJECTED_INCOMPLETE_SLOT_VISIBILITY')
        result=engine.finalize(('S','G','U'))
        self.assertEqual((result['quality_label'],result['class_code']),('BROKEN',3))

    def test_five_sample_fixture_keeps_two_ok_uids_distinct(self):
        cases=[('U-OK-1',('pocket_ok','pocket_ok'),'blister_full','OK'),
               ('U-OK-2',('pocket_ok','pocket_ok'),'blister_full','OK'),
               ('U-MISSING',('pocket_ok','pocket_empty'),'blister_full','MISSING'),
               ('U-BROKEN',('pocket_ok',),'blister_partial','BROKEN'),
               ('U-WRONG',('pocket_ok','pocket_wrong'),'blister_full','WRONG_MODEL')]
        results={}
        for uid,labels,parent,expected in cases:
            engine=QualityDecisionEngine(recipe())
            for t in (1,2):
                item=observation(t,labels,parent); item['object_uid']=uid
                engine.consume(item,frame_audit=audit())
            results[uid]=engine.finalize(('S','G',uid))
            self.assertEqual(results[uid]['quality_label'],expected)
        self.assertEqual(len({r['finalization']['identity'] for r in results.values()}),5)

    def test_absent_or_occluded_slot_is_unknown_not_missing(self):
        engine=QualityDecisionEngine(recipe())
        for t in (1,2,3):
            status=engine.consume(observation(t,('pocket_ok',)), frame_audit=audit())['status']
            self.assertEqual(status,'FRAME_REJECTED_INCOMPLETE_SLOT_VISIBILITY')
        result=engine.finalize(('S','G','U'))
        self.assertEqual(result['quality_label'],'UNKNOWN')
        self.assertEqual(result['rejection_reason'],'INSUFFICIENT_COMPLETE_VISIBLE_FRAMES')

    def test_ambiguous_low_confidence_and_duplicate_slot_fail_closed(self):
        engine=QualityDecisionEngine(recipe())
        self.assertEqual(engine.consume(observation(1), frame_audit=audit(unlinked_pockets=1))['status'],
                         'FRAME_REJECTED_AMBIGUOUS')
        self.assertEqual(engine.consume(observation(2,confidences=(.6,.9)), frame_audit=audit())['status'],
                         'FRAME_REJECTED_LOW_POCKET_CONFIDENCE')
        dup=observation(3); dup['pocket_evidence'][1]['bbox_xyxy_px']=[22,40,32,60]
        self.assertEqual(engine.consume(dup,frame_audit=audit())['status'],'FRAME_REJECTED_DUPLICATE_SLOT')
        self.assertFalse(engine.finalize(('S','G','U'))['quality_valid'])

    def test_conflicting_stable_defects_are_unknown(self):
        result=self.decide([observation(1,('pocket_empty','pocket_wrong')),
                            observation(2,('pocket_empty','pocket_wrong'))])
        self.assertEqual(result['quality_label'],'UNKNOWN')
        self.assertEqual(result['rejection_reason'],'CONFLICTING_QUALITY_EVIDENCE')

    def test_one_final_result_per_uid_is_immutable(self):
        engine=QualityDecisionEngine(recipe())
        engine.consume(observation(1),frame_audit=audit()); engine.consume(observation(2),frame_audit=audit())
        first=engine.finalize(('S','G','U'))
        late=engine.consume(observation(3,('pocket_wrong','pocket_wrong')),frame_audit=audit())
        self.assertEqual(late['status'],'FINAL_ALREADY_COMMITTED')
        self.assertEqual(late['quality_result'],first)

    def test_calibration_roi_is_independent_and_visibility_is_explicit(self):
        engine=QualityDecisionEngine(recipe())
        for t in (1,2):
            self.assertEqual(engine.consume(observation(t),frame_audit=audit())['status'],
                             'EVIDENCE_ACCEPTED')
        result=engine.finalize(('S','G','U'))
        self.assertEqual(result['quality_label'],'OK')
        clipped=observation(3); clipped['image_clipping_status']='POSSIBLE_AT_IMAGE_EDGE'
        other=QualityDecisionEngine(recipe())
        self.assertEqual(other.consume(clipped,frame_audit=audit())['status'],
                         'FRAME_REJECTED_PARTIAL_VISIBILITY')

    def test_slot_flicker_preserves_evidence_and_conflict_is_unknown(self):
        engine=QualityDecisionEngine(recipe())
        for t,labels in ((1,('pocket_ok','pocket_ok')),(2,('pocket_ok','pocket_ok')),
                         (3,('pocket_ok','pocket_wrong')),(4,('pocket_ok','pocket_wrong'))):
            engine.consume(observation(t,labels),frame_audit=audit())
        result=engine.finalize(('S','G','U'))
        self.assertEqual(result['quality_label'],'UNKNOWN')
        self.assertEqual(len(result['evidence']['slot_evidence']['B']),4)
        self.assertEqual(result['rejection_reason'],'CONFLICTING_QUALITY_EVIDENCE')

    def test_final_result_has_traceable_identity_and_rejects_changed_context(self):
        engine=QualityDecisionEngine(recipe())
        for t in (1,2): engine.consume(observation(t),frame_audit=audit())
        context=dict(trigger='OFFLINE_SIMULATOR',gate_id='SIM-GATE',candidate_id='C1',
                     position_anchor={'frame_id':'2'})
        result=engine.finalize(('S','G','U'),finalization_context=context)
        self.assertTrue(result['immutable'])
        self.assertEqual(result['finalization']['candidate_id'],'C1')
        self.assertEqual(result['evidence_frame_range']['first']['frame_id'],'1')
        self.assertEqual(result['representative_frame']['image_provenance']['status'],
                         'FRAME_IMAGE_NOT_PERSISTED')
        self.assertEqual(engine.finalize(('S','G','U'),finalization_context=context),result)
        changed=dict(context,candidate_id='C2')
        with self.assertRaisesRegex(ValueError,'different context'):
            engine.finalize(('S','G','U'),finalization_context=changed)

    def test_replay_after_restart_recreates_same_dedup_identity(self):
        context=dict(trigger='OFFLINE_SIMULATOR',gate_id='SIM-GATE',candidate_id='C1',
                     position_anchor={'frame_id':'2'})
        results=[]
        for _ in range(2):
            engine=QualityDecisionEngine(recipe())
            for t in (1,2): engine.consume(observation(t),frame_audit=audit())
            results.append(engine.finalize(('S','G','U'),finalization_context=context))
        self.assertEqual(results[0]['finalization']['dedup_key'],
                         results[1]['finalization']['dedup_key'])
        self.assertEqual(results[0]['quality_label'],results[1]['quality_label'])

    def test_decision_gate_crosses_once_and_gap_rearms(self):
        config=dict(schema_version='inspection-decision-gate/v1',gate_id='SYNTHETIC-GATE',
            approval_status='PROPOSED',axis='y',coordinate_px=50,direction=-1,
            hysteresis_px=5,max_gap_s=2)
        gate=InspectionDecisionGate(config)
        before=observation(1); before['center_px']=[50,70]
        after=observation(2); after['center_px']=[50,40]
        self.assertIsNone(gate.observe(before))
        event=gate.observe(after)
        self.assertEqual(event['trigger'],'DECISION_GATE_CROSSED')
        self.assertIsNone(gate.observe(dict(after,capture_time=dict(after['capture_time'],
            frame_id='3',seconds=3,raw_camera_ticks=3))))

    def test_decision_gate_blocks_unknown_or_changed_timebase(self):
        config=dict(schema_version='inspection-decision-gate/v1',gate_id='SYNTHETIC-GATE',
            approval_status='PROPOSED',axis='y',coordinate_px=50,direction=-1,
            hysteresis_px=5,max_gap_s=2)
        gate=InspectionDecisionGate(config)
        before=observation(1); before['center_px']=[50,70]
        before['timing']={'status':'TIMING_UNKNOWN','freshness_valid':False}
        self.assertIsNone(gate.observe(before))
        self.assertEqual(gate.blocked_reason(('S','G','U')),'TIMING_NOT_TRUSTWORTHY')
        armed=observation(2); armed['center_px']=[50,70]
        self.assertIsNone(gate.observe(armed))
        changed=observation(3); changed['center_px']=[50,40]
        changed['capture_time']['clock_id']='OTHER'
        self.assertIsNone(gate.observe(changed))
        self.assertFalse(gate.emitted(('S','G','U')))
        self.assertEqual(gate.blocked_reason(('S','G','U')),'CAPTURE_CLOCK_CHANGED')

    def test_decision_gate_cannot_cross_on_clipped_parent(self):
        config=dict(schema_version='inspection-decision-gate/v1',gate_id='SYNTHETIC-GATE',
            approval_status='PROPOSED',axis='y',coordinate_px=50,direction=-1,
            hysteresis_px=5,max_gap_s=2)
        gate=InspectionDecisionGate(config)
        before=observation(1); before['center_px']=[50,70]
        self.assertIsNone(gate.observe(before))
        clipped=observation(2); clipped['center_px']=[50,40]
        clipped['image_clipping_status']='POSSIBLE_AT_IMAGE_EDGE'
        self.assertIsNone(gate.observe(clipped))
        self.assertFalse(gate.emitted(('S','G','U')))
        self.assertEqual(gate.blocked_reason(('S','G','U')),
                         'PARENT_NOT_FULLY_VISIBLE_AT_GATE')

    def test_draft_wrong_evidence_is_not_defaulted_to_wrong_model(self):
        draft=recipe(); draft['approval_status']='PROPOSED'
        engine=QualityDecisionEngine(QualityRecipe(draft,allow_unapproved=True),diagnostic_only=True)
        for t in (1,2):
            engine.consume(observation(t,('pocket_ok','pocket_wrong')),frame_audit=audit())
        result=engine.finalize(('S','G','U'))
        self.assertEqual(result['quality_label'],'UNKNOWN')
        self.assertEqual(result['diagnostic']['proposed_label'],'UNKNOWN')
        self.assertEqual(result['diagnostic']['reason'],'POCKET_WRONG_SEMANTICS_NOT_APPROVED')

    def test_recipe_validation_rejects_unapproved_count_and_mapping(self):
        for mutate in (lambda r:r.update(approval_status='PROPOSED'),
                       lambda r:r.update(expected_pocket_count=10),
                       lambda r:r['class_mapping'].update(pocket_empty='OK'),
                       lambda r:r.pop('class_semantics')):
            value=recipe(); mutate(value)
            with self.assertRaises(ValueError): QualityRecipe(value)

    def test_draft_recipe_loads_only_for_diagnostic_and_keeps_official_unknown(self):
        root=Path('.runtime/quality_decision/tests')/uuid4().hex; root.mkdir(parents=True)
        path=root/'draft.json'; save_recipe_draft(path,recipe_document())
        with self.assertRaisesRegex(ValueError,'approval'):
            load_recipe(path,usage='production')
        draft=load_recipe(path,usage='diagnostic')
        engine=QualityDecisionEngine(draft,diagnostic_only=True)
        engine.consume(observation(1),frame_audit=audit());engine.consume(observation(2),frame_audit=audit())
        result=engine.finalize(('S','G','U'))
        self.assertEqual((result['quality_label'],result['class_code'],result['quality_valid']),('UNKNOWN',0,False))
        self.assertEqual(result['diagnostic']['proposed_label'],'OK')
        self.assertFalse(result['diagnostic']['production_release_allowed'])
        with self.assertRaises(FileExistsError): save_recipe_draft(path,recipe_document())

    def test_exporter_refuses_draft_in_production_mode_before_creating_output(self):
        root=Path('.runtime/quality_decision/tests')/uuid4().hex; root.mkdir(parents=True)
        source=root/'frames.jsonl'; source.write_text(json.dumps(frame())+'\n',encoding='utf-8')
        draft=root/'draft.json'; save_recipe_draft(draft,recipe_document())
        output=root/'must-not-exist'
        with self.assertRaisesRegex(ValueError,'approval'):
            export_quality(source,output,recipe_path=draft)
        self.assertFalse(output.exists())

    def test_ground_truth_contract_accepts_real_uid_and_rejects_synthetic_or_unreviewed(self):
        value=dict(schema_version='vision-quality-ground-truth/v1',source='REAL_LIVE',
            vision_session_id='S',tracking_generation='G',object_uid='U',recipe_revision='R1',
            reviewed_by='operator',reviewed_at_utc='2026-10-29T00:00:00Z',
            review_disposition='ACCEPT_FOR_VALIDATION',quality_label='OK',
            defect_notes='All registered pockets physically inspected and present.',
            evidence=dict(frames_sha256='a'*64,frame_ids=['1','2']))
        self.assertEqual(validate_ground_truth_record(value),value)
        for mutate in (lambda x:x.update(source='TEST_FIXTURE'),
                       lambda x:x.update(quality_label=None),
                       lambda x:x.update(reviewed_by='')):
            bad=deepcopy(value);mutate(bad)
            with self.assertRaises(ValueError):validate_ground_truth_record(bad)

    def test_approved_recipe_writer_requires_complete_operator_record(self):
        root=Path('.runtime/quality_decision/tests')/uuid4().hex;root.mkdir(parents=True)
        value=recipe_document('APPROVED')
        with self.assertRaisesRegex(ValueError,'approval'):
            save_approved_recipe(root/'approved.json',value)
        value['approval']=dict(approved_by='operator',approved_at_utc='2026-10-29T00:00:00Z',
                               approval_evidence='signed-review-record')
        save_approved_recipe(root/'approved.json',value)
        self.assertEqual(load_recipe(root/'approved.json',usage='production').approval_status,'APPROVED')

    def test_candidate_view_preserves_base_and_motion_gates(self):
        candidate=JobCandidateAdapter().consume(frame())['candidates'][0]
        result=self.decide([observation(1),observation(2)])
        result.update(vision_session_id=candidate['vision_session_id'],
                      tracking_generation=candidate['tracking_generation'], object_uid=candidate['object_uid'])
        original=deepcopy(candidate); view=attach_quality_result(candidate,result)
        self.assertEqual(candidate,original)
        self.assertTrue(view['quality_valid']); self.assertFalse(view['eligible_for_motion'])
        self.assertFalse(view['coordinates_valid']); self.assertFalse(view['encoder_snapshot_valid'])

    def test_gateway_records_quality_but_never_queues_or_calls_mailbox(self):
        root=Path('.runtime/quality_decision/tests')/uuid4().hex; root.mkdir(parents=True)
        plc=SimulatedMailbox(); sender=Sender(MailboxWriter(plc,'SIMULATED'),root/'sender.jsonl')
        ledger=LifecycleLedger(root/'ledger.jsonl'); owner=MailboxWriterOwner(root/'owner.lock')
        gateway=OfflineJobGateway(sender,ledger,owner)
        candidate=JobCandidateAdapter().consume(frame())['candidates'][0]; gateway.ingest_candidate(candidate)
        result=self.decide([observation(1),observation(2)])
        result.update(vision_session_id=candidate['vision_session_id'],
                      tracking_generation=candidate['tracking_generation'], object_uid=candidate['object_uid'])
        accepted=gateway.ingest_quality_result(candidate,result)
        self.assertEqual(accepted['state'],'INELIGIBLE'); self.assertFalse(accepted['queued'])
        self.assertEqual(plc.packets,[])

    def test_real_frame_export_without_recipe_stays_unknown(self):
        root=Path('.runtime/quality_decision/tests')/uuid4().hex; root.mkdir(parents=True)
        source=root/'frames.jsonl'; source.write_text(json.dumps(frame())+'\n',encoding='utf-8')
        candidates=root/'candidates.jsonl'
        jobs=JobCandidateAdapter().consume(frame())['candidates']
        candidates.write_text(''.join(json.dumps(x)+'\n' for x in jobs),encoding='utf-8')
        report=export_quality(source,root/'out',candidates_path=candidates)
        self.assertEqual((report['state'],report['quality_valid'],report['eligible_for_motion']),('COMPLETE',0,0))
        self.assertEqual(report['labels'],{'UNKNOWN':2}); self.assertEqual(report['accuracy'],'NOT_MEASURED')


if __name__ == '__main__':
    unittest.main()
