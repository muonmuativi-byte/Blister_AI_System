# Phase09B.2 — LIVE timing audit, 2026-10-29

REAL LIVE TIMING AUDITED — STALE DATA PROTECTION PREPARED.
Physical AUTO remains gated. Root cause of first-call delay remains unresolved.

## Evidence and measured results

Actual root: `D:\Blister_AI_System` (not the escaped path in the request).
Original session: `.runtime/phase09b_live_observations/run-20261029T055358685286Z`.
Raw frames: `vision/run-20261029T055403741626Z/frames.jsonl` within that session.
Read all 307 frames, 307 export envelopes containing 305 confirmed observations, all detections, 309 object lifecycle events, session_summary, validity_report and objects_summary. Whole-session assertions PASS. SHA256 raw frames/detections: `7b4b824b5cc0dc18ae40be95b39dbe1cc7df423faf6e5449b3193231ee5ca058`.

Percentiles use linear interpolation at rank (n−1)*p, milliseconds:

| Metric | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|
| Full model.predict call, 307 frames | 83.943 | 110.692 | 149.081 | 2787.662 |
| Same, excluding first frame (306) | 83.889 | 110.183 | 146.238 | 214.671 |
| Legacy host arrival → snapshot processing | 94.000 | 125.000 | 171.040 | 2843.000 |
| Host arrival cadence interval | 94.000 | 125.000 | 172.000 | 2890.000 |
| Camera capture interval | 94.370 | 125.826 | 187.167 | 2862.552 |
| Processing timestamp UTC interval | 95.177 | 124.996 | 158.541 | 244.374 |

Processing first→last spans 30.083832 s, 306 intervals / span = 10.172 Hz. Camera first→last spans 32.777798 s; host arrivals span 32.797 s. Runner's 30-second timer starts after first processed frame, explaining why the acquisition span includes startup latency. UTC cadence is retrospective evidence, not a monotonic safety clock. Original host ages are quantized; do not infer sub-millisecond accuracy.

## Identity and provenance

Confirmed UID `2885404e-5836-5543-a0a5-6941908293f3`, track T00002: tentative frame1 then confirmed frames2–306 (305 events), expired only on SESSION_STOPPED. There is also tentative UID `46b5ff9c-d7ab-578b-b7ac-3c8813e257bf`, T00001 at frame0, expired TRACK_EXPIRED after the 2.863 s capture gap. Thus one exported confirmed UID, but two ledger UIDs. No duplicate normalized event IDs, all 309 ledger sequence IDs contiguous, frame objects match event log exactly. UID session/generation/track derivation verified through adapter, not fabricated for this audit. This does not prove identity continuity across arbitrary future dropouts.

All exported parent confidence/bbox/center/capture ticks/pocket evidence match persisted source through adapter. Confirmed parent class blister_full (305), confidence min0.964918/max0.968525. Bbox coordinate ranges in pixels: x1 266.709–273.298, y1 184.749–186.671, x2 1047.458–1054.194, y2 766.557–768.403. Camera ticks /125000000 match every relative capture timestamp; camera clock and host arrival remain separate domains. Confidence is detector confidence, not accepted product quality. Class code remains null, quality false, MACHINE/encoder null, motion false, Jobs0. Audit verifies recorded provenance and consistency; it does not independently recapture images or certify physical timing.

## First-call outlier and latest-frame behavior

2787.662 ms is frame0 inside the measured model.predict call. Age at snapshot is2843 ms. Existing installed Ultralytics engine/model.py creates/setup predictor on first predict; engine/predictor.py performs warmup when done_warmup is false. These are candidate contributors within that call. The session did not log warmup state, stage timing, scheduler/CPU trace or dependency source hash at capture. Therefore **cannot attribute the 2.8 seconds specifically to warmup, pure YOLO compute, scheduler or another component**. No model/ROI/H/tracker tuning is justified from this log.

SDK uses LatestImageOnly; application performs synchronous acquisition/predict/tracking, with one latest preview slot. Frame0→1 jumps camera blocks1→92, skipping90 during the first long call. Across blocks1→1043, 1042 gaps minus306 processed transitions =736 unprocessed block IDs. This is not a network packet-loss measurement; transport failed-buffer/resend/lost-packet counters were not logged.

Relative host elapsed minus camera elapsed stays −4.169 to38.791 ms, ends19.202 ms. No evidence of a growing FIFO backlog in this sample; this is consistent with latest-frame replacement. Relative comparison cancels unknown initial offset but cannot establish exposure→host delay, absolute frame freshness, clock synchronization or future timing guarantees. The batch exporter runs only after camera shutdown; its records are historical, never current dispatch commands.

## Changes and fail-closed semantics

- `vision/standalone_session.py`: diagnostic-only same-clock host processing-end timestamp, per-session monotonic clock identity/resolution; caller-supplied clock is explicitly unknown. Logs predictor initialization, warmup before/after, and result.speed stages if available. Does not warm up early, change inference parameters or change tracking. Snapshot-end measurement is before ledger/log/overlay; those later delays require dispatch recheck.
- `vision/observation_timing.py`: validates finite positive configurable threshold (default250 ms, PROVISIONAL_DIAGNOSTIC_NOT_MOTION). Uses only matching explicit host monotonic clock IDs. Conservative age margin adds twice clock resolution. Unknown/mismatched/future/replay timestamps fail closed. STALE_OBSERVATION retains evidence but freshness_valid=false. assess_timing(..., now_ns=..., clock_id=...) recomputes age at dispatch instead of trusting a saved Boolean.
- `vision/job_observation.py`: adds timing to envelopes and confirmed observations; raw snapshot unchanged. All observations retain eligible_for_motion=false, including those within the diagnostic limit. No Job schema or dispatch path added.
- `scripts/phase09b_observations.py`: `--max-observation-age-ms`, timing counts and historical dispatch status in reports. Defaults still DRY_RUN.
- `scripts/phase09b_timing_audit.py`: reproducible read-only whole-session cross-check and percentile report.

Legacy source lacks explicit processing-end clock metadata: all307 re-exported envelopes correctly TIMING_UNKNOWN, never relabeled fresh. Diagnostic old age>250 identifies only frame0 (frame89=250, precision uncertain); this is not retrospective motion acceptance. Historical artifacts must never authorize dispatch. Future Gateway still needs schema, exposure/time synchronization, quality/calibration acceptance and integration of current-clock age checks; this task cannot certify that absent Gateway.

## Validation and artifacts

91 tests PASS: timing7, audit statistics2, observation11, exporter11, standalone21, V1.5.3 tracker8, mailbox simulator31. Mock camera only. Initial unittest package-style invocation could not resolve local tests; reran using tests directory on import path, final suite successful. Added checks for actual mocked session timing metadata and caller-supplied-clock isolation.

Re-export of complete LIVE session PASS:307 frames/305 observations/1confirmed UID, TIMING_UNKNOWN307, Job0, PLCfalse. Original session and19 protected/input hashes unchanged (model/H/ROI/tracker/mailbox included). No hardware camera launched, no network/PLC write, no motion or GX execution, no commit/tag/push. Existing dirty files retained.

Artifacts under `.runtime/phase09b2_timing_audit/`:
- latency_validity_report.json: full statistics/provenance/lifecycle and all original session file hashes.
- reexport/run-20261029T060557535548Z/: new fail-closed observation exports.
- tests.txt, integrity.json, task-source.diff, git-status.txt, git-diff-stat.txt.
Git has pre-existing modified/untracked work; core Vision sources are untracked, so task-source.diff compares pre-task backups rather than claiming git diff contains all changes.

## One operator action next

Run one new30-second LIVE diagnostic capture after releasing Pylon/Standalone camera ownership. PowerShell, project root:

```powershell
Set-Location D:\Blister_AI_System
& 'D:/KhoaHocDoAn/Tailieu_Khoahoc/YOLOV11/Folder_TakePic_ToTrain/yolo_basler_env/Scripts/python.exe' -m scripts.phase09b_observations --live --confirm-camera-free --seconds 30 --max-observation-age-ms 250
```

Expected COMPLETE and new host clock/end/resolution + predict_diagnostics in raw frames; observation timing distinguishes STALE_OBSERVATION/WITHIN_HOST_AGE_LIMIT (UNKNOWN blocks when evidence missing), jobs_created=0 and plc_write_enabled=false. This run supplies additional first-call evidence; it does not grant motion acceptance, and may still need profiling to isolate warmup/scheduler cost.
