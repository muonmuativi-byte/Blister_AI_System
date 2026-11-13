# Phase 09D — Real PC ↔ PLC MC READ acceptance

Date: 2026-10-29. Result: **REAL PC → PLC MC READ PASS; machine motion inhibited**.

## Evidence and safety boundary

- Phase30 SHA256 values match `REVIEW_READ_FIRST.md` for GXW, Ladder PDF and Cross Reference.
- Actual endpoint: Mitsubishi Q04UDEH `192.168.0.10`, MC Protocol 3E Binary UDP port `5040`.
- The run used the existing `gateway/plc/mc_udp.py` reader. Five fixed `0401/0000` requests were sent; no retry, polling, arbitrary device argument, write frame, sender, candidate, camera, or motion request exists in the Phase09D command.
- Local record: `.runtime/phase09d_readonly_acceptance/run-20261029T132342541618Z/result.json`.
- `write_performed=false`; `motion_command_created=false`.

The initial network precheck happened while the Ethernet link was changing state and briefly reported it disconnected. At the accepted read and immediate post-check, `Ethernet 2` was Up at 1 Gbps with `192.168.0.20/24`, direct route `192.168.0.0/24`, and ARP `192.168.0.10 → 08-00-70-b2-34-d7`. The acceptance is based on validated MC response frames from the exact source endpoint, not on ping or ARP alone.

## Actual bounded reads

Run began `2026-10-29T13:23:42.541618Z` (`20:23:42.541618 +07:00`). All five replies had sender `192.168.0.10:5040`, subheader `D000`, matching route, valid payload length and MC end code `0x0000`.

| Meaning | Device | Actual words | MC end code | RTT ms | Result |
|---|---:|---|---:|---:|---|
| AUTO state | D200 | `[0]` | `0x0000` | 3.3439 | VALID_READ_RESPONSE |
| Motion handshake state | D270 | `[0]` | `0x0000` | 1.2137 | VALID_READ_RESPONSE |
| Mailbox ACK | D1100–D1115 | 16 × `0` | `0x0000` | 1.4866 | VALID_READ_RESPONSE |
| Epoch/lease | D1480–D1483 | 4 × `0` | `0x0000` | 0.9857 | VALID_READ_RESPONSE |
| Bridge sequence/counter | D3080–D3082 | `[0,0,0]` | `0x0000` | 1.1129 | VALID_READ_RESPONSE |

RTT summary: min `0.9857 ms`, median `1.2137 ms`, mean `1.62856 ms`, max `3.3439 ms`. There were zero timeout, socket, sender, parse or PLC end-code errors.

Zero is only the value observed at this timestamp. It does not prove an idle/safe machine, the downloaded program revision, freshness, READY, Mailbox acceptance, staging, or completion.

## Phase30 Ladder and Phase09C comparison

The Phase30 Ladder confirms Direct AUTO state logic around D200/D210/D220 and motion-handshake logic around D270. Pages 167–169 copy the validated snapshot into D3000, shadow the mailbox sequence at D3080/D3081, increment D3082, validate the secondary buffer, and end at M838–M841. Cross Reference shows D210 is read by AUTO staging and M510/M540 form its trigger edge.

This agrees with the Phase09C contract on these boundaries:

| Contract item | Phase30 evidence / read result | Acceptance meaning |
|---|---|---|
| ACK D1100–D1115 is receipt-only | Current read is all zero | No receipt is present; no DONE inference |
| D3080/D3081 is mailbox sequence uint32 | Phase30 uses `DMOV D1332 D3080`; current value 0 | It is not Job ID/Object UID/DONE |
| D3082 is a diagnostic event counter | Phase30 uses `INC D3082`; current value 0 | It is not queue depth or completion |
| Validated snapshot is not an execution queue | One snapshot/copy path is shown | Backpressure/consume ownership remains unspecified |
| AUTO staging requires an explicit bridge | No rung from M838–M841/D3100 to D210–D213/M510/M540 was found | Mailbox receipt must not be described as AUTO staged |
| PC lifecycle stops at receipt ACK | No identity-bound STAGED/ACTIVE/DONE/FAILED channel exists | Physical lifecycle remains UNKNOWN |

No evidence was found that the actual CPU currently runs this exact Phase30 build. That requires GX Works2 online compare/readback; the successful MC read only proves the endpoint and addressed memory are readable.

## Ownership check

At the post-read process check, no Python gateway sender or Basler/Vision camera process was active, so there was no competing owner. The existing source enforces one active writer through `MailboxWriterOwner` and one camera owner through `.runtime/vision_standalone/owner.lock`. Lock files left on disk are not active ownership; the locks are OS-released. The Phase09D reader is independent and did not acquire or start either owner.

## Required PLC work before any TEST WRITE

1. Perform GX Works2 online compare to prove the running CPU program/parameters match the hashed Phase30 package.
2. Add or prove an owned consume/overwrite handshake or bounded execution FIFO between the validated snapshot and AUTO staging.
3. Add the reviewed mapping from validated data to owned staging; do not bridge directly by letting the PC write D210–D213/M510/M540.
4. Define reset/rearm ownership for latched M820/M831/M841 and confirm whether M812 exists and is diagnostic-only.
5. Provide identity-bound `STAGED/ACTIVE/DONE/FAILED/EXPIRED`, READY/BUSY/full feedback; keep ACK separate from Job/Motion DONE.
6. Run an isolated source1 `SIMULATED_TEST` write acceptance with servo/conveyor inhibited. Source2 REAL_LIVE remains rejected until its versioned protocol and PLC validation are approved.

## Operator rerun

Open **PowerShell**, run from `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B -m scripts.phase09d_readonly_acceptance --live-read --confirm-phase09d-read-only --timeout-seconds 1
```

Expected terminal result: JSON containing `"status": "PASS"`, `"valid_responses": 5`, and `"write_performed": false`; process exit code 0. Register values may legitimately change. PASS requires all five responses from `192.168.0.10:5040` with end code `0x0000`. Any timeout, wrong sender, parse error, nonzero end code, fewer than five valid responses, or nonzero exit is FAIL; keep the generated `.runtime/phase09d_readonly_acceptance/run-*` folder for review.

## Source and validation

- Added `scripts/phase09d_readonly_acceptance.py`.
- Added `tests/test_phase09d_readonly_acceptance.py`.
- Safety/unit checks cover default DRY_RUN, exact range allowlist, command bytes `0401/0000`, separate LIVE confirmation, exactly five calls and durable failure logs.
- Targeted regression: **91/91 project tests PASS** across Phase09D, existing MC reader/probe, old communication diagnostic, Mailbox V2, Phase09C Gateway and PLC preflight; **22/22 official Phase09A/bridge handoff tests PASS**. Total relevant: **113 PASS, 0 FAIL**.
- A broad discovery attempt with the system Python was discarded as a validation result because that interpreter lacks project packages including OpenCV/NumPy/FastAPI/psycopg2. The relevant suite was rerun with `venv\Scripts\python.exe` as reported above.
- No GXW, Ladder, PLC parameters, Vision model/calibration/tracker, Mailbox V2 codec, database, or live PLC memory was modified.
