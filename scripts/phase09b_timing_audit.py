"""Read-only whole-session evidence audit. No camera, network, PLC or inference."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
from vision.job_observation import VisionObservationAdapter


def stats(values):
    a = sorted(values)
    if not a:
        return None
    def percentile(p):
        rank = (len(a)-1)*p
        lo = int(rank)
        return a[lo]+(a[min(lo+1, len(a)-1)]-a[lo])*(rank-lo)
    return dict(n=len(a), min=a[0], p50=percentile(.5), p95=percentile(.95),
                p99=percentile(.99), max=a[-1], mean=sum(a)/len(a))


def rows(path):
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    if any(not line.endswith('\n') for line in lines):
        raise ValueError('Incomplete JSONL: '+str(path))
    return [json.loads(line) for line in lines]


def audit(session):
    session = Path(session).resolve()
    paths = list(session.glob('vision/*/frames.jsonl'))
    if len(paths) != 1:
        raise ValueError('Require one raw frame log')
    path = paths[0]
    frames, exported, detections = rows(path), rows(session/'observations.jsonl'), rows(session/'detections.jsonl')
    summary = json.loads((session/'session_summary.json').read_text())
    validity = json.loads((session/'validity_report.json').read_text())
    objects_summary = json.loads((session/'objects_summary.json').read_text())
    events = rows(path.parent/'object-events.jsonl')
    assert len(frames) == len(exported) == len(detections) == summary['frames']
    assert frames == detections
    adapter = VisionObservationAdapter()
    normalized, lifecycle, latest, timing_counts = [], {}, {}, Counter()
    for s, saved in zip(frames, exported):
        e = adapter.consume(s)
        timing_counts[e['timing']['status']] += 1
        assert saved['frame_id'] == e['frame_id'] and saved['source'] == e['source']
        assert len(saved['observations']) == len(e['observations'])
        for original, current in zip(saved['observations'], e['observations']):
            # Old exports lack additive timing diagnostics; every original field must match.
            assert all(current[k] == v for k, v in original.items())
            assert original['eligible_for_motion'] is False
            assert original['quality_valid'] is False and original['class_code'] is None
            assert original['world_mm'] is None and original['encoder_at_capture'] is None
            normalized.append(original)
            latest[original['object_uid']] = original
        for obj in s['objects']:
            entry = lifecycle.setdefault(obj['object_uid'], dict(track_id=obj['track_id'], first_frame=s['frame_id'], last_frame=None, states=Counter()))
            entry['last_frame'] = s['frame_id']
            entry['states'][obj['track_state']] += 1
    assert len(normalized) == summary['observation_events']
    assert len(latest) == summary['unique_objects']
    for item in objects_summary['objects']:
        assert item['latest_confirmed_observation'] == latest[item['object_uid']]
        assert item['confirmed_observations'] == sum(o['object_uid'] == item['object_uid'] for o in normalized)
    assert validity['eligible_for_motion'] is False and validity['plc_write_enabled'] is False
    assert summary['jobs_created'] == validity['jobs_created'] == 0
    assert summary['source_sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert len({o['tracking_event_id'] for o in normalized}) == len(normalized)
    assert len({e['event_id'] for e in events}) == len(events)
    assert [e['event_sequence_id'] for e in events] == list(range(1, len(events)+1))
    event_by_id = {e['event_id']: e for e in events}
    for s in frames:
        for obj in s['objects']:
            assert obj == event_by_id[obj['event_id']]
    acq = [s['acquisition'] for s in frames]
    host = [a['host_acquisition_monotonic_ns']/1e6 for a in acq]
    camera = [s['timestamp_s']*1000 for s in frames]
    processed = [datetime.fromisoformat(s['processing_timestamp_utc']).timestamp()*1000 for s in frames]
    for i, a in enumerate(acq):
        expected = (a['raw_camera_ticks']-acq[0]['raw_camera_ticks'])/a['tick_frequency_hz']
        assert abs(expected-frames[i]['timestamp_s']) < 1e-9
        if i:
            assert host[i] > host[i-1] and camera[i] > camera[i-1]
            assert a['camera_block_id']-acq[i-1]['camera_block_id']-1 == frames[i]['acquisition_skipped_blocks']
    skipped = sum(s['acquisition_skipped_blocks'] or 0 for s in frames)
    assert skipped == summary['skipped_blocks']
    def intervals(a):
        return [b-v for v, b in zip(a, a[1:])]
    relative = [(h-host[0])-(c-camera[0]) for h, c in zip(host, camera)]
    inference = [s['inference_ms'] for s in frames]
    age = [s['host_acquisition_age_ms'] for s in frames]
    return dict(session=str(session), whole_session_checks='PASS', percentile_method='linear rank (n-1)*p',
        frames=len(frames), observation_events=len(normalized), confirmed_uids=list(latest), lifecycle=lifecycle,
        lifecycle_closures=[dict(uid=e['object_uid'], reason=e['event_reason'], sequence=e['event_sequence_id']) for e in events if e['track_state']=='EXPIRED'],
        inference_ms=stats(inference), inference_after_first_ms=stats(inference[1:]), legacy_host_age_ms=stats(age),
        host_arrival_interval_ms=stats(intervals(host)), camera_interval_ms=stats(intervals(camera)),
        processing_utc_interval_ms=stats(intervals(processed)),
        host_capture_span_s=(host[-1]-host[0])/1000, camera_span_s=(camera[-1]-camera[0])/1000,
        processing_span_s=(processed[-1]-processed[0])/1000,
        processing_cadence_hz=(len(frames)-1)*1000/(processed[-1]-processed[0]),
        relative_host_camera_delta_ms=stats(relative), relative_delta_last_ms=relative[-1],
        parent_confidence=stats([o['parent_confidence'] for o in normalized]),
        parent_classes=dict(Counter(o['parent_class'] for o in normalized)),
        bbox_coordinate_ranges=[[min(o['bbox_xyxy'][i] for o in normalized), max(o['bbox_xyxy'][i] for o in normalized)] for i in range(4)],
        skipped_blocks=skipped, block_first=acq[0]['camera_block_id'], block_last=acq[-1]['camera_block_id'],
        first_gap=dict(camera_ms=camera[1]-camera[0], host_ms=host[1]-host[0], skipped=frames[1]['acquisition_skipped_blocks']),
        diagnostic_legacy_age_over_250_ms=[s['frame_id'] for s in frames if s['host_acquisition_age_ms']>250],
        timing_counts=dict(timing_counts), eligible_for_motion=False, jobs_created=0, plc_write_enabled=False,
        cause='OUTLIER_INSIDE_FIRST_MODEL_PREDICT_CALL; OLD_LOG_HAS_NO_STAGE_OR_WARMUP_TIMING; ROOT_CAUSE_UNRESOLVED',
        skipped_semantics='UNPROCESSED_BLOCK_IDS; NO_NETWORK_PACKET_LOSS_COUNTERS',
        age_limitations='HOST_ARRIVAL_NOT_EXPOSURE; LEGACY_CLOCK_METADATA_ABSENT; UTC_NOT_MONOTONIC',
        source_sha256={str(p.relative_to(session)):hashlib.sha256(p.read_bytes()).hexdigest() for p in session.rglob('*') if p.is_file()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--session', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    result = audit(a.session)
    with a.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
