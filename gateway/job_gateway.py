"""Offline Phase09C lifecycle/queue around the existing V2 TEST sender.

Real Vision Candidates are durably recorded and fail closed. Only independent
SIMULATED_TEST fixtures may enter the existing Mailbox V2 simulator. Receipt
ACK never implies PLC active, motion done, or job done.
"""
from copy import deepcopy
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time

from gateway.job_candidates import (VERSION as CANDIDATE_VERSION, attach_quality_result,
                                    candidate_id, gateway_admission)
from gateway.plc.result_mailbox import TX, encode_production_record
from gateway.plc.mc_udp import build_mailbox_frame, parse_mailbox_response, MCReadError
from gateway.plc.production_authority import read_reconciliation_snapshot


STATES = ('OBSERVED', 'CANDIDATE', 'QUALITY_EVALUATED', 'ELIGIBLE', 'INELIGIBLE',
          'QUEUED', 'SENT', 'MAILBOX_ACKED', 'PLC_JOB_ACTIVE', 'MOTION_DONE',
          'JOB_DONE', 'FAILED', 'EXPIRED')
TERMINAL = {'INELIGIBLE', 'JOB_DONE', 'FAILED', 'EXPIRED'}
TRANSITIONS = {
    None: {'OBSERVED'}, 'OBSERVED': {'CANDIDATE'},
    'CANDIDATE': {'QUALITY_EVALUATED', 'CANDIDATE', 'FAILED'},
    'QUALITY_EVALUATED': {'ELIGIBLE', 'INELIGIBLE'},
    'ELIGIBLE': {'QUEUED', 'EXPIRED'},
    'QUEUED': {'QUEUED', 'SENT', 'FAILED', 'EXPIRED'},
    'SENT': {'SENT', 'MAILBOX_ACKED', 'FAILED'},
    'MAILBOX_ACKED': {'MAILBOX_ACKED', 'PLC_JOB_ACTIVE', 'FAILED'},
    'PLC_JOB_ACTIVE': {'PLC_JOB_ACTIVE', 'MOTION_DONE', 'JOB_DONE', 'FAILED', 'EXPIRED'},
    'MOTION_DONE': {'JOB_DONE', 'FAILED'},
    'INELIGIBLE': {'INELIGIBLE'}, 'JOB_DONE': {'JOB_DONE'},
    'FAILED': {'FAILED'}, 'EXPIRED': {'EXPIRED'},
}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def identity_key(record):
    values = [record.get(k) for k in ('vision_session_id', 'tracking_generation', 'object_uid')]
    if any(not isinstance(v, str) or not v for v in values):
        raise ValueError('Session/generation/object UID identity required')
    return '/'.join(values)


class LifecycleLedger:
    """Append-only, hash-chained JSONL. One current state per full identity."""
    def __init__(self, path, *, clock_ns=time.time_ns):
        self.path, self.clock_ns = Path(path), clock_ns
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events, self.current, self.payload_digest = [], {}, {}
        previous = '0'*64
        if self.path.exists():
            for expected, line in enumerate(self.path.read_text(encoding='utf-8').splitlines(), 1):
                event = json.loads(line)
                digest = event.pop('event_hash')
                if (event.get('event_index') != expected or event.get('previous_hash') != previous
                        or sha256(_canonical(event).encode()).hexdigest() != digest):
                    raise ValueError('Lifecycle ledger is truncated, reordered, or modified')
                event['event_hash'] = digest
                self.events.append(event)
                previous = digest
                self.current[event['identity_key']] = event['state']
                if event['event'] == 'CANDIDATE_RECORDED':
                    self.payload_digest[event['identity_key']] = event['payload_sha256']
        self._last_hash = previous

    def append(self, key, state, event, **details):
        if state not in STATES:
            raise ValueError('Unknown lifecycle state')
        previous = self.current.get(key)
        if state not in TRANSITIONS.get(previous, set()):
            raise ValueError(f'Invalid lifecycle transition {previous}->{state}')
        row = dict(event_index=len(self.events)+1, timestamp_ns=self.clock_ns(),
                   identity_key=key, previous_state=previous, state=state,
                   event=event, previous_hash=self._last_hash, **deepcopy(details))
        row['event_hash'] = sha256(_canonical(row).encode()).hexdigest()
        with self.path.open('a', encoding='utf-8') as stream:
            stream.write(_canonical(row)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        self.events.append(row)
        self.current[key], self._last_hash = state, row['event_hash']
        return deepcopy(row)

    def record_candidate(self, candidate):
        if candidate.get('schema_version') != CANDIDATE_VERSION:
            raise ValueError('Unsupported Candidate version')
        key = identity_key(candidate)
        if candidate.get('job_id') != candidate_id(candidate['observation']):
            raise ValueError('Candidate ID does not match full Vision identity')
        digest = sha256(_canonical(candidate).encode()).hexdigest()
        known = self.payload_digest.get(key)
        if known:
            if known != digest:
                raise ValueError('Same identity has conflicting Candidate payload')
            return dict(status='DUPLICATE_CANDIDATE', identity_key=key,
                        state=self.current[key], payload_sha256=digest)
        self.append(key, 'OBSERVED', 'OBSERVATION_ACCEPTED_FOR_AUDIT',
                    source=candidate.get('source'), job_id=candidate['job_id'])
        self.append(key, 'CANDIDATE', 'CANDIDATE_RECORDED', source=candidate.get('source'),
                    job_id=candidate['job_id'], payload_sha256=digest,
                    quality_status=candidate.get('quality_status', 'UNKNOWN'),
                    timing_status=candidate.get('timing', {}).get('status', 'UNKNOWN'))
        self.payload_digest[key] = digest
        admission = gateway_admission(candidate)
        self.append(key, 'CANDIDATE', 'PRODUCTION_ADMISSION_BLOCKED',
                    eligibility='UNKNOWN_NOT_EVALUATED', admission=admission)
        return dict(status='CANDIDATE_RECORDED_BLOCKED', identity_key=key,
                    state='CANDIDATE', admission=admission)


class MailboxWriterOwner:
    """OS-released single-writer lease; lock lifetime covers a gateway session."""
    def __init__(self, path):
        self.path, self.stream, self.active = Path(path), None, False

    def __enter__(self):
        import msvcrt
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open('a+b')
        if not self.path.stat().st_size:
            self.stream.write(b'0'); self.stream.flush()
        self.stream.seek(0)
        try:
            msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            self.stream.close(); self.stream = None
            raise RuntimeError('Mailbox writer is already owned by another gateway') from exc
        self.active = True
        return self

    def __exit__(self, exc_type, exc, traceback):
        import msvcrt
        if self.active:
            self.stream.seek(0)
            msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
        self.active = False
        if self.stream:
            self.stream.close()


class OneJobProductionSender:
    """One explicitly authorized Source 2 transaction through the existing MC exchange.

    Construction is inert. ``send_one`` has no write retry and requires the OS
    writer lock, the evaluated WRITE+MOTION gates, an exact one-job grant and a
    durable AuthorityAudit. Executor readback is receipt evidence only; it does
    not imply QD75 completion or physical Job DONE.
    """
    def __init__(self, exchange, owner, audit, *, clock=time.monotonic,
                 sleep=time.sleep, readback_timeout_s=2.0):
        if not callable(exchange):
            raise TypeError('Existing callable MC exchange required')
        if not isinstance(owner, MailboxWriterOwner):
            raise TypeError('MailboxWriterOwner required')
        if not hasattr(audit, 'append') or not hasattr(audit, 'rows'):
            raise TypeError('Durable AuthorityAudit required')
        if (type(readback_timeout_s) not in (int, float) or isinstance(readback_timeout_s, bool)
                or not math.isfinite(readback_timeout_s) or not .1 <= readback_timeout_s <= 10):
            raise ValueError('Finite readback timeout 0.1..10 seconds required')
        self.exchange, self.owner, self.audit = exchange, owner, audit
        self.clock, self.sleep = clock, sleep
        self.readback_timeout_s = float(readback_timeout_s)
        self._used = False

    def _audit(self, event, grant, details):
        actor = grant.get('operator_id')
        return self.audit.append(event, actor_id=actor,
            actor_name=grant.get('operator_name') or actor, details=details)

    def _unresolved_prepared(self):
        pending = set()
        for row in self.audit.rows:
            details = row.get('details') or {}
            identity = details.get('transaction_identity')
            if row.get('event') == 'PRODUCTION_TX_PREPARED' and identity:
                pending.add(identity)
            elif row.get('event') == 'PRODUCTION_TX_CORRELATED':
                pending.discard(identity)
        return pending

    def send_one(self, record, sequence, epoch, lease, *, authority_evaluator, grant):
        if self._used:
            raise PermissionError('This sender instance already attempted its one Job')
        if not self.owner.active:
            raise PermissionError('Acquire the single MailboxWriterOwner before production send')
        if not callable(authority_evaluator):
            raise TypeError('Fresh authority evaluator callback required')
        authority = authority_evaluator()
        identity = authority.get('write_identity') or {}
        if authority.get('write_authorized') is not True or authority.get('motion_permitted') is not True:
            raise PermissionError('Fresh evaluated WRITE and MOTION authority required')
        if (grant.get('one_job') is not True or grant.get('revoked') is not False
                or not grant.get('job_id') or grant.get('job_id') != record.get('job_id')):
            raise PermissionError('Exact active one-Job grant does not match Source 2 record')
        if (identity.get('job_id') != record.get('job_id')
                or identity.get('epoch') != epoch or identity.get('lease') != lease):
            raise PermissionError('Fresh authority identity does not match transaction')
        if self._unresolved_prepared():
            raise PermissionError('Durable journal has an unresolved production transaction')
        words = encode_production_record(record, sequence, epoch, lease)
        transaction_identity = f'{epoch}:{lease}:{sequence}:{record["job_id"]}'
        prepared = dict(transaction_identity=transaction_identity, job_id=record['job_id'],
                        sequence=sequence, epoch=epoch, lease=lease,
                        payload_crc32=words[61] | words[62] << 16,
                        automatic_resend=False, motion_done='UNKNOWN', job_done='UNKNOWN')
        self._audit('PRODUCTION_TX_PREPARED', grant, prepared)
        self._used = True
        frames = (
            build_mailbox_frame(TX + 63, 1, allowlist=((TX, TX + 63),), words=[0]),
            build_mailbox_frame(TX, 63, allowlist=((TX, TX + 63),), words=words[:63]),
            build_mailbox_frame(TX + 63, 1, allowlist=((TX, TX + 63),), words=[words[63]]),
        )
        attempted = written = 0
        try:
            for frame in frames:
                attempted += 1
                parse_mailbox_response(self.exchange(frame), write=True)
                written += 1
        except (OSError, MCReadError, ValueError) as exc:
            result = {**prepared, 'state': 'UNCERTAIN_WRITE_RESPONSE',
                      'write_datagrams_attempted': attempted, 'write_count': written,
                      'plc_write_possible': attempted > 0, 'automatic_resend': False,
                      'error_type': type(exc).__name__}
            self._audit('PRODUCTION_TX_UNCERTAIN', grant, result)
            return result
        deadline = self.clock() + self.readback_timeout_s
        last_error = None
        while self.clock() < deadline:
            try:
                snapshot = read_reconciliation_snapshot(self.exchange)
                if (snapshot.get('coherent') is True
                        and snapshot.get('epoch') == epoch
                        and snapshot.get('lease') in (lease, lease + 1)):
                    locations = [name for name in ('active_identity', 'queue_identity',
                                 'retired_identity', 'terminal_identity')
                                 if snapshot.get(name) == words]
                    if locations:
                        result = {**prepared, 'state': 'PLC_RECEIVED_CORRELATED',
                                  'correlated_locations': locations,
                                  'executor_state': snapshot['executor'].get('executor_state'),
                                  'write_datagrams_attempted': attempted,
                                  'write_count': written, 'automatic_resend': False,
                                  'motion_done': 'UNKNOWN', 'job_done': 'UNKNOWN'}
                        self._audit('PRODUCTION_TX_CORRELATED', grant, result)
                        return result
            except (OSError, MCReadError, ValueError, KeyError, TypeError) as exc:
                last_error = type(exc).__name__
            self.sleep(min(.05, max(0, deadline - self.clock())))
        result = {**prepared, 'state': 'UNCERTAIN_EXECUTOR_READBACK',
                  'write_datagrams_attempted': attempted, 'write_count': written,
                  'plc_write_possible': True, 'automatic_resend': False,
                  'last_read_error': last_error, 'motion_done': 'UNKNOWN',
                  'job_done': 'UNKNOWN'}
        self._audit('PRODUCTION_TX_UNCERTAIN', grant, result)
        return result


class OfflineJobGateway:
    """PC queue + lifecycle. Sender remains the sole V2 transaction manager."""
    def __init__(self, sender, ledger, owner, *, queue_capacity=8, clock=time.monotonic):
        if sender.writer.mode != 'SIMULATED':
            raise PermissionError('Phase09C gateway is simulator-only')
        if type(queue_capacity) is not int or queue_capacity <= 0:
            raise ValueError('Positive PC queue capacity required')
        self.sender, self.ledger, self.owner = sender, ledger, owner
        self.queue_capacity, self.clock = queue_capacity, clock
        self.pending, self.uncertain = [], {}
        reservations = {}
        unknown = {}
        for event in self.ledger.events:
            if event['event'] == 'PC_TEST_QUEUE_RESERVED':
                reservations[event['identity_key']] = dict(key=event['identity_key'],
                    record=deepcopy(event['record']), created=event['created_clock_value'],
                    max_age_s=event['max_age_s'])
            if event['event'] == 'ACK_OUTCOME_UNKNOWN':
                unknown[event['identity_key']] = event['sequence']
        for key, item in reservations.items():
            state = self.ledger.current.get(key)
            if state == 'QUEUED':
                self.pending.append(item)
            elif state == 'SENT' and key in unknown:
                self.uncertain[unknown[key]] = item
        if len(self.pending) > self.queue_capacity:
            raise ValueError('Recovered PC queue exceeds configured capacity')

    def ingest_candidate(self, candidate):
        """Record real/replay Candidate; never coerce provenance or enqueue V2."""
        result = self.ledger.record_candidate(candidate)
        result.update(queued=False, mailbox_called=False, eligible_for_motion=False)
        return result

    def ingest_quality_result(self, candidate, quality_result):
        """Record a final quality result; physical eligibility remains fail-closed."""
        view = attach_quality_result(candidate, quality_result)
        key = identity_key(candidate)
        if key not in self.ledger.payload_digest:
            raise ValueError('Record immutable Candidate before its QualityResult')
        if self.ledger.current.get(key) != 'CANDIDATE':
            return dict(status='QUALITY_RESULT_ALREADY_RECORDED', state=self.ledger.current.get(key),
                        queued=False, eligible_for_motion=False)
        digest = sha256(_canonical(quality_result).encode()).hexdigest()
        if not quality_result['quality_valid']:
            self.ledger.append(key, 'CANDIDATE', 'QUALITY_EVALUATION_BLOCKED',
                               quality_result_sha256=digest,
                               rejection_reason=quality_result.get('rejection_reason'),
                               eligible_for_motion=False)
            return dict(status='QUALITY_UNKNOWN_BLOCKED', state='CANDIDATE', view=view,
                        queued=False, mailbox_called=False, eligible_for_motion=False)
        self.ledger.append(key, 'QUALITY_EVALUATED', 'QUALITY_RESULT_RECORDED',
                           quality_result_sha256=digest, class_code=quality_result['class_code'],
                           quality_label=quality_result['quality_label'], recipe_revision=quality_result['recipe_revision'])
        self.ledger.append(key, 'INELIGIBLE', 'MOTION_GATES_REMAIN_CLOSED',
                           reasons=view['motion_gate_reasons'], coordinates_valid=False,
                           encoder_snapshot_valid=False, source2_protocol_approved=False,
                           eligible_for_motion=False)
        return dict(status='QUALITY_RECORDED_MOTION_BLOCKED', state='INELIGIBLE', view=view,
                    queued=False, mailbox_called=False, eligible_for_motion=False)

    def enqueue_test(self, record, *, max_age_s=2):
        if (record.get('source_mode') != 'SIMULATED_TEST' or record.get('test_mode') is not True
                or record.get('machine_ready') is not False or record.get('pick_target') is not None):
            raise ValueError('Independent SIMULATED_TEST fixture required')
        if (type(max_age_s) not in (int, float) or isinstance(max_age_s, bool)
                or not math.isfinite(max_age_s) or max_age_s <= 0):
            raise ValueError('Explicit finite positive TEST age policy required')
        key = identity_key(record)
        digest = sha256(_canonical(record).encode()).hexdigest()
        if key in self.ledger.current:
            return dict(status='DUPLICATE_TEST_IDENTITY', state=self.ledger.current[key], queued=False)
        if len(self.pending) >= self.queue_capacity:
            return dict(status='PC_QUEUE_FULL', state=None, queued=False)
        now = self.clock()
        self.ledger.append(key, 'OBSERVED', 'TEST_FIXTURE_OBSERVED', source='SIMULATED_TEST')
        self.ledger.append(key, 'CANDIDATE', 'TEST_FIXTURE_CANDIDATE', payload_sha256=digest)
        self.ledger.append(key, 'QUALITY_EVALUATED', 'TEST_LABEL_EVALUATED',
                           quality_label=record.get('quality_label'), production_quality=False)
        label = record.get('quality_label')
        if label not in ('OK', 'MISSING', 'BROKEN', 'WRONG_MODEL'):
            self.ledger.append(key, 'INELIGIBLE', 'INVALID_TEST_CLASS',
                               eligible_for_motion=False)
            return dict(status='INELIGIBLE_INVALID_TEST_CLASS', state='INELIGIBLE', queued=False)
        self.ledger.append(key, 'ELIGIBLE', 'ELIGIBLE_FOR_V2_TEST_RECEIPT_ONLY',
                           eligible_for_motion=False, class_route='PASSAGE_PENDING' if label == 'OK' else 'NG_TEST_ONLY')
        self.ledger.append(key, 'QUEUED', 'PC_TEST_QUEUE_RESERVED',
                           pc_queue_capacity=self.queue_capacity, receiver_cache_capacity='INDEPENDENT',
                           record=deepcopy(record), created_clock_value=now, max_age_s=max_age_s)
        self.pending.append(dict(key=key, record=deepcopy(record), created=now, max_age_s=max_age_s))
        return dict(status='QUEUED', state='QUEUED', queued=True, position=len(self.pending))

    def _require_owner(self):
        if not self.owner.active:
            raise PermissionError('Acquire the single MailboxWriterOwner before draining')

    def drain_one(self):
        self._require_owner()
        if self.uncertain:
            return dict(status='BLOCKED_UNCERTAIN_TRANSACTION', state='SENT',
                        sequences=sorted(self.uncertain))
        if not self.pending:
            return dict(status='EMPTY', state=None)
        item = self.pending[0]
        if self.clock()-item['created'] > item['max_age_s']:
            self.pending.pop(0)
            self.ledger.append(item['key'], 'EXPIRED', 'PC_QUEUE_AGE_EXPIRED',
                               eligible_for_motion=False)
            return dict(status='EXPIRED', state='EXPIRED')
        queued = self.sender.enqueue(item['record'], max_age_s=item['max_age_s'])
        if queued['state'] != 'QUEUED':
            self.ledger.append(item['key'], 'QUEUED', 'SENDER_BACKPRESSURE', sender_result=queued)
            return dict(status='BACKPRESSURE', state='QUEUED', sender_result=queued)
        result = self.sender.drain_one()
        state, sequence = result['state'], result.get('sequence', 0)
        if state == 'DELIVERED':
            self.ledger.append(item['key'], 'SENT', 'V2_TEST_TRANSACTION_SENT', sequence=sequence)
            self.ledger.append(item['key'], 'MAILBOX_ACKED', 'V2_TEST_RECEIPT_ACKED', sequence=sequence,
                               ack_status=result.get('ack_status'),
                               receipt_only=True, plc_job_active='UNKNOWN', motion_done='UNKNOWN', job_done='UNKNOWN')
            self.pending.pop(0)
            return dict(status='MAILBOX_ACKED', state='MAILBOX_ACKED', sequence=sequence,
                        receipt_only=True, job_done=False, motion_done=False)
        if state in ('NOT_READY', 'QUEUE_FULL', 'UNKNOWN_PREFLIGHT_ACK', 'BLOCKED_PENDING_TRANSACTION'):
            self.ledger.append(item['key'], 'QUEUED', 'GATEWAY_BACKPRESSURE', sender_result=result)
            return dict(status='BACKPRESSURE', state='QUEUED', sender_result=result)
        if state == 'REJECTED' and result.get('ack_status') in ('QUEUE_FULL', 'NOT_READY'):
            self.ledger.append(item['key'], 'QUEUED', 'PLC_RECEIVER_BACKPRESSURE', sender_result=result)
            return dict(status='BACKPRESSURE', state='QUEUED', sender_result=result)
        if state in ('UNKNOWN_ACK_TIMEOUT', 'UNKNOWN_ACK_ACCEPTED_COUNT',
                     'UNKNOWN_ACK_NOT_TERMINAL', 'UNKNOWN_REQUIRES_RECONCILIATION'):
            self.ledger.append(item['key'], 'SENT', 'ACK_OUTCOME_UNKNOWN', sequence=sequence,
                               sender_result=result, automatic_replay=False)
            self.uncertain[sequence] = item
            self.pending.pop(0)
            return dict(status='ACK_OUTCOME_UNKNOWN', state='SENT', sequence=sequence)
        self.pending.pop(0)
        self.ledger.append(item['key'], 'FAILED', 'TEST_TRANSACTION_FAILED',
                           sequence=sequence, sender_result=result, automatic_replay=False)
        return dict(status='FAILED', state='FAILED', sender_result=result)

    def reconcile(self, sequence):
        """Explicit read/reconcile of the same durable sequence; never auto-replay."""
        self._require_owner()
        item = self.uncertain.get(sequence)
        if item is None:
            raise ValueError('No uncertain transaction with this sequence')
        result = self.sender.recover(sequence)
        if result['state'] == 'DELIVERED':
            self.ledger.append(item['key'], 'MAILBOX_ACKED', 'V2_TEST_RECEIPT_RECONCILED',
                               sequence=sequence, ack_status=result.get('ack_status'), receipt_only=True,
                               plc_job_active='UNKNOWN', motion_done='UNKNOWN', job_done='UNKNOWN')
            del self.uncertain[sequence]
            return dict(status='MAILBOX_ACKED', state='MAILBOX_ACKED', sequence=sequence,
                        receipt_only=True, job_done=False, motion_done=False)
        if result['state'] == 'UNKNOWN_PLC_RESET':
            self.ledger.append(item['key'], 'FAILED', 'PLC_EPOCH_ROTATED_OUTCOME_UNKNOWN',
                               sequence=sequence, automatic_replay=False)
            del self.uncertain[sequence]
            return dict(status='FAILED_UNKNOWN_AFTER_RESET', state='FAILED', sequence=sequence)
        self.ledger.append(item['key'], 'SENT', 'RECONCILIATION_STILL_UNKNOWN',
                           sequence=sequence, sender_result=result, automatic_replay=False)
        return dict(status='STILL_UNKNOWN', state='SENT', sequence=sequence)

    def record_bridge_state(self, *args, **kwargs):
        raise PermissionError('No approved PLC bridge identity/status contract; ACK is receipt only')


class BlockedVisionGateway:
    """Canonical REAL Vision intake with no sender or PLC-write capability."""
    def __init__(self, ledger):
        self.ledger = ledger

    def ingest_candidate(self, candidate):
        result = self.ledger.record_candidate(candidate)
        result.update(queued=False, mailbox_called=False, eligible_for_motion=False)
        return result

    def ingest_quality_result(self, candidate, quality_result):
        view = attach_quality_result(candidate, quality_result)
        key = identity_key(candidate)
        if key not in self.ledger.payload_digest:
            raise ValueError('Record immutable Candidate before its QualityResult')
        if self.ledger.current.get(key) != 'CANDIDATE':
            return dict(status='QUALITY_RESULT_ALREADY_RECORDED',
                        state=self.ledger.current.get(key), queued=False,
                        mailbox_called=False, eligible_for_motion=False)
        digest = sha256(_canonical(quality_result).encode()).hexdigest()
        if not quality_result['quality_valid']:
            self.ledger.append(key, 'CANDIDATE', 'QUALITY_EVALUATION_BLOCKED',
                               quality_result_sha256=digest,
                               rejection_reason=quality_result.get('rejection_reason'),
                               eligible_for_motion=False)
            return dict(status='QUALITY_UNKNOWN_BLOCKED', state='CANDIDATE', view=view,
                        queued=False, mailbox_called=False, eligible_for_motion=False)
        self.ledger.append(key, 'QUALITY_EVALUATED', 'QUALITY_RESULT_RECORDED',
                           quality_result_sha256=digest,
                           class_code=quality_result['class_code'],
                           quality_label=quality_result['quality_label'],
                           recipe_revision=quality_result['recipe_revision'])
        self.ledger.append(key, 'INELIGIBLE', 'MOTION_GATES_REMAIN_CLOSED',
                           reasons=view['motion_gate_reasons'], coordinates_valid=False,
                           encoder_snapshot_valid=False, source2_protocol_approved=False,
                           eligible_for_motion=False)
        return dict(status='QUALITY_RECORDED_MOTION_BLOCKED', state='INELIGIBLE',
                    view=view, queued=False, mailbox_called=False,
                    eligible_for_motion=False)

    def record_bridge_state(self, *args, **kwargs):
        raise PermissionError('RevC diagnostic is not an approved terminal event API')
