# S-V0.3 — Basler publisher bridge and Overview live preview

Reviewed 2026-10-13 against baseline `af36758d2399398687a3be8f6d8e09f0ba9c183d` (initial worktree CLEAN).
Status: OPERATOR ACCEPTED — FINAL REVIEW PASS (2026-10-14). Commit checkpoint: `feat: integrate basler vision live preview into scada`. Recheck Git/source before relying on this status.

## 2026-10-14 — Operator acceptance and final review

- Operator confirms Basler acA1300-30gm with YOLO26n, REAL camera/bounding boxes in Overview, observations in Vision and resolution of the frozen-preview/STALE symptom. Approximately 2–5 displayed FPS accepted; no further optimization requested. DETECTED is not QUALITY_OK. Historical pending-retest notes below retain earlier evidence, superseded by this acceptance.
- Re-run offline: Vision 77 PASS; full Python discovery 297 tests = 273 PASS + 24 calibration SKIP, 0 FAIL/ERROR; JavaScript 92 PASS; external worker doubles 5/5 PASS. AST 96 S-V0.3 Python files (+4 separate calibration files), both JS syntax checks, pip and diff checks PASS. No camera/model execution, PLC connection or database write performed by this review.
- Commit includes S-V0.3 only. Separate existing calibration files and shared-doc sections remain outside this commit. FakePLC, SimulatedVision, production statistics, core observation contract and PLC Device Map are unchanged; no migration. Digital Twin remains deferred.
- Limitations retained: local authenticated preview only, one backend worker, latest-only memory, 5 FPS configuration/browser ceiling, four session viewers, shared per-session rate budget, 5 s frame TTL, best-effort OFFLINE before TTL expiry. Throughput is operator-observed, not a benchmark; no camera→machine calibration or quality classifier is claimed.
- External worker backup exists and verified: original SHA-256 `d70b7d0ecd879b341dc22425f684f824df969c91222e67ad78830a7649064f07`; integrated worker SHA-256 `510a3953155b0fec8a7c1ddcdf8740733c4c7c5466568661fbdd8e0635dd5009`. The appendix contains the exact textual integration diff for handoff; the live worker remains outside Git and must be packaged separately with its original backup. No credential or model is embedded.

## 2026-10-13 — Restore continuous scheduling, stop 8–10 FPS optimization

- Confirmed source defect, reproduced offline BEFORE the fix: a timer callback could run just before the fractional `previewNext` deadline. It cleared `previewTimer`, then `loadCameraPreview()` returned early without rearming. No pending request remained to execute `finally`; the watchdog only expired the old image. This can produce a frozen picture followed by STALE despite a healthy producer. The regression initially failed with “early callback must leave a live timer”, then passed after the fix.
- Minimal fix: round scheduled waits up to integer milliseconds (minimum 1 ms) and explicitly rearm if a callback is still early. One GET/decode in flight, bounded retries, auth, same-frame metadata, original TTL, hidden/logout cancellation and WebSocket compatibility remain. No streaming redesign or producer rewrite.
- Stable initial configuration: shared default `DEFAULT_PREVIEW_FPS=5` reaches BaslerBridge, ObservationPublisher and backend ingest/GET limits. `.env.example` and both operator commands use 5. Browser starts at 200 ms and never accelerates beyond 5 FPS from server hints; slower hints remain supported. Explicit legacy Python configuration 1..10 is still accepted for compatibility, but this phase does not use or automatically select 8/10 FPS. Existing running processes must be restarted with 5; no .env was edited.
- Verified `.runtime/preview-performance-before/` contains exactly 11 readable source/test/config files: `.env.example`; `backend/vision_observations.py`, `backend/vision_preview.py`; `dashboard/preview.js`; `tests/dashboard.test.cjs`, `tests/test_vision_bridge.py`, `tests/test_vision_preview.py`, `tests/test_vision_publisher.py`; `vision/basler_bridge.py`, `vision/observation_publisher.py`, `vision/preview_protocol.py`. Compared their diffs with current source; Python backup files parse. This is a partial backup, not an entire S-V0.3 snapshot; it excludes HTML/CSS/main/realtime, external worker and model. Backup preview SHA-256 prefix `fa71ae417f63` uses recurring 250 ms polling plus completion delay; bridge/publisher used 5 FPS. Prior live usability is operator evidence, not a new agent verification of that backup.
- No files copied back: the proven scheduler defect is narrowly repairable, and whole-file restore would lose later abort/backoff/diagnostic safeguards. BaslerBridge/ObservationPublisher implementation, ingest/Auth/WebSocket/Observation contracts, image pairing, latest-only buffers and existing camera UI are preserved.
- Offline verification: Vision 77 PASS; full Python 273 PASS / 0 FAIL / 0 ERROR; JS 92 PASS / 0 FAIL; AST 96 Python files, both JS syntax checks and git diff --check PASS. New tests drive timer callbacks through 60 simulated seconds (new revisions and distinct image URLs), 429, transport failure, STALE and recovery without navigation/reload. ASGI doubles accept 300 paired frames at default 5 FPS, then report STALE after producer expiry. These are synthetic clock/HTTP/image doubles, not real camera throughput measurements.
- Evidence limits: B (browser loop stops) is proven under early timer wakeup. A (backend stops receiving frames), C (real HTTP 200 contains new revisions but UI fails), and D (actual producer timestamps expire) were not measured in the running browser during this offline task. A 200 alone does not prove a new frame revision. Live symptom attribution and REAL stability remain pending the operator test below.

### Required 60-second operator acceptance

Stop B cleanly with q/Esc, then A with Ctrl+C. Run the exact Terminal A/B blocks below, both at 5 FPS; only the operator starts the physical camera. Hard-refresh the browser once to load the changed JS, then do NOT refresh during the test.

1. One visible Overview tab, REAL camera and NOT_EVALUATED metadata. Move/rotate a blister over 60 seconds: image and bounding boxes must update repeatedly, with no permanent freeze or manual reload. 2–4 displayed FPS is acceptable.
2. Reset diagnostics at the start; read them after 60 seconds. Requests and display_commits must advance. Continuous fresh accepted producer frames must not cause unexplained STALE. Configured 5 FPS is a ceiling, not a measured result.
3. If frozen: compare POST acceptance and `/vision/observation` revision/age (A/D), preview GET request count/timestamps (B), and binary GET envelope revision versus display_commits (C). Capture only relevant status/metadata; never Cookie/Authorization headers. Retained fresh frames during RATE_LIMITED/TRANSPORT_ERROR are temporary and cannot renew TTL.
4. Stop B normally: OFFLINE is valid if the final status arrives; otherwise the last frame must disappear as STALE after its original five-second TTL. Operator may restart B to confirm recovery without browser reload. Do not start PLC/Gateway or unplug devices for this test.

REAL acceptance: NOT TESTED by agent; awaiting operator confirmation. No hardware execution, model change, DB write/migration, dependency change, commit/tag/push.

## 2026-10-13 — Preview 429 / false OFFLINE recovery

Historical step: its 8 FPS default is superseded by the stable 5 FPS configuration above.

- Recovery HEAD: `af36758`; 15 modified and 8 untracked S-V0.3 files, nothing staged. The declined frontend command had not changed `dashboard/preview.js`: its bytes matched `.runtime/preview-stability-before/dashboard/preview.js`. The earlier backend bucket patch WAS present. No reset, rollback, camera execution or process restart was performed.
- Evidence boundary: the operator-described Network screenshot contains preview HTTP 200 (~72 KB, 22–49 ms) and machine-runs 200, not 429. The reason for the previously observed real 429 remains NOT VERIFIED. Source proves that the former GET minimum gap was 100 ms at 8 FPS and shared across tabs of one session; jitter/concurrent tabs can hit that gate. This is not proof of which gate produced the operator's 429.
- Confirmed frontend defect fixed: a temporary 429 no longer removes a still-fresh frame or labels the camera OFFLINE. The original frame, source and age are retained with RATE_LIMITED warning; transport failures use TRANSPORT_ERROR. The existing watchdog removes pixels/count/FPS at original TTL expiry and reports STALE even while retry is delayed. Duplicate 200 responses never renew the stored age. A valid 200 restores LIVE; confirmed backend OFFLINE/ERROR clears immediately. Hidden tab is PAUSED; 401/logout and 403 clear immediately.
- GET now uses a per-session token bucket: capacity 2, refill at configured FPS (default 8), with only 1e-9 token floating-point tolerance. Four session leases, five-second idle expiry, four concurrent sends and two-second send deadline remain. Two tabs share one budget, not 8 FPS each; fair allocation between tabs is not guaranteed. Sustained overload can still cause legitimate 429. POST ingest limiter is unchanged.
- Actual server responses identify GET rejection via X-Preview-Reason: RATE_LIMIT (Retry-After 1 s), VIEWER_LIMIT (5 s), BUSY (1 s). Browser records only these enum values; missing/unrecognized reason is UNKNOWN. Retry-After seconds/date uses bounded 1–30 s delay; repeated failure backoff can lengthen it up to 5 s, without a tight loop. This describes implemented response contracts, not captured real 429 evidence.
- Browser diagnostics add reason counters, last_success_age_ms (last successful LIVE transfer, including duplicates), displayed_frame_age_ms (separate original freshness age), elapsed/remaining backoff and carried_requests when resetting during GET/decode. Reset keeps the pending request's counters attached to the current window and does not renew freshness. Counters are fixed-size; no request/image history or secret logging.
- Offline results: Vision 76 PASS; full Python 272 PASS / 0 FAIL / 0 ERROR; JS 90 PASS / 0 FAIL; AST 96 files, dashboard/preview syntax, pip check and git diff --check PASS. Tests cover jitter, two tabs sharing quota, fifth-viewer rejection, busy sends, auth revocation, 429 retention/expiry/recovery, reason/backoff parsing and diagnostics reset. No hardware or live performance measurement.

### Operator retest after this fix

1. In Terminal B, stop the existing camera worker cleanly with q/Esc. In Terminal A, stop Uvicorn with Ctrl+C. Do not start another camera owner.
2. Run the exact **Terminal A** block under **Real demo commands** below (now 5 FPS, one worker, local origin, ingest enabled). Then run the exact **Terminal B** block under the same Windows user; it loads the matching DPAPI credential. No .env edit or credential output is needed. Only the operator executes B.
3. Open `http://127.0.0.1:8000/dashboard/`, Ctrl+Shift+R, sign in, select OVERVIEW. Start with one visible tab. Confirm actual POST 202 in publisher diagnostics and fresh REAL frame movement. Backend starts with NO_DATA until the first new accepted frame.
4. Run `resetCameraPreviewDiagnostics()` in DevTools, keep Overview visible for 30 seconds, then `cameraPreviewDiagnostics()`. Compare requests/rate_limited/last_429_reason/backoff_ms/display_commits_fps and displayed_frame_age_ms; configured FPS is not a measured result.
5. If 429 recurs, capture that actual request's status, Response `detail`, X-Preview-Reason and Retry-After, plus visible tab/session count. Do not copy Cookie/Authorization headers. A brief 429 should show RATE_LIMITED with the existing fresh frame; after the original TTL it must be STALE with no image. Recovery must use a valid 200, not a renewed cached-image timestamp.
6. Optionally open a second Overview tab of the same session to verify shared-quota backoff; 429 is possible by design. Return to one tab for performance measurement. Stop B cleanly to test OFFLINE best effort or STALE if its final update is not received. Do not unplug devices or start PLC/Gateway for this check.

Real post-fix 429 reason, camera throughput, latency and browser smoothness remain operator retest items. No dependency change in this follow-up. No commit/tag/push.

## 2026-10-13 — S-V0.3 bounded preview performance optimization (UNCOMMITTED)

Historical step: its GET minimum-gap policy below is superseded by the preview stability section above.

- Operator reports REAL/LIVE annotated Overview frames and repeated preview POST 202 after correcting A/B configuration. This supersedes the earlier NO_DATA blocker; it is operator evidence, not an agent-run camera test. Camera was not started/restarted by this work.
- Confirmed source bottlenecks: 250 ms browser interval plus another 250 ms after completion; publisher also added 200 ms after POST completion. Replaced by single-flight start-to-start scheduling and one latest pending publisher packet. Bridge preserves nominal cadence across camera-frame quantization, without catch-up after a stall. No catch-up queue; hidden/logout/navigation abort, 1.5 s GET/decode deadline, 5 s freshness, same-frame pairing and NOT_EVALUATED remain.
- Coordinated BLISTER_VISION_PREVIEW_FPS defaults to 8, allows 1..10; set identically in backend/worker. Browser gets bounded cadence from authenticated response header. Server retains 4 viewers/4 sends with 20% arrival-jitter margin (guard max 10 requests/s at 8 FPS, 12.5/s at 10 FPS); worker/browser normal cadence never exceeds selected FPS. 429 Retry-After honored with bounded backoff. No Auth bypass, DB migration/frames, PLC, model, taxonomy or Product_ID changes.
- Optional fixed numeric worker aggregates every >=10 seconds; browser cameraPreviewDiagnostics() exposes measured GET/decode/unique DOM frame commits and callback-to-display age. No per-frame logs/secrets. This is not sensor exposure-to-photon latency; exact YOLO completion time and physical display refresh remain unmeasured.
- Synthetic OpenCV-only benchmark: 30 measured frames per fixture, 1280x960 to 960x720, quality 75: flat mean/max 3.671/5.316 ms, 11,427 bytes; noise mean/max 6.630/10.527 ms, 319,229 bytes. No camera/model imports. Existing JPEG quality, dimensions and byte cap retained. Real 8/10 FPS BEFORE/AFTER remains NOT MEASURED; operator measurement required.
- Final offline verification after optimization: Vision 74 PASS + realtime 20 PASS; full Python 270 PASS / 0 FAIL / 0 ERROR; JS 84 PASS / 0 FAIL; AST 96 files, both JS syntax checks, pip check and git diff --check PASS. External worker 5/5 smoke scenarios PASS with camera/model/network doubles and real OpenCV synthetic JPEG only. best.pt and external worker SHA-256 unchanged. No physical camera execution or live performance claim.
- Pre-optimization bytes of 11 changed source/test/config files preserved in ignored `.runtime/preview-performance-before/`. No rollback from committed HEAD (would discard pending S-V0.3). Exact A/B commands, 5 FPS conservative rollback, full backup rollback and timing interpretation are in Documentation/VISION_V0_LIVE_PREVIEW.md. No commit/tag/push.

## Earlier diagnosis — WS / NO_DATA before operator correction

- Preserved all pending S-V0.3 work on HEAD `af36758d2399398687a3be8f6d8e09f0ba9c183d`. No runtime algorithm, external worker, .env, PLC, database schema or Product/quality contract changed in this follow-up.
- Actual repo venv already contains websockets 17.2 (package filesystem timestamp 14:55:33 local), uvicorn 0.52.4, Python 3.14; wsproto absent. Config.load selects WebSocketsSansIOProtocol; `/ws/snapshot` resolves on the included realtime router. FastAPI lazy `_IncludedRouter` entries must not be mistaken for missing routes.
- One listening Uvicorn app process was observed (PID 5820, venv launcher parent 21572, started 14:56:48); launcher/child are not two backend workers. Live anonymous WS upgrade reaches Auth and returns HTTP 403, not 404. Old startup warnings were not captured; missing dependency in the OLD process remains a plausible explanation, not retrospectively proven. Current browser refresh recognizes MANAGER and opens Overview without a new WebSocket console error; authenticated HTTP 101 is still pending direct evidence.
- Confirmed NO_DATA configuration cause: actual backend and Basler worker startup environments have no ingest/publish enable flags or service credential. Worker has no repo PYTHONPATH. Backend guard directly returns 503 `Vision ingest disabled`; no accepted frame exists in its RAM store. OpenCV detection alone does not enable publishing. No shared nonempty credential was found (boolean comparison only; no secret printed).
- Added `websockets==17.2` to project requirements (already installed; no reinstall needed), plus one offline Uvicorn protocol regression. Operator A/B commands in `Documentation/VISION_V0_LIVE_PREVIEW.md` now explicitly select `--ws websockets-sansio`, one worker, local origin, shared DPAPI credential, and both opt-in flags. Only operator starts/restarts the camera.
- Checks: realtime 20 PASS, Vision 66 PASS, full Python 262 PASS / 0 FAIL / 0 ERROR; JS 77 PASS; AST 96 files, dashboard/preview syntax, pip check and diff check PASS. Tests use doubles; live inspection used loopback and existing browser authentication, no fabricated camera frame/DB record.
- Pending operator restart with corrected config, then capture actual preview POST 202, fresh REAL observation, valid image/Overview annotations and authenticated WS upgrade. No camera was started by the agent. No commit/tag/push.

## Implemented path

Existing external Basler acquisition → existing YOLO inference → existing OpenCV annotated frame → opt-in `BaslerBridge` → existing `ObservationPublisher` background sender → same FastAPI app → RAM observation/image pair → authenticated Overview preview.

No second camera/inference loop, camera object in FastAPI, new server, migration, image persistence, Product ID, Inspection record, sorting command or quality classification. PLC Device Map and Mitsubishi work remain FROZEN. Blister-only detection stays `NOT_EVALUATED`; REAL camera source is independent of SIMULATION machine source. Existing VISION detail and historical OK/NG statistics stay separate.

### Why bounded JPEG polling instead of MJPEG

The MVP uses an equivalent latest-JPEG HTTP preview. Each short response is authenticated anew, with explicit deadlines and no long-lived stream/proxy buffering. The browser has one in-flight request and uses the latest completed annotated image with its own metadata. No image bytes enter `/ws/snapshot`; its legacy/opt-in messages stay compatible.

- `POST /internal/vision/preview`: same service bearer credential/config, direct numeric loopback only, disabled by default; rejects browser Origin/Cookie and forwarding headers. Existing JSON-only observation endpoint remains supported.
- Media type `application/vnd.blister.preview`: four-byte big-endian JSON length, UTF-8 JSON, then JPEG. Ingest JSON is the existing VisionObservationV0, not a second observation schema. Response JSON is `{status, envelope}` using the existing observation envelope. The binary container binds a JPEG to its completed inference; transport identity is not a product/trigger identity.
- All payload/JPEG/contract checks occur before acceptance. Store updates observation and `(revision, JPEG)` without awaiting; any later JSON-only, error or unavailable observation invalidates the old image. Duplicate/out-of-order/future/expired observations do not refresh image age. Backend restart creates NO_DATA/new epoch and no image.
- `GET /vision/preview`: existing Observer/Manager session authentication on every request; custom `X-SCADA-Preview: 1` header; same-origin, local loopback, no proxy/tunnel. Returns packet only for LIVE, otherwise JSON `NO_DATA/STALE/OFFLINE/ERROR` and no pixels. Browser cookies never authorize service ingest. Credential is never sent to JS or inserted into URLs.
- `Cache-Control: no-store`, `Cross-Origin-Resource-Policy: same-origin`, existing nosniff and Host/session protections. No auth bypass, public media feed or CORS exception.

### Bounds and limitations

- ONE backend worker and ONE worker producer only. Enabled ingest retains S-V0.2 local-origin/WEB_CONCURRENCY validation. Use explicit `--workers 1`; do not launch multiple instances or override with another worker count. RAM state is not shared between processes.
- Stable configuration is 5 FPS, with the SAME BLISTER_VISION_PREVIEW_FPS in both processes. Browser reads X-Preview-Interval-Ms but clamps its interval to 200..1000 ms (5 FPS or slower) and schedules start-to-start, one GET/decode at a time. Publisher schedules POST start-to-start. Python's explicit 1..10 range remains only for compatibility; do not increase the operator setting in this phase. These are ceilings, not measured FPS; frame-loop quantization, network/DB/decoding and timer delays can reduce unique display rate.
- JPEG max 512 KiB; metadata max 64 KiB; total max 589828 bytes. Resize preserves aspect ratio inside 960×720, never upscales. Server validates JPEG frame headers/dimensions/scan markers and exact expected resized dimensions; it does NOT perform full pixel decoding. Browser decodes before display and rejects invalid images. Trusted local worker creates JPEG with OpenCV, quality 75.
- One latest immutable packet in publisher and one latest JPEG in backend; no frame backlog. Oversized/invalid preview is dropped without renewing freshness. JPEG resize/encode occurs at the gated preview rate on the worker loop; HTTP runs only on the background publisher thread. Encoding overhead needs measurement on real hardware.
- At most four active authenticated SESSION leases (idle expiry five seconds); tabs sharing a session share a token bucket with capacity two and refill at configured FPS. Use one Overview tab per session when measuring. A second tab can receive 429; clients honor bounded Retry-After/backoff. Normal client cadence stays at configured FPS, capped at 10; the server allows a two-request burst, not sustained extra FPS. At most four simultaneous media sends, each capped at two seconds; leases hold only session IDs/times/token balances, never image copies. A slow client cannot hold the producer; TCP/ASGI/proxy buffers are deployment concerns, not a hard process-RSS guarantee.
- Body ingest deadline two seconds, one in-flight image upload; existing rate gate shared with JSON observations. Publisher uses one-second socket timeout, drops failed items and backs off up to five seconds. No endless retry of an old frame. Close gives the final unavailable state a best-effort one-second drain opportunity, then closes with the existing bounded thread join; TTL is still authoritative if HTTP fails.
- Browser request/decode freshness is conservative: 1.5-second abort covers both fetch and decode; original age + monotonic elapsed + old server time checks. Temporary rate/transport errors retain only a still-fresh frame with a warning, never reset its age. Stale (>5 seconds), explicit camera OFFLINE/ERROR, access denial, logout, navigation away or hidden document removes the image/count/FPS. Decode/response arriving after logout/navigation cannot restore it. DOM rendering uses textContent, not runtime innerHTML.
- No Cloudflare/public preview in this phase. Both ingest and media GET reject proxy/foreign-origin use. A later remote-media design needs separate authentication/access/proxy review, not removing these guards.
- Normal worker stop publishes OFFLINE best effort. Camera/SDK failure publishes NOT_AVAILABLE; inference failure publishes ERROR referring to the last acquired camera frame, then the stopped producer ages to STALE. No automatic reconnection was added. No captured timestamp or camera frame ID is invented.

## External worker change and rollback evidence

External file: `D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\basler_yolo.py`.
Backup made BEFORE editing: `basler_yolo.py.s-v0.3-before.bak` in the same folder.
Backup SHA-256: `d70b7d0ecd879b341dc22425f684f824df969c91222e67ad78830a7649064f07`.
Current worker SHA-256: `510a3953155b0fec8a7c1ddcdf8740733c4c7c5466568661fbdd8e0635dd5009`.
The worker is outside the Git repository: a future repo commit alone will not include or roll back this edit. Keep the backup. To roll back after stopping the worker, copy this verified backup onto the worker; do not touch best.pt.

Exact external diff was inspected. Additions:

- Opt-in environment flag/import of bridge, using repo on PYTHONPATH. Flag absent/false preserves standalone acquisition without requiring the repo import.
- Existing first-device selection, LatestImageOnly, converter BGR8packed, model path and prediction settings are preserved. No fixed camera IP/serial is invented; bridge reads the actually opened device serial.
- Bridge initialized once; acquisition setup is inside cleanup coverage. Existing predict executes exactly once per frame. Bridge receives that result and that annotated frame before OpenCV preview resize.
- Original xyxy floats and precise midpoint metadata; result.orig_shape must match frame.shape. Annotation retains bbox/center and now prints `Blister <confidence>` visibly inside the top edge. OpenCV preview is retained.
- Loop FPS uses monotonic elapsed time, unknown when unavailable; inference_ms stays null. Timestamp is captured before JPEG encoding, never renewed by HTTP retry. Model checksum is calculated from the actual selected file; no model version is invented.
- Grab/inference/setup failure and normal exit publish bounded health, with camera cleanup even if publisher close fails. No new reconnect, machine control or model training.

`best.pt` unchanged: 5,438,725 bytes; SHA-256 `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`. No weights loaded, copied or executed in this phase.

## UI / future Digital Twin anchor

OVERVIEW → existing `section.panel.overview-process` retains its title BLISTER INSPECTION & SORTING PROCESS. Replaces the stage diagram with `#camera-preview-viewport`, image `#camera-preview-image`, explicit status/source/count/detection/FPS and NOT_EVALUATED. The machine telemetry strip and latest recorded product remain separate. No simulated stage is promoted to verified equipment health.

Viewport is responsive `height: clamp(220px,43vh,540px)`, min-height 220px, object-fit contain and bounded panel overflow; it never stretches frame aspect ratio. Existing desktop shell/header/navigation remain.

HOME → `section.panel.process-panel` (MACHINE PROCESS AREA) now contains `#digital-twin-viewport`: flex:1; min-width/min-height:0; position:relative; overflow:hidden. Its grid position remains center column, middle row (`.home-grid`), with existing 1366/1920 media queries. It is only a clearly DEFERRED placeholder, no fake model/camera/telemetry. S-DT-01 can attach a WebGL canvas here using actual container size/ResizeObserver. Orbit/Pan/Zoom/Reset View, user Blender/SketchUp assets and SIMULATION/DEMO source belong to S-DT-01; REAL axis synchronization remains deferred until final Ladder/Device Map.

## Prior offline verification (before performance optimization)

- Focused Vision: 66 PASS / 0 FAIL / 0 ERROR.
- Full Python: 261 PASS / 0 FAIL / 0 ERROR.
- Full JavaScript: 77 PASS / 0 FAIL.
- Python AST: 96 repository files PASS; external worker AST PASS.
- Syntax dashboard.js/preview.js PASS; pip check PASS; git diff --check PASS.
- External-worker offline smoke: 5/5 PASS with real OpenCV JPEG encode/decode on synthetic numpy frames. Blister/empty/inference-error/camera-error/open-error scenarios; class/confidence drawing and original bbox tested. All worker imports are stripped from its test AST; camera/pylon/torch/YOLO are doubles. No physical camera, CUDA/model inference, PLC, database connection or HTTP request.
- ASGI tests cover authenticated image route, roles/revocation, token/Origin/proxy rejection, no-cache, packet limits, pair consistency, invalid updates not renewing age, rate/viewer caps, slow send independent of ingest, restart/NO_DATA/error/stale and JSON observation compatibility.
- JS DOM harness covers preview navigation/session, binary packet and decode double, unknown/zero/stale, slow request, logout race, old timestamps, invalid quality and credential-free browser requests. Existing 72 tests preserved except obsolete assertions about the replaced eight-stage diagram were changed to the new approved UI contract while retaining machine UNKNOWN checks.
- Initial test fixes: one ASGI double lacked scope.type and waited forever (stopped only that test process; added a bounded wait); stale diagram assertions updated; external Python 3.10 stdout required `-X utf8`. Final regressions all pass. No runtime defect is being hidden by weakened assertions.
- Real browser layout/network E2E, camera stream, model compatibility/accuracy and performance are NOT TESTED. Offline evidence is not a live-camera PASS claim. No new dependency installed; existing external OpenCV used only for synthetic pixels.

Reproduce offline from repo:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_vision_*.py' -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/dashboard.test.cjs
node --check dashboard/dashboard.js
node --check dashboard/preview.js
.\venv\Scripts\python.exe -B -m pip check
$env:PYTHONPATH = 'D:\Blister_AI_System'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B tests/vision_worker_offline_smoke.py --worker 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\basler_yolo.py'
git diff --check
```

## Real demo commands — OPERATOR START ONLY, not executed in this phase

Preconditions: operator explicitly starts camera-only smoke; current MAIN PostgreSQL available for existing browser auth; no second camera owner (pylon Viewer/another worker). Confirm expected first enumerated camera, actual frame format and model environment. PLC/Gateway REAL remain off; a stale/UNKNOWN machine is valid while camera is REAL. No migration or new account is needed. Do not start Quick Tunnel.

**Terminal A — PowerShell, backend.** Close any old backend instance normally first. Generate a private token without printing it; share via a Windows DPAPI-encrypted ignored file between terminals of the SAME Windows user. This creates only local encrypted credential material, not a database record. Do not print environment variables/token or commit `.runtime`.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path '.runtime' -Force | Out-Null
$env:BLISTER_VISION_INGEST_TOKEN = & .\venv\Scripts\python.exe -B -c "import secrets; print(secrets.token_urlsafe(32))"
$visionSecure = ConvertTo-SecureString $env:BLISTER_VISION_INGEST_TOKEN -AsPlainText -Force
$visionSecure | ConvertFrom-SecureString | Set-Content -LiteralPath '.runtime\vision-preview-token.dpapi' -Encoding UTF8
$env:BLISTER_WEB_ORIGIN = 'http://127.0.0.1:8000'
$env:WEB_CONCURRENCY = '1'
$env:BLISTER_VISION_INGEST_ENABLED = 'true'
$env:BLISTER_VISION_OBSERVATION_SOURCE = 'REAL'
$env:BLISTER_VISION_PREVIEW_FPS = '5'
.\venv\Scripts\python.exe -X utf8 -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --no-proxy-headers --no-access-log
```

Do not set BLISTER_VISION_SOURCE=REAL: that is the distinct guarded Inspection adapter, not this observation producer. The environment overrides backend .env; no .env edit is necessary. Backend startup and browser login are runtime operations for the approved demo, not part of the offline tests above.

**Browser:** open `http://127.0.0.1:8000/dashboard/`, log in with an existing Observer or Manager. OVERVIEW initially shows NO_DATA. No credential in the URL/browser. VISION retains Detection Only and historical Inspection panels.

**Terminal B — PowerShell, ONLY when ready to start physical camera:**

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$ErrorActionPreference = 'Stop'
$visionSecure = Get-Content -LiteralPath '.runtime\vision-preview-token.dpapi' -Encoding UTF8 | ConvertTo-SecureString
$env:BLISTER_VISION_INGEST_TOKEN = [System.Net.NetworkCredential]::new('', $visionSecure).Password
$env:PYTHONPATH = 'D:\Blister_AI_System'
$env:BLISTER_VISION_PUBLISH_ENABLED = 'true'
$env:BLISTER_VISION_INGEST_URL = 'http://127.0.0.1:8000/internal/vision/observations'
$env:BLISTER_VISION_PREVIEW_FPS = '5'
$env:BLISTER_VISION_PREVIEW_DIAGNOSTICS = 'true'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\basler_yolo.py'
```

Review OVERVIEW at 1366×768 and 1920×1080; confirm actual moving image/bbox/class/confidence and REAL source. Present/remove a Blister: DETECTED/count vs valid NOT_DETECTED/0, always NOT_EVALUATED and no product record. Compare VISION bbox/center/source/freshness; metadata may be a later frame than the throttled Overview, but each Overview packet is internally paired. Do not interpret that time difference as quality mismatch.

Press `q` or Esc in OpenCV for clean worker stop (Ctrl+C also enters cleanup). Expect OFFLINE if the final update arrives; otherwise STALE within five seconds, hidden old image. If testing abrupt producer loss, expect STALE, not NOT_DETECTED/0. No physical unplug is required. Restart worker only deliberately; no auto-reconnect was added.

Then Ctrl+C backend in Terminal A. In BOTH terminals remove process variables after stopping:

```powershell
Remove-Item Env:BLISTER_VISION_INGEST_TOKEN,Env:BLISTER_VISION_PUBLISH_ENABLED,Env:BLISTER_VISION_INGEST_ENABLED -ErrorAction SilentlyContinue
$visionSecure = $null
```

Remove only the generated encrypted token file after both processes have stopped:

```powershell
Remove-Item -LiteralPath 'D:\Blister_AI_System\.runtime\vision-preview-token.dpapi'
```

No broad cleanup/reset, no DB deletion, no hardware commands. Keep worker backup. Remaining gate: operator-run camera/browser smoke and confirmation of actual camera identity/format, installed model/SDK compatibility, throughput/latency and real disconnect recovery.

## Operator performance measurement / comparison

Run the exact Terminal A/B blocks above after stopping old B with q/Esc and old A with Ctrl+C. No second camera owner. Backend flags must be set BEFORE process startup; one worker only. Keep the DPAPI credential private. The commands disable repetitive Uvicorn access logs to avoid per-frame terminal overhead; application/Auth/security behavior is unchanged. Publisher ACCEPTED counts are only HTTP 202 responses. To inspect raw HTTP status briefly, omit --no-access-log for a diagnostic run, then restore it. Do not pipe whole environments/credentials to logs.

1. Warm up the existing camera/model for 20 seconds. Keep Overview visible in one tab; use the same scene, model and window size for comparisons. Leave camera acquisition/inference settings and best.pt unchanged.
2. Terminal B, PREVIEW_TIMING stage=bridge: samples/seconds is encoded/submitted preview FPS, not camera inference FPS. sums.encode_ms/samples and maxima.encode_ms measure resize+JPEG; sums.submit_ms/samples measures serialization/submit; worker_loop_fps is the sampled existing loop value, not isolated YOLO timing. First window includes startup: discard it.
3. Terminal B, stage=publisher: sums.accepted/seconds is actually accepted publish FPS; sums.failed is POST failure count, sums.rate_limited is 429 count. http_ms covers the real POST call; queue_ms measures submit-to-send waiting. Summaries are fixed aggregates at most once per stage per 10 seconds, no unbounded samples or frame logs. Diagnostics can be disabled with BLISTER_VISION_PREVIEW_DIAGNOSTICS=false in B before restart.
4. Browser DevTools Console: run `resetCameraPreviewDiagnostics()`, leave Overview visible for 30 seconds, then run `cameraPreviewDiagnostics()`. Read display_commits_fps, duplicates, requests, failures, rate_limited, get_ms_mean, decode_ms_mean, accepted_age_ms_mean, frame_age_ms_mean/max. Values come from completed operations, never from configured FPS. DOM commit after successful JPEG decode is the display measurement; it is NOT a hardware measurement of monitor paint/photons. Worker-loop FPS displayed on the page is separate.
5. Timing chain: A exact YOLO completion is NOT instrumented; observed_at is bridge entry AFTER existing inference/annotation. B encode and C submit use perf_counter. D HTTP duration is in publisher summaries. E acceptance uses existing server_received_at and POST Server-Timing preview_ingest duration (body + validation/store); no schema change. F GET includes response body and G decode is timed in browser. H callback-to-DOM age uses observed_at and wall clock; browser/worker clocks must agree. Sensor captured_at and inference_ms remain null, never invented.
6. Worker stopped: expect OFFLINE best effort, otherwise STALE within existing TTL/watchdog; image/count vanish. Hidden tab clears/aborts and resumes without replay. A 429 backs off; repeated errors or poor smoothness are a failed operator test, not a target-FPS PASS.
7. Keep both processes at 5 FPS. Do not increase to 8/10 FPS in this phase. Stability over the required 60 seconds takes priority; 2–4 displayed FPS is acceptable.

Optional CPU reading in a third PowerShell terminal (does not start any process):

```powershell
Get-Process python | Select-Object Id, CPU, WorkingSet64
```

CPU is cumulative processor seconds, NOT a percentage. For the same backend/worker PIDs, compare two samples separated by a measured 30 seconds; CPU delta / elapsed seconds gives occupied logical cores. PID selection must be verified locally; do not print CommandLine/environment because they may contain credentials.

| Measurement | Before | After |
|---|---|---|
| Actual camera/YOLO loop FPS | Not recorded numerically | Operator test pending |
| Accepted preview POST FPS | HTTP 202 confirmed by operator; rate not recorded | Operator test pending |
| Unique browser DOM commits/s | Not measured | Operator test pending |
| Callback-to-display frame age | Not measured | Operator test pending |
| Resize + JPEG (synthetic, not camera) | No pre-change measurement | Flat mean 3.671 ms; noise mean 6.630 ms (30 each) |

Do not put configured FPS into this table as a measured outcome. Tests with controlled clocks prove scheduler behavior (30 ms GET + 10 ms decode leaves 160 ms until a 200 ms start deadline), not real camera throughput.

### Safe rollback without losing uncommitted S-V0.3

Historical recovery recipe, NOT executed for the current stable-preview fix. Do not run it as part of the operator retest: the backup predates newer safeguards and requires contract review before any future restore. Current recovery is the narrow timer fix plus 5 FPS configuration described at the top.

First use conservative transport settings: stop B and A normally, set BLISTER_VISION_PREVIEW_FPS=5 in BOTH, restart with the same working token/local flags, reload Overview. Keep fixes to scheduling/auth/TTL. This restores the earlier publisher ceiling, while the corrected browser scheduler polls at 5 FPS rather than reproducing the old double throttle.

For an exact software rollback to the working pre-optimization S-V0.3 bytes, stop B/A first and run ONLY this explicit file list from the repo. The backup deliberately contains no .env, token or model. It includes prior uncommitted work. Do NOT use git restore/reset to HEAD. After restoring, use the previous A/B settings (B=5) and reload the browser; full rollback also removes diagnostics and restores the old scheduler/rate ceilings.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$previewBackup = Join-Path (Get-Location) '.runtime\preview-performance-before'
$previewFiles = @(
    'dashboard/preview.js', 'vision/basler_bridge.py', 'vision/observation_publisher.py',
    'vision/preview_protocol.py', 'backend/vision_preview.py', 'backend/vision_observations.py',
    '.env.example', 'tests/dashboard.test.cjs', 'tests/test_vision_bridge.py',
    'tests/test_vision_publisher.py', 'tests/test_vision_preview.py'
)
foreach ($previewFile in $previewFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $previewBackup $previewFile) -PathType Leaf)) {
        throw "Missing preview backup: $previewFile"
    }
}
foreach ($previewFile in $previewFiles) {
    Copy-Item -LiteralPath (Join-Path $previewBackup $previewFile) -Destination $previewFile -Force
}
git diff --check
```

Backup remains ignored, never staged. Documentation must then record that optimization was rolled back; do not leave a performance-ready claim as current. No database/PLC rollback or hardware configuration change is involved.


## External worker reproducible integration diff

This is a handoff artifact, not a command to run the camera. Keep both worker files outside the repo. Start from the verified original backup above; save the following diff as a UTF-8 patch outside the project, in a separate handoff directory containing only a copy named `basler_yolo.py`. Run `git apply --unidiff-zero --check <patch-file>` there, then `git apply --unidiff-zero <patch-file>` only after the check passes. Do not apply twice or overwrite a different worker version. These operations edit a copy only and do not execute it. Compare resulting UTF-8 text with the reviewed worker (line endings may differ), then run the existing offline smoke harness. Deploy to the external worker location only after review and with the camera stopped; use the documented A/B opt-in environment. Preserve the original backup and model unchanged.

```diff
--- a/basler_yolo.py
+++ b/basler_yolo.py
@@ -2,0 +3 @@
+import os
@@ -52,0 +54,5 @@
+    bridge = None
+    if os.getenv('BLISTER_VISION_PUBLISH_ENABLED', 'false') != 'false':
+        from vision.basler_bridge import BaslerBridge
+        bridge = BaslerBridge.from_environment(MODEL_PATH)
+
@@ -66,0 +73,4 @@
+        if bridge:
+            bridge.start()
+            bridge.unavailable()
+            bridge.close()
@@ -79,13 +89 @@
-    camera.Open()
-
-    print(
-        "Opened:",
-        camera.GetDeviceInfo().GetModelName()
-    )
-
-    camera.StartGrabbing(
-        pylon.GrabStrategy_LatestImageOnly
-    )
-
-    previous = time.time()
-
+    inference_failed = False
@@ -92,0 +91,17 @@
+        if bridge:
+            bridge.start()
+        camera.Open()
+
+        print(
+            "Opened:",
+            camera.GetDeviceInfo().GetModelName()
+        )
+
+        camera.StartGrabbing(
+            pylon.GrabStrategy_LatestImageOnly
+        )
+
+        previous = time.monotonic()
+
+        if bridge:
+            bridge.camera_id = camera.GetDeviceInfo().GetSerialNumber() or None
@@ -101,0 +117,2 @@
+                if bridge:
+                    bridge.unavailable()
@@ -111,7 +128,14 @@
-            results = model.predict(
-                source=frame,
-                imgsz=IMG_SIZE,
-                conf=CONFIDENCE,
-                device=device,
-                verbose=False
-            )
+            try:
+                results = model.predict(
+                    source=frame,
+                    imgsz=IMG_SIZE,
+                    conf=CONFIDENCE,
+                    device=device,
+                    verbose=False
+                )
+
+            except Exception:
+                inference_failed = True
+                if bridge:
+                    bridge.unavailable(inference=True)
+                raise
@@ -163,2 +187,2 @@
-                        f"{conf:.2f}",
-                        (int(x1), int(y1)-10),
+                        f"Blister {conf:.2f}",
+                        (int(x1), max(20, int(y1)-10)),
@@ -181,3 +205,3 @@
-            now = time.time()
-
-            fps = 1/(now-previous)
+            now = time.monotonic()
+
+            fps = 1/(now-previous) if now > previous else None
@@ -189 +213 @@
-                f"FPS : {fps:.1f}",
+                f"FPS : {fps:.1f}" if fps is not None else "FPS : UNKNOWN",
@@ -206,0 +231,6 @@
+            if bridge:
+                try:
+                    bridge.completed(frame, display, result, model.names, fps)
+                except ValueError:
+                    pass  # Invalid/oversized preview is dropped; backend TTL expires without renewal.
+
@@ -229,7 +259,13 @@
-        if camera.IsGrabbing():
-            camera.StopGrabbing()
-
-        if camera.IsOpen():
-            camera.Close()
-
-        cv2.destroyAllWindows()
+        try:
+            if bridge:
+                if not inference_failed:
+                    bridge.unavailable()
+                bridge.close()
+        finally:
+            if camera.IsGrabbing():
+                camera.StopGrabbing()
+
+            if camera.IsOpen():
+                camera.Close()
+
+            cv2.destroyAllWindows()
```
