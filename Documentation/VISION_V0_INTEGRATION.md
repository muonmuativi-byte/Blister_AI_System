# S-V0.2 — Vision V0 software integration

Reconciled: 2026-10-12. Source baseline: `2b03a870de2c576118c7d709191771254df45eaa`.
Status: **SOFTWARE FINAL REVIEW PASS**. Commit checkpoint: `feat: add vision v0 observation pipeline for scada`; consult Git log for its hash and commit status. Git/source must be re-verified before treating this status as current.

This is an offline software implementation. No physical camera, PLC, live database, model inference, migration, tunnel or machine command was executed. The external worker/model were read only; neither was modified or copied into Git. PLC Device Map / Mitsubishi integration remains FROZEN while the operator rewrites Ladder.

S-V0.3 follow-up (2026-10-13, uncommitted at review): see `VISION_V0_LIVE_PREVIEW.md` for the opt-in external-worker attachment and authenticated Overview JPEG path. The sections below retain the S-V0.2 checkpoint evidence.

## Evidence from the external demonstration

Authorized source directory: `D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain`.

- Read `basler_yolo.py` as UTF-8; did not import/execute it.
- `best.pt`: **5,438,725 bytes**; SHA-256 **`8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`**. Rechecked after implementation; unchanged.
- Safe static ZIP/pickle-opcode inspection (`zipfile` + `pickletools`, NOT unpickling/torch.load) found `ultralytics.nn.tasks DetectionModel`, `yolo26n.yaml`, `yolo26n.pt`, and the names entry `0: Blister`. This supports the checkpoint's declared architecture/class metadata; it does not verify executable compatibility, trained accuracy, or inference performance.
- Separate `yolo_basler_env/pyvenv.cfg` exists: Python **3.10.11**, system site packages disabled. Read installed distribution directory names: pypylon **26.8**, ultralytics **8.4.155**, torch **2.6.0+cu118**, numpy **2.2.6**. The worker also imports cv2. No packages installed or upgraded.
- Camera discovery retries up to 5 times with 1-second sleeps, then selects **devices[0]**; not pinned by verified serial. Acquisition uses LatestImageOnly and RetrieveResult timeout 5000 ms.
- Converter output is **BGR8packed**, MsbAligned. Worker does not explicitly configure/read back Width/Height/PixelFormat. HW-R06 reports acA1300-30gm, 8 mm lens, 1280x960 / Mono8; these remain user-reported physical settings. Future normalization must use actual `frame.shape`, not assume these dimensions.
- Model path is `Path(__file__).parent / "best.pt"`. Device is CUDA 0 when available, otherwise CPU. Prediction uses `source=frame`, `imgsz=640`, `conf=0.40`, `verbose=False`.
- Worker filters `model.names[cls] == "Blister"`, reads confidence and box.xyxy, draws on `frame.copy()`, then resizes display by 0.3. Never publish coordinates from the resized display. Existing integer center is display rounding; the V0 contract uses the precise midpoint.
- FPS is `1/(time.time()-previous)` per completed loop, not isolated model inference latency. About 26.3 FPS was user-reported, not measured here. No inference_ms, camera frame ID, capture timestamp or serial is currently published.
- Failed GrabSucceeded releases/skips a grab. SDK/model exceptions propagate; finally stops/closes the camera after the grabbing loop. There is no continuous camera reconnect after disconnect, and Open/StartGrabbing occur before that try/finally. Future attachment must classify errors and cover acquisition setup cleanup explicitly.

## Implemented contract

`core/vision_observation.py` defines `VisionObservationV0`, independent of `Inspection` and `VisionInterface.inspect()`.

- schema_version: `vision-observation-v0.1`; source: REAL or SIMULATION, explicitly supplied.
- producer_session_id UUID and nonnegative sequence: transport identity only; not Cycle_ID/Product_ID.
- camera_id nullable; camera_status STREAMING/OFFLINE/UNKNOWN.
- detection_status DETECTED/NOT_DETECTED/ERROR/NOT_AVAILABLE/UNKNOWN.
- quality_status always NOT_EVALUATED; model_stage always DETECTION_ONLY; product_id only null. Sorting fields are rejected as extras.
- Nullable model_version/checksum, frame dimensions, frame_id, captured_at, fps, inference_ms. Unknown is null, not a synthetic measurement. Checksum must be 64 lowercase hex characters if supplied.
- observed_at is timezone-aware worker observation time; server_received_at is null on input and set by backend on acceptance. captured_at cannot be later than observed_at; do not substitute observation time for unknown capture time.
- detections contain only class_name Blister, finite confidence [0,1], original-frame bbox_xyxy_px and precise center_px. Boxes must fit supplied dimensions and center must match midpoint within 0.001 pixel. Max 100 detections, dimensions 1..16384, count exactly matches list. Oversized observations are rejected, not silently truncated.
- A successful empty frame has NOT_DETECTED, count 0, list []. An unavailable/error observation has null count/list. Camera unavailable cannot claim measured live FPS/inference time.
- Error codes are limited to CAMERA_UNAVAILABLE / GRAB_FAILED / INFERENCE_FAILED. Raw SDK tracebacks, paths or arbitrary diagnostics are not sent to browser.

DETECTED is not OK. NOT_DETECTED is not NG or MISSING. Canonical future quality taxonomy remains OK/MISSING/BROKEN/WRONG_MODEL; MISALIGNED from the hardware checkpoint remains unresolved cross-document terminology and was not implemented.

## Local backend configuration and security

No local `.env` was changed. `.env.example` adds only these non-secret defaults:

```dotenv
BLISTER_VISION_INGEST_ENABLED=false
BLISTER_VISION_INGEST_TOKEN=
BLISTER_VISION_OBSERVATION_SOURCE=REAL
```

This new source setting is independent of `BLISTER_VISION_SOURCE`, which still controls the guarded product-inspection factory. Do not change that factory setting to REAL for detection V0.

For a separately approved local worker smoke: use `BLISTER_WEB_ORIGIN=http://127.0.0.1:8000`, exactly one ASGI worker and a private randomly generated URL-safe service token (43..128 characters) supplied to backend and publisher outside Git/browser/logs. Enabled ingest with missing/invalid token/source, a non-local web origin, or WEB_CONCURRENCY other than 1 fails configuration. Startup does not generate a token, account or session. Disabled ingest does not require a credential.

The existing launcher runs one worker by default. Do not override it with `--workers 2` or launch multiple backend processes: explicit CLI worker counts are not discoverable reliably from the app. There is NO multiworker correctness claim or shared state. No Cloudflare ingest integration is enabled by this phase.

### POST /internal/vision/observations

- Service-only bearer credential compared with constant-time comparison; browser cookie authentication is not a substitute.
- Disabled => 503; wrong/missing credential => 401; browser Origin/Cookie/proxy headers or non-loopback peer => 403.
- Accept JSON only; bounded streaming body <=64 KiB, 2-second body deadline, <=5 authenticated attempts/second for the single producer.
- Validate contract and configured source; reject future timestamps or observations older than 5 seconds; reject supplied server_received_at.
- Duplicate/out-of-order observation time or sequence and repeated consecutive frame ID => 409. Changed producer sessions retire old session IDs (bounded to 32 restarts); exhaustion => 503 until backend restart. Backend restart clears this replay memory; there is no cross-restart durable replay guarantee. Old observations beyond the timestamp window are still rejected.
- Successful accept => 202 with status/revision only. Store deep-copies the observation and records actual backend acceptance time/monotonic age. Invalid payload errors do not echo input/credentials.
- One latest RAM observation, no product creation, no DB/event writes, no raw frames or image bytes.

### GET /vision/observation

Read-only, existing require_user session authentication for Observer/Manager. No credential included. Returns the same envelope as WebSocket: NO_DATA/FRESH/STALE, age_seconds, stale_after_seconds=5, backend_epoch, revision, as_of, observation. Re-reading does not renew age. A freshly reported camera OFFLINE still has a FRESH observation: transport freshness and camera status are independent.

## WebSocket and frontend

Existing `/ws/snapshot`, cookie authentication, exact Host/Origin, 5-second session recheck/revoke, client-message rejection, send timeout, connection cap and app-owned lifecycle are retained.

The updated dashboard requests WebSocket subprotocol **vision-observation-v0.1**. Only opted-in clients receive the additional type below. Legacy clients without that subprotocol continue receiving ONLY the original unwrapped machine snapshots.

```json
{
  "type": "vision_observation_v0",
  "backend_epoch": "backend-instance-uuid",
  "revision": 0,
  "as_of": "2026-10-12T05:00:00+00:00",
  "status": "NO_DATA",
  "age_seconds": null,
  "stale_after_seconds": 5.0,
  "observation": null
}
```

Each subscriber has one pending machine snapshot and one pending Vision observation, with FIFO topic fairness and replace-latest values. Vision callbacks do not await the DB poll. A blocked DB read does not block observation publication; a DB failure still closes the shared WS under the existing policy. Auth remains DB-backed and fails closed. No availability guarantee during DB failure.

On the existing Vision page, Detection Only shows independent source/camera/detection/freshness/count, safe-text bbox/center/confidence, observation/receive/capture time, measured loop FPS/inference_ms, and constant NOT_EVALUATED / NOT ASSIGNED labels. Existing recorded inspection panels and OK/NG statistics remain separate. Machine collection source is identified as such in the header tooltip.

Frontend uses a separate observation renderer, not applyDashboardSnapshot. Slow Production REST cannot delay Vision rendering. It rejects malformed/older revisions and prevents a late REST response/error from replacing a newer WS message. Local monotonic aging plus conservative as_of transport age removes old boxes/count/FPS when stale; an API failure remains unavailable until recovery. Logout invalidates pending results. REST fallback runs at a bounded 2-second interval when observations are not arriving. Backend restart returns NO_DATA and a new epoch. No live video.

## Reusable publisher and future external-worker attachment

`vision/observation_publisher.py` uses only the standard library, so it can be imported by the external Python 3.10 environment without importing project Pydantic, torch or camera code. Configure the repo root on that worker's PYTHONPATH or install/package it in a later approved step. No absolute Windows paths are embedded in the publisher.

API: `ObservationPublisher(url, token, source)`, `start()`, `submit(dict)`, `close()`. Construction/import/submit do not open a connection; only explicit start/send_pending invokes the sender. Configure the direct numeric-loopback HTTP URL ending `/internal/vision/observations`. Proxies and redirects are disabled. One pending immutable JSON value, at most 5 sends/second, 1-second socket timeout, bounded backoff up to 5 seconds. A failed item is dropped rather than replayed. The next new result replaces pending data. close requests shutdown and joins the thread; an unfinished send is reported, not silently claimed closed.

**No external edits were made. Exact future seam in basler_yolo.py:**

1. Initialize/configure the publisher once in main; start explicitly only after smoke authorization. Do not log token. Keep CAMERA/MODEL selection separate from the publisher.
2. After `result = results[0]`, initialize a detection list; inside the existing Blister-only box loop append confidence, float xyxy and float midpoint. Keep existing integer center only for display. Confirm result.orig_shape equals frame.shape[:2] before publishing; never use display_small dimensions or IMG_SIZE=640 as camera frame size.
3. Just after `previous = now` (once the current `fps` has been calculated) and before display rendering, call submit with the current frame's completed detections. Use a monotonic clock for measured loop FPS in that future edit. The current FPS is loop throughput; leave inference_ms null until specifically measured.
4. Supply actual verified camera serial if available; otherwise camera_id null. Use current frame.shape, inspected model file checksum, model_version null unless a version scheme is verified. Keep frame_id/captured_at null until SDK values and timestamp semantics are verified. Do not invent capture time or product identity.
5. Classify grab/camera failure separately from inference failure; publish a corresponding unavailable/error observation with null detections/count, not last successful boxes. An abrupt worker exit will age out at the backend/UI.
6. Extend outer cleanup to include camera Open/StartGrabbing failure and call publisher.close in finally. No automatic machine action or camera reconnect behavior is introduced here.

Successful-frame submit shape (future attachment example, not executed):

```python
publisher.submit({
    'schema_version': 'vision-observation-v0.1',
    'camera_id': verified_camera_id_or_none,
    'camera_status': 'STREAMING',
    'detection_status': 'DETECTED' if detections else 'NOT_DETECTED',
    'quality_status': 'NOT_EVALUATED',
    'model_stage': 'DETECTION_ONLY',
    'model_version': None,
    'model_checksum': verified_sha256,
    'frame_width_px': int(frame.shape[1]),
    'frame_height_px': int(frame.shape[0]),
    'detection_count': len(detections),
    'detections': detections,
    'frame_id': None, 'captured_at': None,
    'observed_at': datetime.now(timezone.utc).isoformat(),
    'fps': measured_loop_fps_or_none, 'inference_ms': None,
    'error': None, 'product_id': None,
})
```

Publisher fills its explicitly configured source, producer_session_id, sequence and null server_received_at. The observation timestamp is taken once for the newly completed inference, not refreshed on transport retry. Frames must never call ProductManager/record_inspection/simulate_sorting.

## Reproducible offline demonstration

Run PowerShell from the actual repository. These commands need no running backend, PostgreSQL, Ollama, camera or PLC. Do not enable ingest or edit .env to run them.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_vision_*.py' -v
node --test --test-name-pattern='V0' tests/dashboard.test.cjs
```

The Python `test_offline_publisher_asgi_store_websocket_pipeline` passes publisher JSON through the actual ASGI ingest route and RAM store into the real WS handler using an in-memory transport/session double. The remaining tests exercise empty-frame, disconnect, inference error, stale/restart, source separation, credentials, bounded queues and legacy WS compatibility. JS tests execute the actual dashboard renderer in its existing DOM/fetch/WebSocket harness for the same contract/scenarios. This is **compositional offline logical E2E evidence**, not a physical-camera or real-browser network E2E claim.

Full checks:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/dashboard.test.cjs
node --check dashboard/dashboard.js
.\venv\Scripts\python.exe -B -m pip check
git diff --check
```

Final review reran the focused/full regressions without changing runtime/test code and rechecked the model SHA-256 against the recorded value. Final results: focused Vision **48 PASS / 0 FAIL / 0 ERROR**; full Python **243 PASS / 0 FAIL / 0 ERROR**; JS **72 PASS / 0 FAIL**; AST **90 Python files PASS**; JS syntax PASS; pip check PASS; diff check PASS. No dependency changes. Initial new test expected Z instead of the existing REST +00:00 spelling; corrected the expectation while retaining full-payload equality. Node initially hit sandbox child-process EPERM; authorized rerun passed.

## Limits and next gate

- Single backend worker, one configured source and active producer stream; no multi-camera/shared-process store.
- Replay history is RAM-only; new backend epoch clears it. At most 32 producer sessions can be retired before explicit backend restart.
- Timestamp validation assumes the local worker and backend clock agree. Captured time and hardware frame identity remain unknown until verified.
- No observation history/export/events persistence, raw frames/video, quality inference, product correlation, PLC sensor or physical sorting.
- External worker has NOT been attached; REAL camera smoke NOT TESTED. Browser visual/network smoke NOT TESTED in this offline phase; DOM behavior verified by tests.
- Before real smoke: approve worker attachment, select/verify camera identity and actual frame settings, validate installed SDK/model compatibility, configure private local service credential and single worker, then explicitly authorize camera-only acquisition. PLC work stays frozen.
- Existing FakePLC, SimulatedVision, VisionInterface, Gateway, MC Reader, ProductTracking, canonical quality statistics and database schema are unchanged. Only the 18 reviewed S-V0.2 files belong to this checkpoint; no tag/push.
