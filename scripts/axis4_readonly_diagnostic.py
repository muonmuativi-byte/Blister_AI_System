"""Bounded operator diagnostic: ONLY D400:D401, 2 Hz for at most 10 seconds.

Default is offline preview. No Vision imports, PLC writes, retries or motion.
"""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import uuid

from gateway.plc.axis4_encoder import encoder_sample
from gateway.plc.mc_udp import MCReadConfig, MCReadError, MitsubishiMCUDPReader

ROOT = Path(__file__).resolve().parents[1]


def config_for_operator(confirmed=False, mode='stationary'):
    if mode not in ('stationary', 'dynamic'):
        raise ValueError('Unknown observation mode')
    return MCReadConfig(
        '192.168.0.10', 5040, 'D400', 'int32', timeout_seconds=.5,
        scale=.0001, offset=0, unit='mm', expected_raw=56406,
        readback_evidence='USER: SM403 DMOV U8\\G1150 D400; competing writers unchecked',
        gx_monitor_evidence='USER historical monitor: low=56406 high=0; not current expected value',
        active_open_setting_evidence='USER: built-in Ethernet UDP5040 Binary3E',
        user_approval=(f'Operator CLI confirms {mode} read-only D400:D401 session, '
                       '2Hz, <=10s, <=20requests') if confirmed else '',
    )


def read_sample(reader, clock_id, *, clock_ns=None):
    # Optional explicit timebase for the dual recorder; legacy diagnostic unchanged.
    start_ns = clock_ns() if clock_ns else None
    start = start_ns / 1e9 if clock_ns else time.monotonic()
    transport = None
    error_text = None
    try:
        transport = reader.read_once()
        end_ns = clock_ns() if clock_ns else None
        end = end_ns / 1e9 if clock_ns else time.monotonic()
        response = bytes.fromhex(transport['raw_response_hex'])
    except MCReadError as exc:
        end_ns = clock_ns() if clock_ns else None
        end = end_ns / 1e9 if clock_ns else time.monotonic()
        response = exc
        error_text = str(exc)
    now = clock_ns() / 1e9 if clock_ns else time.monotonic()
    if now < end or end < start:
        raise ValueError('Host clock moved backwards')
    result = encoder_sample(response, reader.config, request_start=start,
                            request_end=end, now=now, max_age_seconds=.5,
                            clock_id=clock_id, encoder_epoch='UNKNOWN')
    result.update(
        source='QD75MH4 Axis4 Md.101 mirror', evidence='LIVE_MC_DIAGNOSTIC',
        cpu_device_start='D400', word_count=2, encoder_epoch=None,
        encoder_epoch_status='UNKNOWN_NO_PLC_EPOCH',
        host_timestamp_monotonic=end, rtt_ms=(end-start)*1000,
        sample_age=None, sample_age_reason='PLC_SOURCE_TIMESTAMP_UNAVAILABLE',
        host_response_age_ms=(now-end)*1000,
        host_request_fresh=(now-start <= .5),
        mc_end_code=result['end_code'], error_reason=error_text,
        words=None if transport is None else transport['words'],
        raw_response_hex=(response.raw.hex(' ') if response.raw is not None else None)
        if isinstance(response, MCReadError) else response.hex(' '),
        request_hex=reader.preview().hex(' '),
        sender=None if transport is None else transport['sender'],
    )
    if clock_ns:
        result.update(request_start_ns=start_ns, request_end_ns=end_ns,
                      rtt_ms=(end_ns-start_ns)/1e6)
    return result


def observed_delta(row, previous):
    """Arithmetic only, NOT validated belt motion; no assumed PLC epoch/unwrap."""
    row.update(delta_mm=None, observed_direction='UNKNOWN',
               delta_valid=False, delta_status='NO_BASELINE')
    if previous is None:
        return
    if any(r['read_result'] != 'VALID_READ_RESPONSE' or not r['host_request_fresh']
           for r in (previous, row)):
        row['delta_status'] = 'READ_FAILED_OR_HOST_STALE'
        return
    if row['clock_id'] != previous['clock_id'] or row['request_start'] <= previous['request_end']:
        row['delta_status'] = 'CLOCK_OR_ORDER_INVALID'
        return
    if row['request_start'] - previous['request_start'] > 1.0:
        row['delta_status'] = 'HOST_SAMPLE_GAP'  # Diagnostic policy, not source freshness.
        return
    delta = row['raw_position_signed32'] - previous['raw_position_signed32']
    if abs(delta) >= 2**31:
        row['delta_status'] = 'RESET_OR_WRAP_UNRESOLVED'
        return
    row.update(delta_mm=delta*.0001,
               observed_direction='T+' if delta > 0 else 'T-' if delta < 0 else 'UNCHANGED',
               delta_status='ARITHMETIC_ONLY_EPOCH_ATOMICITY_UNVERIFIED')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--mode', choices=('stationary', 'dynamic'), default='stationary')
    parser.add_argument('--confirm-stationary-d400-d401-read-only', action='store_true')
    parser.add_argument('--confirm-dynamic-observation-safe', action='store_true',
                        help='Operator confirms safe conditions and sole control of existing JOG; read only')
    args = parser.parse_args(argv)
    stationary = args.confirm_stationary_d400_d401_read_only
    dynamic = args.confirm_dynamic_observation_safe
    if (args.mode == 'dynamic' and stationary) or (args.mode == 'stationary' and dynamic):
        parser.error('Confirmation must match observation mode')
    confirmed = dynamic if args.mode == 'dynamic' else stationary
    if args.live != confirmed:
        parser.error('LIVE requires --live and the confirmation flag for the selected mode')
    config = config_for_operator(confirmed, args.mode)
    reader = MitsubishiMCUDPReader(config)
    preview = dict(mode='LIVE_OPERATOR_SESSION' if args.live else 'DRY_RUN_OFFLINE',
                   observation_mode=args.mode,
                   config=asdict(config), request_hex=reader.preview().hex(' '),
                   max_requests=20, max_session_seconds=10, max_rate_hz=2,
                   stop_on_first_error=True)
    print(json.dumps(preview, ensure_ascii=False), flush=True)
    if not args.live:
        return 0
    session_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-' + uuid.uuid4().hex[:8]
    directory = ROOT / '.runtime' / 'axis4_encoder' / ('read-' + session_id)
    directory.mkdir(parents=True, exist_ok=False)
    rows = []
    status = 'COMPLETE'
    # Exclusive local lock prevents two copies of THIS diagnostic, not other PLC clients.
    lock = directory.parent / 'diagnostic.lock'
    try:
        owner = lock.open('x', encoding='utf-8')
    except FileExistsError:
        print('BLOCKED: diagnostic.lock exists; inspect other session before manual removal.')
        return 2
    try:
        with owner:
            owner.write(session_id)
            owner.flush()
            (directory / 'session.json').write_text(json.dumps(preview, indent=2), encoding='utf-8')
            deadline = time.monotonic() + 10
            with (directory / 'samples.jsonl').open('x', encoding='utf-8') as jf, \
                    (directory / 'samples.csv').open('x', encoding='utf-8', newline='') as cf:
                writer = None
                try:
                    for index in range(20):
                        if time.monotonic() >= deadline:
                            break
                        row = read_sample(reader, 'HOST_SESSION:' + session_id)
                        row['sample_index'] = index
                        row['observation_mode'] = args.mode
                        if args.mode == 'dynamic':
                            observed_delta(row, rows[-1] if rows else None)
                        rows.append(row)
                        jf.write(json.dumps(row, allow_nan=False) + '\n')
                        jf.flush()
                        if writer is None:
                            writer = csv.DictWriter(cf, fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow({k: json.dumps(v) if isinstance(v, (dict, list)) else v
                                         for k, v in row.items()})
                        cf.flush()
                        print(json.dumps(row, allow_nan=False), flush=True)
                        if row['read_result'] != 'VALID_READ_RESPONSE':
                            status = 'READ_FAILED'
                            break
                        # No catch-up bursts; includes logging overhead, minimum .5s between starts.
                        delay = min(deadline, row['request_start'] + .5) - time.monotonic()
                        if delay > 0:
                            time.sleep(delay)
                except KeyboardInterrupt:
                    status = 'OPERATOR_STOPPED'
    except Exception:
        status = 'DIAGNOSTIC_FAILED'
        raise
    finally:
        lock.unlink()
        (directory / 'result.json').write_text(json.dumps(
            dict(status=status, samples=rows, machine_ready=False,
                 note='Host timing only; source age/atomicity/epoch/camera sync unverified'),
            indent=2, allow_nan=False), encoding='utf-8')
        print(str(directory), flush=True)
    return 0 if status == 'COMPLETE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
