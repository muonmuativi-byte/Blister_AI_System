# Phase 09E — Real Basler + real PLC + Web SCADA observability

Date: 2026-10-30. Status: **software integration runnable; combined operator LIVE acceptance pending**. Physical AUTO remains gated.

## Source audit

- `VisionSession` is the only Basler/YOLO/tracker worker and already emits full five-class snapshots, Object UID and source clock evidence to `frames.jsonl`. It did not stream these rich snapshots to Web SCADA.
- Existing `BaslerBridge`/Vision V0 Web ingest is detection-only, accepts the older `Blister` taxonomy and has no Object UID, QualityResult, PLC or Gateway state. It remains unchanged.
- Existing Web SCADA has authenticated REST/WebSocket snapshots and Vision V0 freshness, but its machine snapshot comes from database collection telemetry; it is not the Phase30 raw MC diagnostic.
- `gateway/plc/mc_udp.py` is a one-request MC 3E Binary UDP reader, not a polling service. Phase09E composes it in one READ-only worker and imports the Phase09D allowlist; no second MC client/codec was created.
- `LifecycleLedger` and `JobCandidateAdapter` already provide stable Candidate identity and per-UID dedup. Phase09E records blocked Candidates directly and never constructs `Sender`, `MailboxWriter` or a writer owner.

## Implemented path

`scripts.phase09e_observability` is the operator entry point. It acquires the existing `.runtime/vision_standalone/owner.lock` plus one Phase09E process lock, starts one `VisionSession`, and runs one independent PLC READ worker. UDP timeout cannot block the camera/inference loop; both paths keep only current status rather than a work backlog.

The process creates:

- `vision/run-*/frames.jsonl` and normal VisionSession artifacts;
- `job_candidates.jsonl` and hash-chained `gateway_lifecycle.jsonl`;
- `latest_status.json`, `status_history.jsonl`, and final `health_report.json`;
- canonical `.runtime/phase09e/active_status.json` for Web SCADA.

The normalized status preserves three time domains: Basler device ticks/block ID, host monotonic arrival plus UTC processing timestamp, and the host UTC PLC request window. D400 is never read and no post-inference encoder value is presented as capture evidence.

Gateway behavior is fixed to `HOLDING_INVALID_CANDIDATES`: queue depth 0, writer inactive, source2 blocked, dispatch disabled, motion false and PLC write false. Recipe `draft-20261029-v1` must remain `PROPOSED`; the entry point refuses an unexpected recipe approval state instead of silently changing policy.

## Web SCADA

The authenticated `GET /integration/status` reads a bounded local snapshot and applies a 3-second freshness gate. Missing, malformed, future-dated or safety-conflicting files fail closed. The Vision page shows:

- camera STREAMING/OFFLINE, FPS and inference latency;
- latest Object UID and `NOT_EVALUATED` quality;
- PLC connectivity, raw D200, and epoch/lease readiness;
- blocked Gateway Candidate count and queue depth;
- permanent FALSE indicators for motion eligibility and PLC write.

When the integration process stops or fails to update, the frontend hides camera, PLC, UID and D200 live values and displays STALE/OFFLINE/UNKNOWN. D1480–D1483 equal zero is explicitly `NOT_READY_ZERO_EPOCH_LEASE`; nonzero remains `UNVERIFIED_NONZERO_EPOCH_LEASE`, never READY.

## Verification completed by Codex

### Real PLC READ-only smoke

At `2026-10-30T04:25:53Z`, the new Phase09E poller received 5/5 valid responses from `192.168.0.10:5040`, all end code `0x0000`:

| Range | Value | RTT ms |
|---|---|---:|
| D200 | `[0]` | 6.8985 |
| D270 | `[0]` | 4.7214 |
| D1100–D1115 | 16 × `0` | 4.6874 |
| D1480–D1483 | 4 × `0` | 4.7652 |
| D3080–D3082 | `[0,0,0]` | 4.7458 |

Median RTT was `4.7458 ms`; result `CONNECTED`, readiness `NOT_READY_ZERO_EPOCH_LEASE`, `write_performed=false`.

### Saved real LIVE evidence and regression

- All 305 observations from the prior 307-frame Basler LIVE session were fed through the online Coordinator: one confirmed UID produced one Candidate, later observations were deduplicated, queue stayed 0, recipe remained PROPOSED, and write/motion stayed false.
- Project regression: 82 relevant Python tests PASS, including Phase09D/09E, MC reader/probe, Candidate, ledger/Gateway and timing.
- Official Phase09A/bridge handoff: 22/22 PASS.
- Web SCADA: 94/94 JavaScript tests PASS, including new fresh/stale Phase09E rendering. Python/JavaScript syntax and `git diff --check` PASS.
- The Vision Python dry run succeeds without opening camera or PLC. Codex did not run combined Basler LIVE or browser acceptance.

## Operator LIVE acceptance

Close Pylon Viewer and Vision Standalone first. Keep servo, conveyor, vacuum and AUTO dispatch inhibited.

Terminal 1 — **PowerShell**, directory `D:\Blister_AI_System`, start existing Web SCADA if it is not already running:

```powershell
.\venv\Scripts\python.exe -X utf8 -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --no-proxy-headers --no-access-log
```

Terminal 2 — **PowerShell**, same directory, use the verified Vision Python that ran the prior Basler session:

```powershell
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m scripts.phase09e_observability --live --confirm-camera-free --confirm-plc-read-only --seconds 60 --plc-poll-seconds 1
```

During the 60-second run, log in to `http://127.0.0.1:8000/dashboard/`, open **VISION**, and observe the Phase09E panel. Expected: FRESH, camera STREAMING, PLC CONNECTED, real Object UID when a confirmed blister is present, quality NOT_EVALUATED, Candidate/Queue `1 / 0` for one UID, motion FALSE, PLC write FALSE. With current PLC values, readiness must be `NOT_READY_ZERO_EPOCH_LEASE`.

After stop, Terminal 2 prints the session folder and `state=STOPPED`. Preserve its `health_report.json` and `status_history.jsonl`. The panel must change away from live data within three seconds. Any second camera owner, MC timeout/wrong sender/end code, duplicate Candidate for the same UID, nonzero queue, WRITE/motion flag, recipe other than PROPOSED, or retained live state after stop is FAIL.

## Still required before TEST WRITE

1. GX Works2 Online Compare log proving the CPU program/parameters match the hashed Phase30 package; this remains NOT VERIFIED.
2. PLC specialist acceptance of F1–F6: owned snapshot consume/backpressure, staging mapping, reset/rearm, source policy, and identity-bound lifecycle feedback. Current reviewed Phase30 still ends bridge validation at M838–M841.
3. Approved Product Recipe and real ground-truth acceptance; current recipe is PROPOSED.
4. Accepted MACHINE/TCP transform and camera–encoder synchronization at capture; no D400 substitute.
5. Reviewed source2 protocol migration and isolated source1 TEST WRITE plan. No PC direct write to D210–D213/M510/M540.

Cross-session physical-object dedup cannot be inferred after a camera tracking-generation restart. A restart creates a new identity but still cannot enqueue, write or move; operator reconciliation is required before any future production release.
