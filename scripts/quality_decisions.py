"""Saved VisionSession frames -> QualityResult JSONL, offline and PLC-free."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from gateway.job_candidates import attach_quality_result
from vision.job_observation import VisionObservationAdapter
from vision.quality_decision import QualityDecisionEngine, RESULT_VERSION
from vision.product_recipe import load_recipe


def _write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')


def export_quality(frames_path, output, *, recipe_path=None, candidates_path=None,
                   max_observation_age_ms=250., diagnostic_draft=False):
    frames_path, output = Path(frames_path).resolve(), Path(output)
    if diagnostic_draft and recipe_path is None:
        raise ValueError('--diagnostic-draft requires --recipe')
    recipe = None
    if recipe_path is not None:
        recipe = load_recipe(recipe_path, usage='diagnostic' if diagnostic_draft else 'production')
    output.mkdir(parents=True, exist_ok=False)
    engine = QualityDecisionEngine(recipe, diagnostic_only=diagnostic_draft)
    adapter, digest = VisionObservationAdapter(max_observation_age_ms), sha256()
    report = dict(schema_version=RESULT_VERSION, state='PROCESSING',
        generated_utc=datetime.now(timezone.utc).isoformat(), source_frames=str(frames_path),
        source_sha256=None, frames=0, observations=0, object_uids=0, quality_results=0,
        quality_valid=0, labels={}, recipe_revision=recipe.revision if recipe else None,
        recipe_status=recipe.approval_status if recipe else 'MISSING', diagnostic_only=diagnostic_draft,
        ground_truth='NOT_AVAILABLE',
        accuracy='NOT_MEASURED', eligible_for_motion=0, plc_write_performed=False,
        motion_command_performed=False, error=None)
    try:
        with frames_path.open('rb') as source, (output/'quality_trace.jsonl').open('x', encoding='utf-8') as trace:
            for line_no, line in enumerate(source, 1):
                digest.update(line)
                if not line.endswith(b'\n'):
                    raise ValueError('Incomplete frame log tail')
                snapshot = json.loads(line)
                envelope = adapter.consume(snapshot)
                report['frames'] += 1
                if envelope is None:
                    continue
                for observation in envelope['observations']:
                    outcome = engine.consume(observation, frame_audit=envelope['raw_snapshot'])
                    report['observations'] += 1
                    trace.write(json.dumps(dict(source_line=line_no, frame_id=envelope['frame_id'],
                        object_uid=observation['object_uid'], status=outcome['status']), allow_nan=False)+'\n')
        results = [engine.finalize(key) for key in engine.identities()]
        with (output/'quality_results.jsonl').open('x', encoding='utf-8') as stream:
            for result in results:
                stream.write(json.dumps(result, allow_nan=False)+'\n')
        if results:
            _write(output/'quality_result_example.json', results[0])
        views = []
        if candidates_path is not None:
            candidates = [json.loads(x) for x in Path(candidates_path).read_text(encoding='utf-8').splitlines() if x]
            by_identity = {(c['vision_session_id'], c['tracking_generation'], c['object_uid']): c for c in candidates}
            for result in results:
                key = tuple(result[k] for k in ('vision_session_id', 'tracking_generation', 'object_uid'))
                if key not in by_identity:
                    raise ValueError('QualityResult has no matching immutable Candidate')
                views.append(attach_quality_result(by_identity[key], result))
            with (output/'candidate_quality_views.jsonl').open('x', encoding='utf-8') as stream:
                for view in views:
                    stream.write(json.dumps(view, allow_nan=False)+'\n')
        labels = Counter(r['quality_label'] for r in results)
        diagnostic_labels = Counter(r['diagnostic']['proposed_label'] for r in results if r.get('diagnostic'))
        report.update(state='COMPLETE', source_sha256=digest.hexdigest(), object_uids=len(engine.identities()),
                      quality_results=len(results), quality_valid=sum(r['quality_valid'] for r in results),
                      labels=dict(labels), diagnostic_labels=dict(diagnostic_labels),
                      eligible_for_motion=sum(r['eligible_for_motion'] for r in results),
                      candidate_quality_views=len(views))
    except Exception as exc:
        report.update(state='ERROR', source_sha256=digest.hexdigest(),
                      error=f'{type(exc).__name__}: {exc}', partial_artifacts_not_releasable=True)
    _write(output/'validation_report.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--recipe', type=Path)
    parser.add_argument('--diagnostic-draft', action='store_true',
                        help='Allow a PROPOSED recipe but force official UNKNOWN/invalid results')
    parser.add_argument('--candidates', type=Path)
    parser.add_argument('--max-observation-age-ms', type=float, default=250.)
    args = parser.parse_args(argv)
    report = export_quality(args.frames, args.output, recipe_path=args.recipe,
                            candidates_path=args.candidates,
                            max_observation_age_ms=args.max_observation_age_ms,
                            diagnostic_draft=args.diagnostic_draft)
    print(json.dumps(report, allow_nan=False))
    return 0 if report['state'] == 'COMPLETE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
