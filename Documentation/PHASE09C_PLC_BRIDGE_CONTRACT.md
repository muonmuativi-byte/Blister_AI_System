# Phase09C - Mailbox to PhaseMAIN bridge contract for PLC review

Date: 2026-10-29. Status: **contract review only**. Codex did not edit GXW/Ladder, connect to PLC, or run GX Simulator2.

## Evidence boundary

The newest PLC facts supplied by the operator are:

- Project name `pr_29_PhaseMAIN.gxw`.
- Class 1 OK no longer requests pick; classes 2-4 are NG.
- `M306 OR M812 -> PLS M810`.
- `BMOV D1328 D3000 K64`.
- `DMOV D1332 D3080`.
- `INC D3082`.
- `D3000..D3063` is an intermediate snapshot; validated receipt to AUTO staging remains incomplete; M812 is diagnostic only.

`pr_29_PhaseMAIN.gxw` and a matching PDF/Xref were **not found anywhere under `D:\Blister_AI_System`** during this task. These facts therefore remain operator/PLC-specialist handoff claims, not independently verified Ladder evidence. The last locally verified PDF remains `PLC_PHASE12_HANDOFF/PHASE12_INTEGRATION_INPUT_2026-10-29/pr_29_Phase12.pdf`.

## Exact offset mapping

The validated snapshot `D1328..D1391` mirrors Mailbox TX `D1000..D1063`. The new `BMOV` preserves every offset by adding 1672 from D1328 to D3000, or 2000 from original TX.

| Mailbox V2 | Validated | Intermediate | Meaning |
|---|---|---|---|
| D1000/D1001 | D1328/D1329 | D3000/D3001 | Magic 0xB116 / protocol 2 |
| D1002/D1003 | D1330/D1331 | D3002/D3003 | TEST mode / source1 SIMULATED_TEST; source2 still blocked |
| D1004/D1005 | **D1332/D1333** | D3004/D3005 | Mailbox transaction sequence uint32 LOW/HIGH |
| D1006/D1007 | D1334/D1335 | D3006/D3007 | PLC epoch uint32 |
| D1008/D1009 | D1336/D1337 | D3008/D3009 | Lease uint32 |
| D1010..D1013 | D1338..D1341 | D3010..D3013 | Quality/validity/reason/encoder validity |
| D1016..D1023 | D1344..D1351 | D3016..D3023 | Vision session UUID128 |
| D1024..D1031 | D1352..D1359 | D3024..D3031 | Tracking generation UUID128 |
| D1032..D1039 | D1360..D1367 | D3032..D3039 | Object UID128 |
| D1040..D1043 | D1368..D1371 | D3040..D3043 | Host handoff ns, not capture timestamp |
| D1044/D1045 | D1372/D1373 | D3044/D3045 | Sequence copy |
| D1046..D1060 | D1374..D1388 | D3046..D3060 | Counts, validity, board/machine data, status, reserved |
| D1061/D1062 | D1389/D1390 | D3061/D3062 | Payload CRC32 |
| D1063 | D1391 | D3063 | Commit token |

Therefore `DMOV D1332 D3080` copies **mailbox sequence uint32** into D3080/D3081. It is not Object UID, Candidate ID, Direct Demo Job ID, epoch, or accepted-count. `INC D3082` is a separate 16-bit counter unless the new GXW proves another type/instruction convention. Wrap, reset, retention and comparison policy are not yet specified.

Identity must remain `(epoch32, sequence32, TX CRC32, session UUID, generation UUID, Object UID)`. Candidate Job ID is a PC UUID and is not currently on the V2 wire. A future local 16-bit AUTO handle requires a collision/reuse registry; it must not be `sequence LOW`, Object UID LOW, or a truncated Candidate ID.

## Ownership and handshake still required

| Item | Required contract | Current evidence |
|---|---|---|
| D1328..D1391 | PLC validated snapshot; read only after validation | Existing Phase12 PDF supports M306 validated receipt path |
| D3000..D3063 | PLC bridge writes immutable copy; AUTO consumer reads | New handoff says BMOV, but no matching GXW/PDF/Xref in project |
| D3080/D3081 | PLC bridge sequence shadow | Exact type is uint32 from D1332/D1333 |
| D3082 | Diagnostic/bridge event counter with documented width/reset | Only `INC D3082` claim exists |
| M810 | One-scan snapshot event | Trigger claim exists; no consume/overwrite handshake |
| M812 | Diagnostic injection only | Must be disabled/gated in production and tagged DIAGNOSTIC, never proof of validated receipt |

One 64-word intermediate buffer is not a queue. A second M810 can overwrite D3000 before AUTO consumes the first record. PLC specialist must add or prove one of these patterns:

1. `BR_SLOT_EMPTY -> copy -> BR_SLOT_FULL`, consumer copies to its own immutable active/queue slot, then asserts `BR_CONSUMED`; producer cannot overwrite while full; or
2. An allocated multi-slot execution FIFO with head/tail/full and full identity per slot.

`D3082` alone cannot prove safe consumption. Snapshot release must happen only after the consumer has copied and validated identity/CRC into an owned slot. Receipt-cache capacity four and execution queue capacity remain independent.

The production edge must be from validated M306. If M812 shares the OR rung, production mode must enforce `M812=OFF` and record source `DIAGNOSTIC` when used in isolated GX testing. A diagnostic copy must never increment production accepted/enqueued counters or create AUTO work.

## Required state feedback to PC

V2 ACK D1100..D1115 proves receipt only. The PC Gateway now stops at `MAILBOX_ACKED` and deliberately keeps these values UNKNOWN:

- `PLC_JOB_ACTIVE`
- `MOTION_DONE`
- `JOB_DONE`

The PLC bridge contract must expose a stable, CRC/sequence/identity-bound status channel for at least `STAGED`, `ACTIVE`, `DONE`, `FAILED`, `EXPIRED/CANCELLED`, plus error and full/busy/not-ready. Reusing ACK status1 or D3082 for those meanings is not sufficient. A status must bind epoch, sequence, payload CRC and Object UID; PC must read a stable snapshot and reconcile after reconnect.

Class routing rules:

- Class 1 OK: no M640/pick request. `JOB_DONE` needs an approved passage sensor/event tied to the active identity. Dispatch alone is not DONE.
- Classes 2-4 NG: no motion without quality-valid decision, accepted MACHINE/TCP target, encoder-at-capture and synchronization, current freshness, axis/safety readiness and identity-bound completion feedback.
- Class 0/invalid: quarantine/reject; no AUTO staging.
- TEST source1: isolated simulator only. No QD75/servo output.

Reset/timeout rules:

- Network retry may reconcile the same epoch+sequence+CRC. It must not allocate a new identity while the old outcome is unknown.
- PLC epoch rotation while a transaction is SENT/unknown produces FAILED/UNKNOWN requiring operator/system reconciliation. No automatic motion replay.
- Queue timeout produces EXPIRED, never MOTION_DONE/JOB_DONE.
- PLC BUSY, NOT_READY and execution-queue full preserve PC pending work with explicit backpressure; they must not overwrite active/staged data.

## PLC specialist acceptance package requested

Provide the exact `pr_29_PhaseMAIN.gxw`, matching PDF, build/check result, Cross Reference for M306/M810/M812/D1328..D1391/D3000..D3063/D3080..D3082 and all staging/status devices, plus Device Memory/HMI/Auto Refresh ownership.

GX Simulator2 trace should cover validated M306 versus diagnostic M812; two receipts before consume; cache/full and execution/full separately; duplicate same payload; sequence conflict; identity duplicate; BUSY/NOT_READY; reset/epoch rotation; class1 passage without pick; classes2-4 invalid geometry/timing with no motion; matching completion; timeout and reconnect. Report GX Simulator2 and PLC hardware separately.

Until that package exists, source2, AUTO staging and physical motion remain locked.
