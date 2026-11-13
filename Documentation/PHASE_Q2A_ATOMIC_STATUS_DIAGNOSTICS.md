# PHASE Q2A — ATOMIC STATUS PUBLICATION DIAGNOSTICS

Status: **HARDWARE ACCEPTANCE PASS — BASIC 5-MINUTE SCOPE**.

Hardware closeout evidence is recorded in
`Documentation/PHASE_Q2_CANONICAL_STABILITY_CLOSEOUT.md`. Runtime
`845a7cd6-ef93-491a-9d80-ba057d06b22e` processed 3,887 accepted snapshots over
497.557 seconds of live Vision data with queue overflow zero. The historical
status-publication stall did not recur: combined `STATUS_PUBLICATION` max was
33.432 ms, global atomic max was 24.025 ms, and session atomic max was
17.207 ms. Eight bounded global WinError 5 retries all recovered; there were no
publisher failures or atomic slow events. This proves the stated test window,
not long-run resolution of the intermittent historical condition. Q2B is not
required for current basic acceptance.

Q2A instruments the existing synchronous, crash-safe status path. It does not
change queue capacity 8, `REJECT_NEWEST_FAIL_CLOSED`, publication frequency,
thread ownership, `fsync`, atomic replace, PLC access, Gateway admission, or
motion gates.

## Hardware evidence boundary

The latest canonical hardware artifact remains runtime
`dc5a2b73-b6da-421c-8802-732d90b658f1`, Vision
`6e60c064-0503-4275-aa56-b1607e7de792`, Launcher
`06059b18-b3d5-4917-8bda-a515f3aa7bfd`. It failed closed after six rejected
snapshots. No newer canonical session exists locally, so the operator's later
observation that Vision did not close is not yet a verified resolution.

## Instrumented paths and stages

`GLOBAL_ACTIVE_STATUS` identifies the single authoritative
`.runtime/canonical_runtime/active_status.json` publisher.
`SESSION_LATEST_STATUS` identifies the per-session `latest_status.json` write.
Each path independently records bounded count/average/p95/max metrics for:

- `JSON_SERIALIZATION`
- `TEMP_FILE_CREATE`
- `TEMP_FILE_WRITE`
- `FLUSH`
- `FSYNC`
- `ATOMIC_REPLACE`
- `RETRY_WAIT`
- `TOTAL_ATOMIC_PUBLICATION`

Metrics include success/failure counts, total/max retry count, publications with
retry, sanitized Windows error evidence, and up to 32 slow events. Evidence has
publisher identity, path type, runtime/Vision session IDs, frame ID and
publication reason. It does not contain the JSON payload, image data, secrets,
or full filesystem path. Samples and errors are bounded in memory and are
persisted through the existing status/final timing artifacts.

## Publication call sites

All production calls remain on the one canonical consumer thread:

| Reason | Call site | Contract |
|---|---|---|
| `PER_FRAME_ROUTINE` | `_consume` | One status after each accepted snapshot |
| `PLC_UPDATE_HEARTBEAT` | idle `_run` after a new PLC revision | Publishes fresh READ-only PLC telemetry |
| `PLC_UPDATE_AFTER_EVENT` | `_run` after processing a queued event | Publishes a PLC revision that arrived during processing |
| `VISION_STATE_TRANSITION` | terminal event before a pipeline exists | Preserves Vision state |
| `ERROR_STATUS` | consumer exception handler | Preserves fail-closed error |
| `TERMINAL_STATUS` | `_finalize` | Durable final state/root error |
| `DIRECT_STATE_TRANSITION` | explicit/test call fallback | Auditable default |

Q1 had 1,523 status publications: 1,335 frame publications, 187 PLC update
publications and one terminal publication. The PLC worker does not publish
files itself and no competing canonical writer was found. A PLC revision can
cause a second publication immediately after a frame publication; this is a
Q2B optimization candidate, not removed in Q2A.

Static analysis found a diagnostic ambiguity rather than a proven correctness
bug: `STATUS_PUBLICATION` previously combined two sequential atomic files.
Also, a transient `os.replace` sharing error causes the global publisher to
create, write, flush and fsync a fresh temporary file again before retrying,
with bounded backoff. That behavior can create a long stall, but Q1 has no
retry/sub-stage evidence, so it is not claimed as the historical cause.

## Offline validation

- 17 focused Atomic/Canonical tests ran: 16 PASS and one expected OpenCV skip
  in the project environment.
- 32 Atomic/Canonical/Python Launcher/System Launcher tests ran: 31 PASS and
  one expected OpenCV skip.
- 18 Vision preview tests PASS and 20 realtime tests PASS using discovery.
- 24 Vision Standalone tests PASS in the approved Vision environment.
- Source compile check and `git diff --check` PASS (existing CRLF warnings).

Tests cover independent path timing, every requested sub-stage, a deliberately
slow fsync, WinError 32 retry count/wait/error persistence, complete JSON under
concurrent readers, exclusive writer ownership, preserved previous JSON on
replace failure, sticky root error, terminal evidence, session correlation,
queue overflow fail-closed and all PLC/motion/dispatch gates false.

One unrelated broad invocation exposed existing test-discovery/source drift in
`test_vision_preview` and Phase09F tests. `test_vision_preview` passes under its
required discovery mode; Phase09F failures concern missing RevD test helper
attributes and were not modified in Q2A.

## Operator Q2A capture

From PowerShell in `D:\Blister_AI_System`:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
```

Select `LOCAL_REAL_READ_ONLY`, start the existing BASLER LIVE owner and run for
at least five minutes or until fail-closed ERROR. Do not start another camera
reader. STOP SYSTEM if it remains healthy.

Read the newest `.runtime\canonical_runtime\sessions\run-*` artifacts:

- `timing_diagnostics.json` — authoritative final Q2A timing
- `latest_status.json`
- `integration_summary.json`
- `status_history.jsonl`

Inspect `timing.atomic_publication.GLOBAL_ACTIVE_STATUS` and
`timing.atomic_publication.SESSION_LATEST_STATUS`, including `stages`,
`publication_reasons`, `slow_events`, `errors`, and retry counters. Correlate
with Launcher coordinator log and Vision stdout/stderr.

## Q2B decision gates

- High `ATOMIC_REPLACE`/`RETRY_WAIT` with WinError 5/32/33: identify the reader
  handle or replacement contention before changing publication semantics.
- High global `FSYNC`: review bounded routine publication frequency while
  keeping ERROR/terminal publication immediate and durable.
- High session-latest `FSYNC`: review whether the non-authoritative latest copy
  can be reduced without weakening final artifacts.
- High serialization: reduce or split diagnostic payload only after schema/Web
  compatibility review.
- Publication-reason bursts: evaluate merging adjacent PLC/frame updates while
  preserving the 3-second stale contract.

No Q2B optimization is authorized until the hardware artifact identifies the
dominant path and sub-stage.
