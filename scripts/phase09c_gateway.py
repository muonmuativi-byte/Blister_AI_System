"""Phase09C offline Job Gateway. No LIVE transport and no physical outputs.

Real Candidates are recorded fail-closed. --simulate-test creates separate
SIMULATED_TEST fixtures and uses the existing V2 codec/simulator/sender only.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from gateway.job_gateway import LifecycleLedger, MailboxWriterOwner, OfflineJobGateway
from gateway.plc.result_mailbox import MailboxWriter, Sender
from gateway.plc.result_mailbox_sim import SimulatedMailbox
from scripts.result_handoff_demo import fixture

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    lines = Path(path).read_text(encoding='utf-8').splitlines(keepends=True)
    if any(not line.endswith('\n') for line in lines):
        raise ValueError('Incomplete JSONL tail')
    return [json.loads(line) for line in lines]


def run(output, *, candidate_jsonl=None, simulate_test=0, pc_capacity=8, receiver_capacity=4):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    plc = SimulatedMailbox(capacity=receiver_capacity)
    sender = Sender(MailboxWriter(plc, 'SIMULATED'), output/'mailbox_transactions.jsonl',
                    queue_capacity=pc_capacity, clock=lambda: plc.now)
    ledger = LifecycleLedger(output/'lifecycle.jsonl')
    owner = MailboxWriterOwner(output/'mailbox_writer.lock')
    gateway = OfflineJobGateway(sender, ledger, owner, queue_capacity=pc_capacity,
                                clock=lambda: plc.now)
    sources = [] if candidate_jsonl is None else (list(candidate_jsonl)
              if isinstance(candidate_jsonl, (list, tuple)) else [candidate_jsonl])
    candidates = [candidate for source in sources for candidate in read_jsonl(source)]
    candidate_results = [gateway.ingest_candidate(candidate) for candidate in candidates]
    labels = ('OK', 'MISSING', 'BROKEN', 'WRONG_MODEL')
    enqueue_results = [gateway.enqueue_test(fixture(labels[i % len(labels)], i, 'phase09c'))
                       for i in range(simulate_test)]
    drain_results = []
    with owner:
        while gateway.pending and not gateway.uncertain:
            before = len(gateway.pending)
            result = gateway.drain_one()
            drain_results.append(result)
            if len(gateway.pending) == before:  # NOT_READY/cache-full/unknown: preserve queue.
                break
    report = dict(schema_version='phase09c-offline-gateway-report/v1',
        generated_utc=datetime.now(timezone.utc).isoformat(), state='COMPLETE',
        candidate_inputs=[str(Path(source).resolve()) for source in sources],
        real_candidates_recorded=len(candidates), real_candidates_queued=0,
        candidate_results=candidate_results, simulated_test_requested=simulate_test,
        simulated_test_enqueued=sum(r.get('queued', False) for r in enqueue_results),
        simulated_test_mailbox_acked=sum(r.get('status') == 'MAILBOX_ACKED' for r in drain_results),
        pc_pending=len(gateway.pending), uncertain_transactions=sorted(gateway.uncertain),
        pc_queue_capacity=pc_capacity, receiver_cache_capacity=receiver_capacity,
        receiver_accepted_count=plc.accepted_count, receiver_queue_depth=len(plc.queue),
        lifecycle_states=ledger.current, enqueue_results=enqueue_results, drain_results=drain_results,
        plc_job_active='UNKNOWN_NO_APPROVED_BRIDGE_STATUS', motion_done='UNKNOWN', job_done='UNKNOWN',
        source2='BLOCKED_V2_TEST_ONLY', plc_write_performed=False,
        physical_motion_performed=False, gx_simulator='PENDING', plc_hardware='PENDING')
    (output/'report.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-jsonl', type=Path, action='append')
    parser.add_argument('--simulate-test', type=int, default=0, metavar='COUNT')
    parser.add_argument('--pc-capacity', type=int, default=8)
    parser.add_argument('--receiver-capacity', type=int, default=4)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    if not args.candidate_jsonl and args.simulate_test == 0:
        print(json.dumps(dict(state='DRY_RUN', real_source2='BLOCKED', live_transport=False,
                              plc_write_performed=False, physical_motion_performed=False)))
        return 0
    if not 0 <= args.simulate_test <= 100:
        parser.error('--simulate-test must be 0..100')
    if not 1 <= args.pc_capacity <= 100 or not 1 <= args.receiver_capacity <= 100:
        parser.error('capacities must be 1..100')
    output = args.output or ROOT/'.runtime/phase09c'/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    report = run(output, candidate_jsonl=args.candidate_jsonl, simulate_test=args.simulate_test,
                 pc_capacity=args.pc_capacity, receiver_capacity=args.receiver_capacity)
    print(json.dumps(dict(output=str(output), state=report['state'],
                          real_candidates_recorded=report['real_candidates_recorded'],
                          real_candidates_queued=report['real_candidates_queued'],
                          test_acked=report['simulated_test_mailbox_acked'],
                          pc_pending=report['pc_pending'], source2=report['source2'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
