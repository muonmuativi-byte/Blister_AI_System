"""Prepare or execute one explicitly approved real Mailbox V2 TEST transaction.

Default mode is DRY_RUN and opens no socket.  LIVE requires the named PLC
specialist package, a hash-bound approval record, exact operator confirmation,
and an empty durable one-shot ledger.  It never resends after any write.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from uuid import NAMESPACE_URL, uuid5

from core.atomic_status import AtomicJSONPublisher, atomic_write_json
from core.settings import ROOT
from gateway.plc.mc_udp import MCMailboxUDPExchange
from gateway.plc.result_mailbox import (
    ACK, TX, MailboxWriter, encode_record, get32, send_one_test_transaction,
    read_stable_raw_ack, read_bootstrap_revd, validate_ack_snapshot,
)


SCHEMA = 'mailbox-v2-one-real-test/v1'
CONFIRMATION = 'I APPROVE ONE MAILBOX V2 TEST WRITE'
# Approval for RevD requires hashes of the actual GXW/MAIN files and operator
# commissioning evidence. There is no RevC ZIP fallback.
APPROVAL_SCHEMA = 'mailbox-v2-revd-live-approval/v1'

RUNTIME = ROOT / '.runtime' / 'mailbox_v2_test'
ACTIVE_STATUS = RUNTIME / 'active_status.json'
LEDGER = RUNTIME / 'one_real_transaction_ledger.jsonl'
WRITER_LOCK = RUNTIME / 'writer.lock'


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def fixture(test_id, label='OK'):
    uid = lambda suffix: str(uuid5(NAMESPACE_URL, f'BLISTER-MAILBOX-V2-TEST/{test_id}/{suffix}'))
    return dict(source_mode='SIMULATED_TEST', test_mode=True, quality_label=label,
                vision_session_id=uid('session'), tracking_generation=uid('generation'),
                object_uid=uid('object'), handoff_timestamp_ns=time.time_ns(),
                handoff_clock_id='PC_HOST_WALL_CLOCK_TEST_METADATA',
                calibration_status='PROVISIONAL', sync_status='UNSYNCHRONIZED',
                encoder_at_capture=None, machine_ready=False, pick_target=None,
                pocket_ok=None, pocket_empty=None, pocket_wrong=None)


def _append(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + '\n')
        stream.flush(); os.fsync(stream.fileno())


def _sha256(path):
    digest = sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


@contextmanager
def exclusive_writer_lock(path):
    """One exclusive writer per host. Other Gateway writers must stay OFF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b'0'); stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise PermissionError('Another Mailbox test runner holds writer.lock') from exc
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise PermissionError('Another Mailbox test runner holds writer.lock') from exc
            try:
                yield
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def approval_gates(project_path, main_path, trace_path, record_path, sequence):
    """Check RevD evidence; never infer physical safety from PLC register values."""
    reasons = []
    paths = {'revd_gxw_sha256': Path(project_path) if project_path else None,
             'revd_main_sha256': Path(main_path) if main_path else None,
             'revd_runtime_trace_sha256': Path(trace_path) if trace_path else None}
    for key, path in paths.items():
        if path is None or not path.is_file():
            reasons.append(f'MISSING_EVIDENCE:{key}')
    record_path = Path(record_path) if record_path else None
    if record_path is None or not record_path.is_file():
        reasons.append('REVD_APPROVAL_RECORD_MISSING')
        return None, reasons
    try:
        record = json.loads(record_path.read_text(encoding='utf-8'))
    except (OSError, ValueError, json.JSONDecodeError):
        return None, reasons + ['REVD_APPROVAL_RECORD_INVALID_JSON']
    exact = {
        'schema_version': APPROVAL_SCHEMA,
        'plc_project': 'RevD_CLEAN',
        'target_ip': '192.168.0.10',
        'target_udp_port': 5040,
        'mailbox_tx_range': 'D1000-D1063',
        'mailbox_ack_range': 'D1100-D1115',
        'source': 'SIMULATED_TEST',
        'test_mode': 1,
        'approved_sequence': sequence,
        'm301_receiver_enabled': True,
        'm302_session_active': True,
        'm304_session_enabled': True,
        'm305_session_ready': True,
        'main_parameters_ifm_match': True,
        'cpu_run': True,
        'm896_monitor_value': 0,
        'receiver_state_900_cleared': True,
        'receiver_reason_310_cleared': True,
        'epoch_lease_nonzero_verified': True,
        'battery_error_1600_cleared': True,
        'gs02_gs06_gs07_gs08_gs16_accepted': True,
        'receiver_test_procedure_approved': True,
        'recovery_procedure_approved': True,
        'motion_isolated': True,
        'physical_outputs_inhibited': True,
        'z_axis_load_secured': True,
        'other_gateway_writers_stopped': True,
        'single_test_transaction_only': True,
    }
    for key, expected in exact.items():
        if record.get(key) != expected:
            reasons.append(f'APPROVAL_FIELD_MISMATCH:{key}')
    for key in ('approved_epoch', 'approved_lease'):
        if type(record.get(key)) is not int or not 1 <= record[key] < 0xffffffff:
            reasons.append(f'APPROVAL_FIELD_INVALID:{key}')
    for key in ('approved_by', 'approved_at_utc', 'motion_isolation_evidence',
                'receiver_recovery_evidence', 'test_id', 'gx_online_compare_evidence'):
        if not isinstance(record.get(key), str) or not record[key].strip():
            reasons.append(f'APPROVAL_FIELD_MISSING:{key}')
    for key, path in paths.items():
        if path is not None and path.is_file() and record.get(key) != _sha256(path):
            reasons.append(f'EVIDENCE_SHA256_MISMATCH:{key}')
    trace = paths['revd_runtime_trace_sha256']
    if trace and trace.is_file():
        try:
            events = [json.loads(line)['event'] for line in
                      trace.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
            if any(required not in events for required in
                   ('GS02_PASS', 'GS06_PASS', 'GS07_GS08_PASS', 'GS16_PASS', 'RUN_COMPLETE')):
                reasons.append('REVD_RUNTIME_MILESTONES_MISSING')
        except (OSError, ValueError, KeyError):
            reasons.append('REVD_RUNTIME_TRACE_INVALID')
    return record, reasons



def no_write_ledger_gates(path, test_id, sequence, *, expected_gxw_sha256=None,
                          resume_after_no_write=False):
    """Fail-closed audit of a prior LIVE preflight that provably never prepared a write.

    The ledger is append-only.  Explicit resumption does not erase an attempt,
    and ANY PREPARED, unknown, incomplete, or ambiguous entry permanently blocks
    a second send through this one-shot entrypoint.
    """
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        return []
    if not resume_after_no_write:
        return ['ONE_REAL_TRANSACTION_LEDGER_ALREADY_CONTAINS_AN_ATTEMPT']
    try:
        entries = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    except (OSError, ValueError, UnicodeError):
        return ['LIVE_LEDGER_UNREADABLE_OR_INVALID']
    if not entries or any(not isinstance(e, dict) for e in entries):
        return ['LIVE_LEDGER_INVALID_ENTRY']
    if len(entries) % 2:
        return ['LIVE_LEDGER_INCOMPLETE_ATTEMPT']
    for index in range(0, len(entries), 2):
        auth, terminal = entries[index:index + 2]
        if (auth.get('state') != 'LIVE_ATTEMPT_AUTHORIZED'
                or auth.get('test_id') != test_id
                or type(auth.get('sequence')) is not int or auth['sequence'] != sequence
                or type(auth.get('revd_gxw_sha256')) is not str
                or auth['revd_gxw_sha256'] != expected_gxw_sha256):
            return ['LIVE_LEDGER_AUTHORIZATION_MISMATCH_OR_UNKNOWN_WRITE']
        if (terminal.get('state') != 'BLOCKED_PREFLIGHT_NO_WRITE'
                or type(terminal.get('sequence')) is not int
                or terminal['sequence'] != sequence
                or terminal.get('plc_write_possible') is not False
                or terminal.get('write_datagrams_attempted', 'NOT_NULL') is not None
                or terminal.get('automatic_resend') is not False):
            return ['LIVE_LEDGER_NOT_PROVEN_ZERO_WRITE']
    return []


def preflight_revd(session, publisher, timeout_seconds):
    """READ ONLY: inspect the currently attached physical PLC, with zero writes."""
    status = dict(schema_version=SCHEMA, generated_at_utc=utc_now(),
                  mode='REVD_PREFLIGHT_READ_ONLY', transaction_state='READ_FAILED',
                  plc_write_performed=False, write_datagrams=0, ack_valid=False,
                  blockers=[], session_directory=str(session))
    try:
        exchange = MCMailboxUDPExchange('192.168.0.10', 5040,
                                        timeout_seconds=timeout_seconds)
        ack = read_stable_raw_ack(exchange)
        if ack == [0] * 16:
            cold = read_bootstrap_revd(exchange)
            status.update(transaction_state='COLD_ACK_PREFLIGHT_PASS',
                          reason='ACK not yet published; read-only cold-start preconditions valid',
                          epoch=cold['epoch'], lease=cold['lease'],
                          accepted_count=cold['accepted_count_before'],
                          ack_unpublished=True, ack_valid=False,
                          motion_isolation_verified=False)
        else:
            validate_ack_snapshot(ack)
            status.update(transaction_state='PUBLISHED_ACK_READ_PASS',
                          reason='ACK published and CRC-valid; READY must be checked separately',
                          epoch=get32(ack, 4), lease=get32(ack, 6),
                          accepted_count=get32(ack, 12),
                          ack_ready=ack[2], ack_status=ack[3],
                          ack_unpublished=False, ack_valid=True,
                          motion_isolation_verified=False)
    except Exception as exc:
        status.update(transaction_state='READ_FAILED',
                      reason=f'{type(exc).__name__}: {exc}',
                      blockers=['REVD_READ_ONLY_PREFLIGHT_NOT_VALID'])
    atomic_write_json(session / 'status.json', status)
    publisher.publish(status)
    return status


def dry_run(sequence, label, session, publisher):
    test_id = 'DRY-RUN-PREVIEW'
    record = fixture(test_id, label)
    words = encode_record(record, sequence, 1, 1)
    writer = MailboxWriter()
    preview = {
        'commit_invalidate_frame_hex': writer.write(TX + 63, [0]).hex(' '),
        'staging_frame_hex': writer.write(TX, words[:63]).hex(' '),
        'commit_publish_frame_hex': writer.write(TX + 63, [words[63]]).hex(' '),
        'ack_read_frame_hex': writer.read_ack().hex(' '),
        'words': words,
    }
    status = dict(schema_version=SCHEMA, generated_at_utc=utc_now(), mode='DRY_RUN',
                  transaction_state='BLOCKED', reason='BLOCKED — NO PLC WRITE',
                  test_id=test_id, sequence=sequence, epoch=1, lease=1,
                  preview_values_not_from_plc=True, source='SIMULATED_TEST', test_mode=1,
                  tx_range='D1000-D1063', ack_range='D1100-D1115',
                  plc_write_performed=False, write_datagrams=0, ack_valid=False,
                  ack_status='NOT_READ', rtt_ms=None, job_done='UNKNOWN',
                  motion_done='UNKNOWN', motion_isolation_verified=False,
                  blockers=['LIVE_MODE_NOT_REQUESTED',
                            'REVD_OPERATOR_APPROVAL_NOT_PROVIDED',
                            'MOTION_ISOLATION_NOT_VERIFIED',
                            'LIVE_WRITE_NOT_REQUESTED'],
                  session_directory=str(session))
    atomic_write_json(session / 'frame_preview.json', preview)
    atomic_write_json(session / 'status.json', status)
    publisher.publish(status)
    return status


def run_live(args, session, publisher):
    with exclusive_writer_lock(WRITER_LOCK):
        return _run_live_locked(args, session, publisher)


def _run_live_locked(args, session, publisher):
    approval, reasons = approval_gates(args.revd_project, args.revd_main,
                                       args.revd_trace, args.approval_record, args.sequence)
    if args.confirm != CONFIRMATION:
        reasons.append('EXACT_OPERATOR_CONFIRMATION_MISSING')
    reasons.extend(no_write_ledger_gates(
        LEDGER, approval.get('test_id') if approval else None, args.sequence,
        expected_gxw_sha256=approval.get('revd_gxw_sha256') if approval else None,
        resume_after_no_write=args.resume_after_no_write))
    if reasons:
        status = dict(schema_version=SCHEMA, generated_at_utc=utc_now(), mode='LIVE_REQUESTED',
                      transaction_state='BLOCKED', reason='BLOCKED — NO PLC WRITE',
                      test_id=approval.get('test_id') if approval else None,
                      sequence=args.sequence, epoch=None, lease=None,
                      source='SIMULATED_TEST', test_mode=1,
                      plc_write_performed=False, write_datagrams=0,
                      ack_valid=False, ack_status='NOT_READ', rtt_ms=None,
                      job_done='UNKNOWN', motion_done='UNKNOWN', motion_isolation_verified=False,
                      blockers=reasons, session_directory=str(session))
        atomic_write_json(session / 'status.json', status); publisher.publish(status)
        return status

    record = fixture(approval['test_id'], args.quality)
    start = time.perf_counter()
    _append(LEDGER, dict(state='LIVE_ATTEMPT_AUTHORIZED', at_utc=utc_now(),
                         test_id=approval['test_id'], sequence=args.sequence,
                         revd_gxw_sha256=approval['revd_gxw_sha256']))
    exchange = MCMailboxUDPExchange('192.168.0.10', 5040,
                                    timeout_seconds=args.socket_timeout)

    prepared_written = False

    def prepared(value):
        nonlocal prepared_written
        _append(LEDGER, dict(at_utc=utc_now(), **value))
        prepared_written = True

    try:
        result = send_one_test_transaction(exchange, record, args.sequence,
                                           ack_timeout_s=args.ack_timeout,
                                           prepared_callback=prepared,
                                           bootstrap_revd=True,
                                           expected_epoch=approval['approved_epoch'],
                                           expected_lease=approval['approved_lease'])
    except Exception as exc:
        # Before the durable PREPARED record no Mailbox writes are possible.
        # Afterwards the physical outcome is unknown: NEVER automatically resend.
        result = dict(state=('UNCERTAIN_EXCEPTION_CHECK_LEDGER' if prepared_written
                             else 'BLOCKED_PREFLIGHT_NO_WRITE'), sequence=args.sequence,
                      error=f'{type(exc).__name__}: {exc}', automatic_resend=False,
                      plc_write_possible=prepared_written, write_datagrams_attempted=None)
    elapsed = (time.perf_counter() - start) * 1000
    _append(LEDGER, dict(at_utc=utc_now(), **result))
    passed = result['state'] == 'ACK_VALID'
    possibly_written = result.get('plc_write_possible',
                                  (result.get('write_datagrams_attempted') or 0) > 0)
    status = dict(schema_version=SCHEMA, generated_at_utc=utc_now(), mode='LIVE',
                  transaction_state='ACK_VALID' if passed else result['state'],
                  reason=None if passed else 'STOP — RECONCILIATION REQUIRED',
                  test_id=approval['test_id'], sequence=args.sequence,
                  epoch=result.get('epoch'), lease=result.get('lease'),
                  payload_crc32=result.get('payload_crc32'),
                  source='SIMULATED_TEST', test_mode=1,
                  plc_write_performed=(None if possibly_written and not passed else
                                       (result.get('write_count', 0) > 0)),
                  plc_write_possible=possibly_written,
                  write_datagrams=result.get('write_count', 0),
                  write_datagrams_attempted=result.get('write_datagrams_attempted', 0),
                  ack_valid=passed,
                  ack_status=result.get('ack_status', 'UNKNOWN'), rtt_ms=elapsed,
                  accepted_count_before=result.get('accepted_count_before'),
                  accepted_count_after=result.get('accepted_count_after'),
                  automatic_resend=False, job_done='UNKNOWN', motion_done='UNKNOWN',
                  motion_isolation_operator_attested=True, motion_isolation_telemetry_verified=False,
                  blockers=[], session_directory=str(session))
    atomic_write_json(session / 'status.json', status); publisher.publish(status)
    return status


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--resume-after-no-write', action='store_true',
                        help='Explicitly reconcile an intact ledger of prior preflight blocks with ZERO PLC writes')
    parser.add_argument('--preflight-revd', action='store_true',
                        help='Read-only cold ACK, Epoch/Lease, queue and bridge snapshot')
    parser.add_argument('--sequence', type=int, default=1)
    parser.add_argument('--quality', choices=('OK', 'MISSING', 'BROKEN', 'WRONG_MODEL'), default='OK')
    parser.add_argument('--revd-project', default=r'D:\PLC\phase30_revD_clean\RevD_CLEAN.gxw')
    parser.add_argument('--revd-main', default=r'D:\PLC\phase30_revD_clean\MAIN_GX_EXPORTED.csv')
    parser.add_argument('--revd-trace', default=r'D:\PLC\phase30_revD_clean\RUNTIME_TRACE.jsonl')
    parser.add_argument('--approval-record')
    parser.add_argument('--confirm', default='')
    parser.add_argument('--socket-timeout', type=float, default=1.0)
    parser.add_argument('--ack-timeout', type=float, default=2.0)
    args = parser.parse_args(argv)
    if args.live and args.preflight_revd:
        parser.error('--live and --preflight-revd are mutually exclusive')
    if args.resume_after_no_write and not args.live:
        parser.error('--resume-after-no-write is only valid with --live')
    if not 1 <= args.sequence < 2**32:
        parser.error('sequence must be uint32 nonzero')
    session = RUNTIME / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    session.mkdir(parents=True, exist_ok=False)
    publisher = AtomicJSONPublisher(ACTIVE_STATUS)
    try:
        if args.preflight_revd:
            status = preflight_revd(session, publisher, args.socket_timeout)
        elif args.live:
            status = run_live(args, session, publisher)
        else:
            status = dry_run(args.sequence, args.quality, session, publisher)
    finally:
        publisher.close()
    print(json.dumps(status, indent=2, allow_nan=False))
    return 0 if status['transaction_state'] in (
        'BLOCKED', 'ACK_VALID', 'COLD_ACK_PREFLIGHT_PASS', 'PUBLISHED_ACK_READ_PASS'
    ) else 2


if __name__ == '__main__':
    raise SystemExit(main())
