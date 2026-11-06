"""Offline V1.5.2 benchmark; existing VisionSession performs real BMP inference.

No hardware adapter selected. Cached detections benchmark association separately;
SIMULATED_LIVE_CADENCE is a schedule experiment, not a live hardware result.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import time

from vision.calibration import core as c
from vision.standalone_session import VisionSession, SessionConfig
from vision.tracking import MultiObjectTracker, TrackingConfig
from vision.model_profiles import attach_observations
from vision.object_contract import ObjectLedger, DiagnosticCrossing
from vision.tracking_offline import render_overlay


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines()]


def cached_observations(row):
    parents=[]
    for decision in row['detections']:
        d=decision['detection']
        parents.extend(deepcopy(d.get('parent_detection_evidence',[d])))
    parents+=deepcopy(row.get('unresolved_blisters',[]))
    return dict(parent_candidates=parents, blisters=[deepcopy(d['detection']) for d in row['detections']],
        parent_indices=list(range(len(row['detections']))),pockets=deepcopy(row.get('pockets',[])),
        raw_detections=deepcopy(row['raw_detections']),unresolved_blisters=deepcopy(row.get('unresolved_blisters',[])))


def cadence_indices(rows, processing_s):
    """One latest slot; synthetic service time, real source capture timestamps."""
    if processing_s<=0:
        raise ValueError('Positive simulated service time required')
    indices=[];i=0;available=rows[0]['timestamp_s']
    while i<len(rows):
        while i+1<len(rows) and rows[i+1]['timestamp_s']<=available:
            i+=1
        indices.append(i)
        available=max(available,rows[i]['timestamp_s'])+processing_s
        i+=1
    return indices


def benchmark(rows, *, robust, expiry, resolve, indices=None, grace=0.):
    first=rows[0]
    tracker=MultiObjectTracker(session_id='OFFLINE_BENCH',setup_id=first['setup_id'],
        calibration_id=first['calibration_id'],config=TrackingConfig(robust_velocity=robust,expiry_s=expiry,recovery_grace_s=grace))
    ledger=ObjectLedger(first['vision_session_id'],first['tracking_generation'],
        first['model_info']['sha256'],first['calibration_id'])
    crossing=DiagnosticCrossing(y_px=650,direction=-1,roi_bounds=first['detection_roi']['bounds_xyxy_px'])
    stats=Counter();old_lost=set();last_seen={};recoveries=[];diagnostics=[];events=[];latencies=[]
    tracks={};output=[]
    chosen=range(len(rows)) if indices is None else indices
    for i in chosen:
        row=rows[i];start=time.perf_counter();obs=cached_observations(row)
        if resolve:obs=tracker.resolve_parents(obs,row['timestamp_s'])
        snap=tracker.update(obs['blisters'],**{k:row[k] for k in
            ('frame_id','timestamp_s','time_source','clock_id','image_size_px','setup_id','calibration_id')})
        attach_observations(snap,obs)
        snap.update(vision_session_id=first['vision_session_id'],tracking_generation=first['tracking_generation'],
            model_info=first['model_info'],detection_roi=first['detection_roi'],source='CACHED_REAL_INFERENCE',
            processing_schedule='FULL_CACHED_REPLAY' if indices is None else 'SIMULATED_LIVE_CADENCE_11FPS_WITH_REAL_CAPTURE_TIMESTAMPS',
            acquisition=row['acquisition'])
        for tr in snap['active_tracks']:
            d=next((d['detection'] for d in snap['detections'] if d['track_id']==tr['track_id']),None)
            tr['detection_roi_status']=d.get('detection_roi_status','PASS') if d else 'NOT_OBSERVED'
        objects=ledger.update(snap)['objects'];crossings=crossing.update(objects);events+=crossings
        snap.update(objects=objects,crossing_events=crossings)
        lost={t['track_id'] for t in snap['active_tracks'] if t['state']=='LOST'}
        stats['lost_events']+=len(lost-old_lost)
        for d in snap['detections']:
            stats[d['reason']]+=1
            tid=d['track_id']
            if tid:
                if tid in old_lost and tid in last_seen:recoveries.append(row['timestamp_s']-last_seen[tid])
                last_seen[tid]=row['timestamp_s'];tracks.setdefault(tid,[]).append(i)
        old_lost=lost;stats['expired']+=len(snap['expired_tracks'])
        stats['resolved_pairs']+=len(obs.get('parent_resolution_diagnostics',[]))
        diagnostics.extend(dict(frame=i,**d) for d in snap['association_diagnostics'])
        latencies.append((time.perf_counter()-start)*1000);output.append(snap)
    return dict(counts=dict(stats),tracks={k:dict(first=min(v),last=max(v),observations=len(v)) for k,v in tracks.items()},
        processed_frames=len(output),skipped_frames=len(rows)-len(output),confirmed=tracker._count,
        recovery_gap_s=recoveries,association_diagnostics=diagnostics,crossing_events=events,
        mean_tracking_ledger_ms=sum(latencies)/len(latencies),
        physical_id_switches='REQUIRES_VISUAL_GROUND_TRUTH',false_merges='NOT_ESTABLISHED_FOR_MULTI_OBJECT',
        machine_ready=False),output


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',default='.runtime/vision_v151_real_replay/run-20261022T054103274187Z')
    p.add_argument('--output-root',default='.runtime/vision_v152_stable_tracking')
    args=p.parse_args(argv)
    out=Path(args.output_root)/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    report={};preserved={}
    for label in ('S1','S2'):
        old=next((Path(args.baseline_root)/label).glob('*/summary.json'))
        summary=json.loads(old.read_text());baseline_rows=read_rows(old.with_name('frames.jsonl'))
        for path,sha in summary['input_sha256'].items():
            if c.digest(path)!=sha:raise ValueError('Baseline input changed: '+path)
            preserved[path]=sha
        paths=summary['input_sha256']
        manifest=next(x for x in paths if x.endswith('sequence.json'))
        calpath=next(x for x in paths if x.endswith('board-plane.json'))
        roipath=next(x for x in paths if x.endswith('detection_roi_v1.json'))
        candidates={}
        for name,robust,expiry,resolve in [('baseline',False,.6,False),('robust_only',True,.6,False),
                                          ('robust_900ms',True,.9,False),('temporal_parent',True,.9,True)]:
            candidates[name],_=benchmark(baseline_rows,robust=robust,expiry=expiry,resolve=resolve)
        session=VisionSession()
        session.start(SessionConfig(source='REPLAY REAL',manifest=manifest,model=summary['model_info']['path'],
            calibration=calpath,setup_id=summary['setup_id'],output_root=str(out/label),
            detection_roi=roipath,crossing_y_px=650))
        while session.busy:time.sleep(.05)
        status=session.status()
        if status['state']!='COMPLETED':raise RuntimeError(status)
        actual=Path(status['output']);rows=read_rows(actual/'frames.jsonl')
        candidates['simulated_live_11fps'],cadence=benchmark(rows,robust=True,expiry=.9,resolve=True,
            indices=cadence_indices(rows,1/11))
        (out/(label+'-SIMULATED-LIVE-11fps.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in cadence))
        cal=c.load_model(calpath,'plane')
        fps=(len(rows)-1)/(rows[-1]['timestamp_s']-rows[0]['timestamp_s'])
        writer=c.cv2.VideoWriter(str(out/(label+'-overlay.mp4')),c.cv2.VideoWriter_fourcc(*'mp4v'),fps,(1280,960))
        if not writer.isOpened():raise RuntimeError('MP4 writer unavailable')
        try:
            for row in rows:
                frame=c.read_image(row['acquisition']['path'],(1280,960))
                image=render_overlay(frame,cal,row,'V1.5.2 REAL REPLAY')
                c.cv2.line(image,(95,650),(1210,650),(255,0,255),2)
                c.cv2.putText(image,'DIAGNOSTIC CROSSING y650 UP - NOT PICK',(120,640),0,.65,(255,0,255),2)
                writer.write(image)
                if int(row['frame_id']) in (87,187,245,257,318):
                    c.cv2.imwrite(str(out/f'{label}-{row["frame_id"]}.png'),image)
        finally:writer.release()
        cap=c.cv2.VideoCapture(str(out/(label+'-overlay.mp4')));decoded=0
        while cap.read()[0]:decoded+=1
        cap.release()
        if decoded!=len(rows):raise RuntimeError('Video count mismatch')
        report[label]=dict(candidates=candidates,actual_summary=json.loads((actual/'summary.json').read_text()),
            actual_output=str(actual),video_decoded_frames=decoded)
        print(label,json.dumps({k:v['counts'] for k,v in candidates.items()}),flush=True)
    for path,sha in preserved.items():
        if c.digest(path)!=sha:raise ValueError('Protected input changed')
    (out/'input-hashes.json').write_text(json.dumps(preserved,indent=2))
    (out/'comparison.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(output=str(out),status='OFFLINE_REPLAY_COMPLETE_NOT_HARDWARE_ACCEPTANCE')),flush=True)


if __name__=='__main__':main()
