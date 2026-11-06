"""Saved VisionSession frames -> versioned Job Candidates, offline only.

No camera owner, no PLC transport, no --live flag. Reuses verified legacy source
and existing Observation normalization. A fresh output directory is required.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time

from gateway.job_candidates import JobCandidateAdapter, LEGACY_SHA256, VERSION
from scripts.phase09b_timing_audit import stats
from vision.observation_timing import assess_timing


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')


def export_candidates(frames_path, out, *, max_observation_age_ms=250., capacity=10000):
    frames_path, out = Path(frames_path).resolve(), Path(out)
    adapter = JobCandidateAdapter(max_observation_age_ms=max_observation_age_ms, capacity=capacity)
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema_version=VERSION, state='PROCESSING', generated_utc=datetime.now(timezone.utc).isoformat(),
        source_frames=str(frames_path), source=None, legacy_source_sha256=LEGACY_SHA256, frames=0,
        observations=0, candidates=0, confirmed_uids=0, ledger_uids=0, duplicate_observations=0,
        duplicate_frames=0, nonconfirmed_object_events=0, rejected_frames=0, released_jobs=0,
        eligible_for_motion=False, plc_write_performed=False, motion_command_performed=False,
        max_observation_age_ms=max_observation_age_ms, timing_policy='PROVISIONAL_DIAGNOSTIC_NOT_MOTION',
        quality_valid=False, coordinates_valid=False, encoder_snapshot_valid=False,
        gateway='BLOCKED_V2_SOURCE2_UNSUPPORTED', error=None)
    uids, timing, infer, ages, conversion = set(), Counter(), [], [], []
    digest = sha256()
    try:
        with frames_path.open('rb') as source, (out/'job_candidates.jsonl').open('x', encoding='utf-8') as jobs, \
                (out/'observation_job_trace.jsonl').open('x', encoding='utf-8') as traces:
            for line_no, line in enumerate(source, 1):
                digest.update(line)
                if not line.endswith(b'\n'):
                    raise ValueError('Incomplete frame log tail')
                s = json.loads(line)
                before = time.perf_counter()
                result = adapter.consume(s)
                conversion.append((time.perf_counter()-before)*1000)
                report['frames'] += 1
                report['duplicate_frames'] += int(result['duplicate_frame'])
                report['observations'] += result['observations']
                for trace in result['trace']:
                    trace['source_line'] = line_no
                    traces.write(json.dumps(trace, allow_nan=False)+'\n')
                    if trace['action'] == 'SAME_UID_NO_NEW_CANDIDATE':
                        report['duplicate_observations'] += 1
                    if trace['action'] == 'NOT_CURRENT_CONFIRMED':
                        report['nonconfirmed_object_events'] += 1
                for j in result['candidates']:
                    j['evidence_ref'] = dict(source_frames=str(frames_path), line=line_no)
                    jobs.write(json.dumps(j, allow_nan=False)+'\n')
                    if report['candidates'] == 0:
                        write_json(out/'job_example.json', j)
                    report['candidates'] += 1
                if not result['duplicate_frame']:
                    report['source'] = {'BASLER LIVE':'REAL_LIVE', 'REPLAY REAL':'REAL_REPLAY'}[s['source']]
                    uids.update(o['object_uid'] for o in s['objects'])
                    timing[assess_timing(s, max_observation_age_ms)['status']] += 1
                    if s.get('inference_ms') is not None:
                        infer.append(s['inference_ms'])
                    if s.get('host_acquisition_age_ms') is not None:
                        ages.append(s['host_acquisition_age_ms'])
        report.update(state='COMPLETE', finalization=adapter.finalize(), source_sha256=digest.hexdigest())
    except Exception as exc:
        report.update(state='ERROR', error=f'{type(exc).__name__}: {exc}', rejected_frames=1,
                      partial_artifacts_not_releasable=True)
    report.update(confirmed_uids=len(adapter.jobs), ledger_uids=len(uids), timing_counts=dict(timing),
                  inference_ms=stats(infer), legacy_host_age_ms=stats(ages), conversion_ms=stats(conversion))
    write_json(out/'validation_report.json', report)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frames', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--max-observation-age-ms', type=float, default=250.)
    p.add_argument('--capacity', type=int, default=10000)
    a = p.parse_args(argv)
    report = export_candidates(a.frames, a.output, max_observation_age_ms=a.max_observation_age_ms, capacity=a.capacity)
    print(json.dumps(report, allow_nan=False))
    return 0 if report['state'] == 'COMPLETE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
