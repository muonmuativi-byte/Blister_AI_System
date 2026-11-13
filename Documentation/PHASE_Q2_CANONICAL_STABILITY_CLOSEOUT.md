# PHASE Q2 — CANONICAL BASIC STABILITY CLOSEOUT

Status: **Q2A HARDWARE PASS; Q2B NOT REQUIRED FOR CURRENT BASIC ACCEPTANCE**.

## Session separation

START 1 used Launcher `5b5bada9-6d5b-4256-94b8-3004e0160eef` and Vision
`f417016e-d2bd-4cbd-9f53-671f82310fb1`. It produced zero frames and Vision
ended in `ERROR` with `ValueError: Khong tim thay dung mot camera theo serial`.
The launcher then reported a blank `CANONICAL_RUNTIME_ERROR` and stopped its
Vision/backend processes. The preflight only proved a LAN route over Wi-Fi and
explicitly sent no PLC packet. Therefore PLC-off is operator context, while PLC
unreachability is not independently verified in this session. The verified
direct failure is camera serial lookup. Cleanup was fail-closed and all recorded
PIDs are no longer running. Backlog UX: preserve the Vision root error instead
of displaying an empty Canonical error.

START 2 used:

- Launcher `61167f1d-64d7-40ed-ba32-5b34053840e6`
- Canonical `845a7cd6-ef93-491a-9d80-ba057d06b22e`
- Vision `e88426a8-3624-4e90-86b5-dcf5cdba9221`
- Tracking generation `afd57c99-adc2-4d1e-8a6f-a08c8d54352f`

Launcher duration was 511.095 seconds. Live Vision evidence spans 497.557
seconds, from `07:52:06.716087Z` to `08:00:24.272970Z`. Vision processed 3,887
frames; all 3,887 canonical ingests were `ACCEPTED`. Canonical recorded 3,852
observations, two candidates and 3,850 duplicate observations. Vision frames,
events and Canonical candidates share the same Vision session and tracking
generation; the two candidates use UIDs present in the Vision evidence. The
third Vision UID did not become a candidate.

Queue capacity remained 8 with `REJECT_NEWEST_FAIL_CLOSED`; max observed depth
was 1, final depth was zero, overflow was zero, and no snapshot was rejected.
There was no Canonical error, stale state, publisher failure, PLC write, motion
command or enabled dispatch. Stop was `OPERATOR_STOP_REQUESTED`; Vision stopped
gracefully, the launcher-owned PID list became empty, and all recorded
coordinator/backend/Vision wrapper and reported interpreter PIDs were checked
as no longer running.

## PLC READ evidence

The final summary records 502 polls and 2,510 responses. The persisted
`plc_reads.jsonl` contains 498 poll records and 2,490/2,490 valid row responses;
every row has MC end code `0x0000`. RTT across the persisted rows was average
4.979 ms, p95 7.492 ms and max 14.070 ms. Poll completion gap averaged 1.002 s
and maxed at 1.022 s. The last valid read completed 0.308 s before the operator
STOP request.

Communication was fresh and connected, but readiness stayed
`NOT_READY_ZERO_EPOCH_LEASE`; ACK was `ALL_ZERO_UNVERIFIED`. This does not erase
the separate accepted RevD TEST transaction `REVD-PLC-LIVE-20261102T102326Z`
or authorize replay of Sequence 1. Reconcile why the later read-only session
observed zero epoch/lease before any future write; do not reset or synthesize
those values.

## Atomic publication timing

All values are milliseconds in `average / p95 / max` order.

| Sub-stage | Global active status (4,390) | Session latest status (4,385) |
|---|---:|---:|
| JSON serialization | 1.336 / 2.314 / 17.881 | 1.416 / 2.405 / 5.119 |
| Temp create | 0.641 / 1.642 / 9.417 | 0.716 / 1.696 / 9.853 |
| Temp write | 0.270 / 0.885 / 8.531 | 0.373 / 0.658 / 9.971 |
| Flush | 0.024 / 0.087 / 0.592 | 0.028 / 0.071 / 1.179 |
| fsync | 1.252 / 2.571 / 12.212 | 1.653 / 6.111 / 10.779 |
| Atomic replace | 0.553 / 1.091 / 8.053 | 0.728 / 1.492 / 9.081 |
| Retry wait | 0.021 / 0.000 / 11.962 | 0.000 / 0.000 / 0.000 |
| Total atomic publication | 4.304 / 10.233 / 24.025 | 5.204 / 11.026 / 17.207 |

Global reasons were 3,887 frame, 496 PLC-after-event, six PLC heartbeat and one
terminal publication. Session reasons were 3,887 frame, 496 PLC-after-event,
one PLC heartbeat and one terminal publication. Global had eight publications
with one retry each, all first-attempt `PermissionError`/WinError 5; all 4,390
publications succeeded. Session had no retry. Neither path recorded a slow
atomic event. Combined `STATUS_PUBLICATION` max was 33.432 ms, far below the
historical 476.918 ms spike.

One separate `TOTAL_CONSUMER_PROCESSING` event reached 785.504 ms at frame
3150. Atomic sub-stage maxima do not explain it, queue depth remained zero, and
the next Vision frame also arrived late with host acquisition age 844 ms. It
was a latency spike without queue/rejection/stale impact in this run; its exact
cause is not verified and remains a long-run diagnostic item.

## Decision and backlog

- Q2A hardware acceptance: **PASS** for this 497.557-second live data window.
- Q2B optimization: **NOT REQUIRED FOR CURRENT BASIC ACCEPTANCE**. No runtime
  source change is justified by this evidence.
- Canonical Basic Stability: **PASS** for the bounded test window. This is not a
  permanent long-run reliability claim.
- Launcher PID mismatch remains confirmed: the recorded Vision wrapper PID and
  the interpreter PID printed by Vision differ. Graceful stop worked, while a
  hung-child forced cleanup fallback remains unverified.
- Phase09F broad-test drift remains separate: missing RevD helper attributes
  need repair before relying on the broad suite; focused Q2A suites already
  passed and were not repeated for this documentation-only closeout.
- Current zero epoch/lease readiness is separate from atomic publication and
  must be reconciled against the durable RevD TEST ledger before another PLC
  transaction. Do not resend Sequence 1.

Next step: run the read-only Static Pick coordinate acceptance using a measured
Camera-to-TCP fixture, while PLC write and motion remain disabled. Flying Pick
encoder synchronization follows only after static geometry is accepted.
