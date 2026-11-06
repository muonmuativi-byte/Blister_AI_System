"""Measure one saved REAL Vision UID and create a PROPOSED recipe review package."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, floor, hypot
from pathlib import Path

import cv2
import numpy as np

from vision.job_observation import VisionObservationAdapter
from vision.product_recipe import save_recipe_draft


def _hash(path):
    digest=sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
    return digest.hexdigest()


def _point(parent, pocket):
    x1,y1,x2,y2=parent; b=pocket['bbox_xyxy_px']
    return [((b[0]+b[2])/2-x1)/(x2-x1), ((b[1]+b[3])/2-y1)/(y2-y1)]


def _ordered(points):
    """Infer rows from the largest y gap, then sort each measured row by x."""
    by_y=sorted(points,key=lambda x:x[1])
    gaps=[by_y[i+1][1]-by_y[i][1] for i in range(len(by_y)-1)]
    split=max(range(len(gaps)),key=gaps.__getitem__)+1
    rows=[sorted(by_y[:split],key=lambda x:x[0]),sorted(by_y[split:],key=lambda x:x[0])]
    return rows, gaps[split-1]


def create_draft(frames_path, preview_path, output, recipe_path):
    frames_path,preview_path,output,recipe_path=map(Path,(frames_path,preview_path,output,recipe_path))
    output.mkdir(parents=True,exist_ok=False)
    adapter=VisionObservationAdapter(); records=[]; snapshots=[]; digest=sha256()
    with frames_path.open('rb') as stream:
        for line_no,line in enumerate(stream,1):
            digest.update(line)
            if not line.endswith(b'\n'): raise ValueError('Incomplete frame log tail')
            snapshot=json.loads(line); envelope=adapter.consume(snapshot)
            if envelope is None: continue
            snapshots.append(snapshot)
            for observation in envelope['observations']:
                records.append((line_no,observation,snapshot))
    identities={(o['vision_session_id'],o['tracking_generation'],o['object_uid']) for _,o,_ in records}
    if len(identities)!=1: raise ValueError('Draft tool requires exactly one confirmed Object UID')
    counts=Counter(len(o['pocket_evidence']) for _,o,_ in records)
    measured_count=counts.most_common(1)[0][0]
    if measured_count<1: raise ValueError('No pocket evidence')
    ordered=[]; row_shapes=Counter(); row_gaps=[]
    parent_conf=[]; pocket_conf=[]; representative=None
    for line_no,o,s in records:
        parent_conf.append(o['parent_confidence'])
        pocket_conf.extend(p['confidence'] for p in o['pocket_evidence'])
        if len(o['pocket_evidence'])!=measured_count: continue
        points=[_point(o['bbox_xyxy'],p) for p in o['pocket_evidence']]
        rows,gap=_ordered(points); shape=tuple(map(len,rows)); row_shapes[shape]+=1
        ordered.append((line_no,rows,o)); row_gaps.append(gap); representative=(o,s)
    shape=row_shapes.most_common(1)[0][0]
    usable=[x for x in ordered if tuple(map(len,x[1]))==shape]
    slot_vectors={f'R{r+1}C{c+1}':[] for r,n in enumerate(shape) for c in range(n)}
    for _,rows,_ in usable:
        for r,row in enumerate(rows):
            for c,point in enumerate(row): slot_vectors[f'R{r+1}C{c+1}'].append(point)
    slots=[]; max_radius=0.; rows=[]
    for slot_id,vectors in slot_vectors.items():
        a=np.asarray(vectors,dtype=float); center=np.median(a,axis=0)
        radii=np.sqrt(((a-center)**2).sum(axis=1)); max_radius=max(max_radius,float(radii.max()))
        measurement=dict(status='MEASURED', samples=len(a),
            center_mean=[float(x) for x in a.mean(axis=0)],
            center_median=[float(x) for x in center],
            center_p05=[float(x) for x in np.percentile(a,5,axis=0)],
            center_p95=[float(x) for x in np.percentile(a,95,axis=0)],
            center_std=[float(x) for x in a.std(axis=0)], max_radius=float(radii.max()))
        slots.append(dict(slot_id=slot_id,center_normalized=[float(x) for x in center],
                          status='PROPOSED_FROM_MEASURED_REAL_LIVE',measurement=measurement))
        rows.append(dict(slot_id=slot_id,x=center[0],y=center[1],samples=len(a),
                         std_x=a[:,0].std(),std_y=a[:,1].std(),max_radius=radii.max()))
    min_conf=min(parent_conf+pocket_conf)
    proposed_conf=floor(min_conf*100)/100
    proposed_tolerance=max(.01,ceil(max_radius*2*1000)/1000)
    first=records[0][1]; _,last_snapshot=representative
    model=last_snapshot['model_info']; now=datetime.now(timezone.utc).isoformat()
    recipe=dict(schema_version='vision-quality-recipe/v1',
        recipe_id='BLISTER-LIVE-2X5-DRAFT',revision='draft-20261029-v1',approval_status='PROPOSED',
        approval=dict(approved_by=None,approved_at_utc=None,approval_evidence=None),
        product_identity=dict(product_code=None,display_name='UNKNOWN_PRODUCT_VISUAL_2X5_DRAFT',
            status='OPERATOR_APPROVAL_REQUIRED',visual_description='Two measured rows with five detected pockets per row'),
        model_profile='V1_BLISTER_POCKET',
        model_identity=dict(profile=model['profile'],sha256=model['sha256'],status='MEASURED_FROM_SESSION'),
        setup_identity=dict(setup_id=last_snapshot['setup_id'],calibration_id=last_snapshot['calibration_id'],
            calibration_status=last_snapshot.get('calibration_status'),detection_roi_revision=last_snapshot['detection_roi']['revision'],
            status='MEASURED_BUT_NOT_MACHINE_ACCEPTED'),
        expected_pocket_count=measured_count,pocket_slots=slots,
        parent_pocket_association=dict(policy='FULL_POCKET_BBOX_IN_EXACTLY_ONE_PARENT',
            parent_track_required=True,ownership_status_required='ASSIGNED',status='REUSED_EXISTING_CODE'),
        decision_policy=dict(min_consistent_frames=3,min_detection_confidence=proposed_conf,
            slot_match_tolerance_normalized=proposed_tolerance),
        class_mapping=dict(blister_full='EVIDENCE_ONLY',blister_partial='BROKEN',
            pocket_empty='MISSING',pocket_ok='OK',pocket_wrong='WRONG_MODEL'),
        occlusion_policy=dict(missing_detection_is_defect=False,incomplete_slot_visibility='REJECT_FRAME_UNKNOWN',
            explicit_pocket_empty_required_for_missing=True,status='PROPOSED'),
        conflict_policy=dict(multiple_stable_defect_types='UNKNOWN',ambiguous_parent_or_pocket='REJECT_FRAME_UNKNOWN',
            duplicate_slot='REJECT_FRAME_UNKNOWN',status='PROPOSED'),
        review_status=dict(product_identity='OPERATOR_APPROVAL_REQUIRED',expected_pocket_count='PROPOSED_FROM_MEASURED',
            pocket_slots='PROPOSED_FROM_MEASURED',confidence_threshold='PROPOSED_NOT_DEFECT_VALIDATED',
            temporal_confirmation='PROPOSED_NOT_DEFECT_VALIDATED',occlusion_conflict='OPERATOR_APPROVAL_REQUIRED',
            production_release='BLOCKED'),
        source_evidence=dict(source='REAL_LIVE',vision_session_id=first['vision_session_id'],
            tracking_generation=first['tracking_generation'],object_uid=first['object_uid'],
            frames_path=str(frames_path.resolve()),frames_sha256=digest.hexdigest(),observations=len(records),
            pocket_count_distribution={str(k):v for k,v in sorted(counts.items())},
            usable_layout_frames=len(usable),row_shape_distribution={str(k):v for k,v in row_shapes.items()},
            parent_confidence=dict(min=min(parent_conf),max=max(parent_conf)),
            pocket_confidence=dict(min=min(pocket_conf),max=max(pocket_conf)),
            measured_min_confidence=min_conf,measured_max_slot_radius=max_radius,
            preview_source=str(preview_path.resolve()),preview_source_sha256=_hash(preview_path),
            generated_at_utc=now,ground_truth='NOT_AVAILABLE'),
        proposal_basis=dict(expected_count='MODE_OF_PER_OBSERVATION_ASSIGNED_POCKET_COUNT',
            slot_centers='MEDIAN_NORMALIZED_POCKET_CENTERS_ACROSS_USABLE_REAL_LIVE_FRAMES',
            confidence_threshold='FLOOR_MEASURED_MIN_TO_0.01_DIAGNOSTIC_ONLY',
            slot_tolerance='2X_MAX_MEASURED_SLOT_RADIUS_ROUNDED_UP_DIAGNOSTIC_ONLY',
            temporal_frames='THREE_FRAMES_PROPOSED_NOT_VALIDATED_ON_REAL_DEFECTS'))
    save_recipe_draft(recipe_path,recipe)
    with (output/'pocket_slots.csv').open('x',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    image=cv2.imread(str(preview_path),cv2.IMREAD_COLOR)
    if image is None: raise ValueError('Cannot read preview image')
    parent=representative[0]['bbox_xyxy']; x1,y1,x2,y2=parent
    for i,slot in enumerate(slots,1):
        nx,ny=slot['center_normalized']; point=(round(x1+nx*(x2-x1)),round(y1+ny*(y2-y1)))
        cv2.circle(image,point,24,(0,255,255),3,cv2.LINE_AA)
        label=str(i); size=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,.7,2)[0]
        origin=(point[0]-size[0]//2,point[1]+size[1]//2)
        cv2.putText(image,label,origin,cv2.FONT_HERSHEY_SIMPLEX,.7,(0,0,0),5,cv2.LINE_AA)
        cv2.putText(image,label,origin,cv2.FONT_HERSHEY_SIMPLEX,.7,(0,255,255),2,cv2.LINE_AA)
    cv2.putText(image,'DRAFT / OPERATOR APPROVAL REQUIRED',(20,940),cv2.FONT_HERSHEY_SIMPLEX,
                .8,(0,0,0),5,cv2.LINE_AA)
    cv2.putText(image,'DRAFT / OPERATOR APPROVAL REQUIRED',(20,940),cv2.FONT_HERSHEY_SIMPLEX,
                .8,(0,165,255),2,cv2.LINE_AA)
    ok,data=cv2.imencode('.png',image)
    if not ok: raise ValueError('Cannot encode numbered preview')
    with (output/'pocket_slots_numbered.png').open('xb') as stream: stream.write(data.tobytes())
    report=dict(state='COMPLETE',recipe_path=str(recipe_path.resolve()),preview=str((output/'pocket_slots_numbered.png').resolve()),
        observations=len(records),object_uid=first['object_uid'],measured_pocket_count_mode=measured_count,
        pocket_count_distribution=dict(counts),measured_row_shape=list(shape),usable_layout_frames=len(usable),
        measured_min_confidence=min_conf,proposed_confidence_threshold=proposed_conf,
        measured_max_slot_radius=max_radius,proposed_slot_tolerance=proposed_tolerance,
        min_consistent_frames_proposed=3,approval_status='PROPOSED',production_release='BLOCKED',
        ground_truth='NOT_AVAILABLE')
    (output/'draft_analysis.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames',required=True,type=Path);parser.add_argument('--preview',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path);parser.add_argument('--recipe',required=True,type=Path)
    args=parser.parse_args(argv);result=create_draft(args.frames,args.preview,args.output,args.recipe)
    print(json.dumps(result,allow_nan=False));return 0


if __name__=='__main__': raise SystemExit(main())
