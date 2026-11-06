"""Operator-only bounded Basler/Axis4 recording. Default dry run; never motor control."""
import argparse
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import threading
import time
from uuid import uuid4

from scripts.axis4_readonly_diagnostic import config_for_operator, read_sample, observed_delta
from gateway.plc.mc_udp import MitsubishiMCUDPReader
from vision.calibration import core as c
from vision.standalone_session import SessionConfig, verified_manifest, live_frames

ROOT = Path(__file__).resolve().parents[1]
CLOCK_REVISION = 'host-perf-counter-ns/v1.5.1'


def host_seconds():
    return time.perf_counter_ns() / 1e9


def recorder_frames(config, manifest, stop, session_id):
    yield from live_frames(config, manifest, stop, session_id, host_clock_ns=time.perf_counter_ns)


def recorder_sample(reader, clock_id):
    return read_sample(reader, clock_id, clock_ns=time.perf_counter_ns)


def wait_until(stop, deadline):
    # Recheck after early wake; no catch-up burst or increased polling rate.
    while not stop.is_set():
        remaining = deadline-host_seconds()
        if remaining <= 0:
            return False
        if stop.wait(remaining):
            return True
    return True


@contextmanager
def encoder_owner(path, session_id):
    """Cooperate with existing diagnostic, never remove another owner's lock."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('x', encoding='utf-8')
    try:
        with stream:
            stream.write(session_id)
            stream.flush()
            yield
    finally:
        path.unlink()


def terminal_marker():
    """Focused Windows console, single key, no Enter; polled only during recording."""
    import msvcrt
    if msvcrt.kbhit():
        return {'r': 'OPERATOR_RUN_MARK', 's': 'OPERATOR_STOP_MARK',
                'q': 'OPERATOR_END_RECORDING'}.get(msvcrt.getwch().lower())
    return None


def recording_prompt(remaining):
    return (f'RECORDING | con {max(0, math.ceil(remaining))} giay | '
            'Focus terminal: R=ghi dau RUN, S=ghi dau STOP; KHONG Enter. '
            'Chi danh dau, KHONG dieu khien HMI/motor.')


def record(config, manifest, cal, out, *, source=recorder_frames,
           sample_reader=recorder_sample, marker=terminal_marker):
    """Two bounded workers, streaming files; injected sources support offline tests.

    Camera LatestImageOnly may skip blocks while saving; retain gaps, no invented frames.
    A common host clock identifies request/arrival events, not hardware sample times.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    session_id = out.name
    host_clock = CLOCK_REVISION + ':' + session_id
    stop, camera_ready, encoder_ready = threading.Event(), threading.Event(), threading.Event()
    frames, samples, errors, markers = [], [], [], []
    start = [None]
    reader = MitsubishiMCUDPReader(config_for_operator(True, 'dynamic'))
    metadata = dict(schema='dual-recording/v1.5', session_id=session_id,
                    host_clock_id=host_clock, host_clock_revision=CLOCK_REVISION,
                    host_clock_info=vars(time.get_clock_info('perf_counter')),
                    utc_created=datetime.now(timezone.utc).isoformat(),
                    setup_id=cal['setup_id'], calibration_id=cal['calibration_id'],
                    calibration_sha256=c.digest(config.calibration),
                    reference_manifest_sha256=c.digest(config.manifest),
                    camera_serial=config.serial, max_seconds=10, max_requests=20,
                    max_rate_hz=2, timeout_s=.5, max_frames=500,
                    sync_status='UNSYNCHRONIZED', encoder_at_capture=None,
                    calibration_valid=False, machine_ready=False,
                    clock_mapping=None, encoder_epoch=None,
                    note='Host receive/request times are NOT camera exposure or PLC source time')
    c.write_json(out / 'session.json', metadata)

    def camera_worker():
        stream = source(config, manifest, stop, session_id)
        try:
            with (out / 'frames.jsonl').open('x', encoding='utf-8') as log:
                for item, image in stream:
                    if stop.is_set():
                        break
                    if len(frames) >= 500:
                        raise RuntimeError('FRAME_CAP_REACHED')
                    if image.shape != (960, 1280, 3) or image.dtype != c.np.uint8:
                        raise ValueError('Original 1280x960 required')
                    if not (c.np.array_equal(image[:, :, 0], image[:, :, 1])
                            and c.np.array_equal(image[:, :, 0], image[:, :, 2])):
                        raise ValueError('Expected original Mono8 expanded by existing live adapter')
                    path = out / f'{len(frames):04d}.bmp'
                    ok, encoded = c.cv2.imencode('.bmp', image[:, :, 0])
                    if not ok:
                        raise RuntimeError('BMP encoding failed')
                    with path.open('xb') as bmp:
                        bmp.write(encoded.tobytes())
                    row = dict(item, session_id=session_id, host_clock_id=host_clock,
                               host_clock_revision=CLOCK_REVISION,
                               frame_index=len(frames), path=path.name, sha256=c.digest(path),
                               sync_status='UNSYNCHRONIZED', encoder_at_capture=None)
                    log.write(json.dumps(row, allow_nan=False) + '\n'); log.flush()
                    frames.append(row)
                    if not camera_ready.is_set():
                        start[0] = host_seconds()
                        camera_ready.set()
        except Exception as exc:
            errors.append('CAMERA: ' + repr(exc)); stop.set()
        finally:
            try:
                stream.close()  # Existing adapter releases grab, stops and closes camera.
            except Exception as exc:
                errors.append('CAMERA_CLEANUP: ' + repr(exc)); stop.set()
            if not stop.is_set():
                errors.append('CAMERA_SOURCE_ENDED'); stop.set()

    def encoder_worker():
        try:
            with (out / 'samples.jsonl').open('x', encoding='utf-8') as log:
                for index in range(20):
                    if stop.is_set() or host_seconds() >= start[0] + 9.5:
                        break  # Reserve timeout budget within the 10-second window.
                    row = sample_reader(reader, host_clock)
                    row.update(sample_index=index, session_id=session_id,
                               host_clock_revision=CLOCK_REVISION,
                               host_sample_interval_s=None if not samples else
                               row['request_start']-samples[-1]['request_start'])
                    if row['clock_id'] != host_clock:
                        raise ValueError('Mixed host clock domain')
                    observed_delta(row, samples[-1] if samples else None)
                    samples.append(row)
                    log.write(json.dumps(row, allow_nan=False) + '\n'); log.flush()
                    if row['read_result'] != 'VALID_READ_RESPONSE':
                        raise RuntimeError(row.get('error_reason') or 'MC_READ_FAILED')
                    encoder_ready.set()
                    if wait_until(stop, row['request_start'] + .5):
                        break
        except Exception as exc:
            errors.append('ENCODER: ' + repr(exc)); stop.set()

    camera = threading.Thread(target=camera_worker, name='existing-basler-adapter')
    encoder = None
    state = 'COMPLETE'
    try:
        camera.start()
        wait_deadline = host_seconds() + 5
        while not camera_ready.wait(.05):
            if stop.is_set() or host_seconds() >= wait_deadline:
                raise RuntimeError('Camera not ready; no PLC reads started')
        encoder = threading.Thread(target=encoder_worker, name='existing-mc-reader')
        encoder.start()
        wait_deadline = host_seconds() + 1
        while not encoder_ready.wait(.02):
            if stop.is_set() or host_seconds() >= wait_deadline:
                raise RuntimeError('No successful first MC response; do not RUN conveyor')
        print('BOTH SOURCES RECORDING (10s from first saved frame). R/S = annotations only; Q ends recording, NOT motor. Use HMI to stop.', flush=True)
        displayed_second = None
        with (out / 'operator-events.jsonl').open('x', encoding='utf-8') as log:
            while not stop.wait(.02) and host_seconds() < start[0] + 10:
                remaining = start[0] + 10 - host_seconds()
                second = math.ceil(remaining)
                if second != displayed_second:
                    print(recording_prompt(remaining), flush=True)
                    displayed_second = second
                event = marker()
                if event:
                    received_ns = time.perf_counter_ns()
                    received = received_ns / 1e9
                    if received >= start[0] + 10:
                        break  # Do not assign an event outside the recording window.
                    entry = dict(event=event, session_id=session_id,
                        host_clock_revision=CLOCK_REVISION,
                        host_timestamp_ns=received_ns,
                        host_clock_id=host_clock, host_monotonic=received,
                        source='OPERATOR_KEYPRESS_NOT_PLC_STATE', uncertainty_s=None)
                    log.write(json.dumps(entry) + '\n')
                    log.flush()
                    markers.append(entry)
                    print(f'DA LUU {event} | t=+{received-start[0]:.3f}s | host_monotonic={received:.6f}', flush=True)
                    if event == 'OPERATOR_END_RECORDING':
                        state = 'OPERATOR_STOPPED'; break
    except KeyboardInterrupt:
        state = 'OPERATOR_STOPPED'
    except Exception as exc:
        errors.append('SESSION: ' + repr(exc))
    finally:
        stop.set()
        print('RECORDING ENDED - khong nhan R/S nua. Dang luu; sau COMPLETE la PowerShell, KHONG go R/S. Motor chi dung bang HMI.', flush=True)
        camera.join()
        if encoder is not None:
            encoder.join()
        if errors or not frames or not samples:
            state = 'INCOMPLETE'
        for filename, rows in [('timestamps.csv', frames), ('samples.csv', samples)]:
            with (out / filename).open('x', encoding='utf-8', newline='') as stream:
                if rows:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader(); writer.writerows(rows)
        sequence = dict(schema_version='basler-sequence/v1', source='REAL_BASLER_ACQUISITION',
            capture_status=state, error=errors or None, frames=frames,
            camera_serial=config.serial, camera_settings=manifest['camera_settings'],
            setup_id=cal['setup_id'], calibration_id=cal['calibration_id'],
            calibration_sha256=metadata['calibration_sha256'], image_size_px=[1280, 960],
            setup_operator_confirmed=True, sequence_operator_confirmed=state == 'COMPLETE',
            timestamp_unit='seconds', time_source='CAPTURE_TIME',
            time_description='Camera ticks relative to first frame; host arrival is separate, no PLC clock mapping',
            clock_id=frames[0]['clock_id'] if frames else None,
            tick_frequency_hz=frames[0]['tick_frequency_hz'] if frames else None,
            block_continuity='CHECK_RECORDED_GAPS', calibration_valid=False, machine_ready=False)
        c.write_json(out / 'sequence.json', sequence)
        result = dict(metadata, status=state, frames=len(frames), samples=len(samples), errors=errors,
                      event_marker_count=len(markers),
                      event_marker_status=('RUN_STOP_MARKERS_RECORDED' if
                          {'OPERATOR_RUN_MARK', 'OPERATOR_STOP_MARK'} <= {e['event'] for e in markers}
                          else 'MISSING_EVENT_MARKERS'),
                      recording_start_monotonic=start[0], recording_end_monotonic=host_seconds())
        c.write_json(out / 'result.json', result)
        c.write_json(out / 'hashes.json', {p.name: c.digest(p) for p in out.iterdir() if p.is_file()})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--confirm-dual-recording-safe-camera-released', action='store_true')
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--calibration', required=True)
    parser.add_argument('--setup-id', required=True)
    parser.add_argument('--serial', required=True)
    args = parser.parse_args(argv)
    if args.live != args.confirm_dual_recording_safe_camera_released:
        parser.error('LIVE requires both explicit confirmation flags')
    config = SessionConfig('BASLER LIVE', args.manifest, '', args.calibration, args.setup_id,
                           str(ROOT / '.runtime/dual_recording'), args.serial, args.live)
    cal = c.load_model(config.calibration, 'plane')
    if (cal['setup_id'] != args.setup_id or cal['image_size_px'] != [1280, 960]
            or cal['source'] != 'REAL' or cal['lens'] is not None):
        parser.error('Require matching REAL direct-H setup')
    manifest = verified_manifest(config, cal)
    if args.serial != manifest['camera_serial']:
        parser.error('Serial mismatch')
    print(json.dumps(dict(mode='LIVE' if args.live else 'DRY_RUN_OFFLINE', max_rate_hz=2,
        host_clock_revision=CLOCK_REVISION, host_clock_info=vars(time.get_clock_info('perf_counter')),
        max_requests=20, max_seconds=10, request_hex=MitsubishiMCUDPReader(
            config_for_operator()).preview().hex(' '), sync_status='UNSYNCHRONIZED')))
    if not args.live:
        return 0
    from vision.standalone import single_owner  # Reuse OS lock; no GUI instance.
    session_id = datetime.now(timezone.utc).strftime('dual-%Y%m%dT%H%M%S%fZ-') + uuid4().hex[:8]
    with single_owner(ROOT / '.runtime/vision_standalone/owner.lock'), \
            encoder_owner(ROOT / '.runtime/axis4_encoder/diagnostic.lock', session_id):
        out = Path(config.output_root) / session_id
        result = record(config, manifest, cal, out)
        print(json.dumps(dict(output=str(out), status=result['status'], errors=result['errors'])))
        return 0 if result['status'] == 'COMPLETE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
