# V1.6 — FAST REAL communication: operator plan, 2026-10-24

> Cập nhật 2026-10-26: **A = REAL MC READ PASS theo operator; không chạy lại bài đọc dưới đây.** D400/401=[36173,5], ba vùng còn lại đều 0. B vẫn BLOCKED do thiếu evidence scratch. Đã nhận GXW24/10, PDF157 trang và CSV map trong PLC_HANDOFF; vẫn thiếu Device List/Cross Reference cho scratch, HMI và module Auto Refresh. Xem [bàn giao V1.6.3](V1_6_3_REAL_MC_WRITE_READBACK_PREPARATION.md). Các bước “next operator runs A” bên dưới chỉ là lịch sử 24/10.

Operator reports new24Oct GXW downloaded/monitoring/manualservo working. This is OPERATOR_REPORTED, not independently checked here. No hardware connection in this task.

## A — MC READ PLC REAL: READY FOR OPERATOR TEST

Reuse MitsubishiMCUDPReader, adding raw block config without fictitious scale/expected values. Exact request sequence D400 count2, D1100 count16, D1400 count4, D1480 count4. UDP192.168.0.10:5040 Binary3E0401/0000. One request per range,0.5s timeout,0.5s between requests, stop on first error, no retry. Each request uses the existing socket lifecycle; no second client or write transport.

Operator confirms active endpoint matches and machine is in its approved safe stationary condition. Do not start conveyor/servo just for communication; do not force M304/M301/M26/M200. Run in Windows PowerShell:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.plc_communication_check --live-read --confirm-read-only
```

This command is supplied for operator only; Codex ran only the same command WITHOUT both flags (DRY_RUN).

Logs: `.runtime/plc_communication_check/run-*/result.json` and reads.jsonl, with request/rawresponse/endcode/raw unsigned words/request start-end/perf_counter_ns RTT. Host timestamp is not PLC sampling time. Ctrl+C closes the current socket; completed rows remain JSONL, a final result.json may be absent after interruption. No automatic motor stop exists in this utility.

A PASS: four valid responses endcode0000, exact2/16/4/4 words, compare with GX Device Monitor same ranges and hexadecimal/unsigned display. A zero word is valid data, not a network failure; allzeroACK does not mean fullmailbox ready. D400signed32 = low+65536high, subtract2^32 when bit31set; scale0.0001 only per confirmed encoder config. Do not infer semantics/scaling of D1400/D1480. No multi-block atomicity or freshness claim. FAIL: timeout, abnormal endcode, malformed length/sender, mismatch requiring investigation; retain rawbytes, do not write to fix it.

## B — MC WRITE/READBACK SCRATCH REAL: SCRATCH_NOT_APPROVED

Inspected PLC_HANDOFF and known `D:/KhoaHocDoAn/Main!!!/GxWork2` directory: only old22Oct handoff GXW, no identifiable24Oct GXW/PDF/CSV package. No full crossreference/GOT/AutoRefresh for new project; cannot prove one unused scratch. Do not nominate a numeric address, especially mailbox/staging/cache/CRC or motion registers.

Offline command (already executed):

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.plc_communication_check --scratch-plan
```

Outputs empty write_allowlist, approved_device=null, mc_1401_frame=null. Building an addressed1401 is intentionally BLOCKED until allocation proven; no fake scratch address or LIVE WRITE option. Existing `build_mailbox_frame` remains the reusable pure1401codec for later approved singleword plan; no schema change.

Required evidence: newGXW+fullIL/PDF, DeviceUse/CrossReference including block/index/indirect/FB/tasks, AutoRefresh/initial/latch maps, GOT/SoftGOT/macros and reserved mailbox/staging/cache/CRC ranges. PLC programmer must reserve exactly one scratch and prove no other writer/functional reader, then operator separately approves that exact address, testvalue, revision and restoration plan.

Future sequence: exclusive approvedscratch →0401originalword →durably logoriginal →1401one testword(singletonallowlist) →0401exactreadback →1401restoreoriginal →0401verifyrestore. Choose testvalue different from original only after read. B PASS requires both readback and rollback; MC endcodealone insufficient. Timeout after write means UNKNOWN, not “notwritten”; lost network may prevent rollback. Stop newtransactions, retain original/log and require operator reconciliation rather than blindwrite/retry. This is design only, not implemented LIVE rollback or guaranteed restoration.

## C — FULL MAILBOX COMMIT→VALIDATE→ACK REAL: BLOCKED

Keep blocked for ACK OFF, epoch/lease, READY/cache, fullvalidation/CRC/ownership/isolation and compile/GXsimulation evidence. Their current GXW implementation is UNVERIFIED. A or B PASS never implies C PASS. No D1063write, Mforcing, motion, Visionchange or parameterchange.

## Checks / changes

89focusedtests PASS:5new block/CLIoffline/errorretention guards +32MC +31mailbox +21Axis4. Existing scalar MC diagnostics unchanged; only newrawblock path uses existingresponsecodec. DRY_RUN previews4readframes; scratchplan blocked. Source: gateway/plc/mc_udp.py minimalextension, scripts/plc_communication_check.py, tests/test_plc_communication_check.py. Context/progress updated; no commit/tag/push.

Next single action: operator runs A and sends runfolder; supply24Octexports for B audit separately. No need to finish fullmailbox to prove A.
