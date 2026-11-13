# Web SCADA Demo — Final Post-Hotfix Signoff

Ngày audit: 2026-11-03. Phạm vi audit hoàn toàn read-only; không chạy Launcher, Camera, PLC, Mailbox sender, production dispatch hoặc motion. Không sửa source.

## Kết luận

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Hotfix hardware acceptance | **PARTIAL — POST-HOTFIX HARDWARE NOT VERIFIED** | Hotfix identity v2 đã PASS offline. Workspace không có launcher hardware session mới chứa `blister-vision-process/v2`. |
| START/STOP/RESTART | **NOT VERIFIED POST-HOTFIX** | Không có hai session hardware v2 để đối chiếu. `active.json` vẫn là session lỗi cũ `5e4dec92-...`. |
| Source / ownership | **PASS OFFLINE / PARTIAL HARDWARE** | Exact venv/base redirector, token/session, PID/start time, ancestry, stale/unowned guards và restart tests PASS. Actual post-hotfix hardware topology chưa có artifact. |
| Safety flags | **PASS TRÊN SOURCE VÀ HARDWARE BASELINE TRƯỚC HOTFIX; POST-HOTFIX NOT VERIFIED** | Q4 canonical ghi PLC write false, motion false, auto dispatch false. Không có post-hotfix canonical summary mới. |
| Ready to handoff to PLC AUTO Executor | **NO CHO ACCEPTANCE/AUTO ENABLE** | Có thể gửi interface contract để review; không mở writer/source2/motion. Cần post-hotfix hardware artifact và read-only reconciliation của Mailbox Sequence 1 trước acceptance handoff. |

Operator đã báo lượt chạy thành công, nhưng báo cáo bằng lời không thay thế artifact. Kết luận này chỉ dựa trên file hiện có trong `D:\Blister_AI_System`.

## Artifact inventory và session correlation

### Phiên lỗi trước hotfix

- Launcher session: `5e4dec92-29fc-4a83-899a-bd4bfc715df1`.
- Directory: `.runtime/system_launcher/run-20261103T1153406527111Z-5e4dec92-29fc-4a83-899a-bd4bfc715df1`.
- `vision.process.json` là schema `blister-vision-process/v1`, actual Vision PID `11784`, `sys.executable` đúng `yolo_basler_env\Scripts\pythonw.exe`.
- Wrapper PID `14240` dùng đúng venv executable; coordinator cũ từ chối base process image Python310 và cleanup PID `11784`, wrapper `14240`, backend listener/wrapper.
- `.runtime/system_launcher/active.json` hiện vẫn trỏ session này với status `ERROR` và lý do `VISION_IDENTITY_HANDSHAKE_TIMEOUT` cũ. Vì vậy file active hiện tại không chứng minh lượt chạy mới.

### Artifact sau hotfix tìm thấy

- Mọi `vision.process.json` schema v2 tìm thấy đều nằm dưới `.runtime/launcher-ownership-tests/`; đây là offline fixture/probe, không phải Basler hardware session.
- Ba thư mục `.runtime/system_gui/run-20261103T12463471*Z` mới nhất chỉ có `coordinator.log` dài 0 byte; chúng được tạo trong launcher regression tests và không chứa session ID, PID, START, STOP, Camera, PLC hoặc Web evidence.
- Không có `.runtime/system_launcher/run-*` mới hơn session lỗi `5e4dec92-...`.
- Không có Canonical hardware session mới hơn Q4 session dưới đây; các artifact mới hơn nằm trong `.runtime/canonical_runtime/tests/`.

Do đó các mục sau đều **NOT VERIFIED POST-HOTFIX**: identity v2 hardware PASS, wrapper/actual ancestry hardware, Camera/YOLO/Canonical/Web runtime, PLC freshness, STOP cleanup, empty `active_owned_pids`, và lần START thứ hai.

## Hardware baseline gần nhất có artifact

Đây là bằng chứng trước hotfix ownership v2, không được dùng để tuyên bố post-hotfix PASS:

- Launcher: `00676249-3570-490b-aedb-0af21efd17a4`.
- Canonical runtime: `08adbc43-32bc-4150-aeec-938b4b636a95`.
- Vision session: `a854d0ad-e025-42f1-9564-1124d5b4eacd`.
- Tracking generation: `9274dc60-02d6-4069-a84d-2e5f57da1d6b`.
- Source: `REAL_LIVE`; 1270 frames, 454 observations, 3 Candidates, 451 duplicate observations, 3 QualityResults.
- PLC: 176 polls, 1056/1056 responses, MC end code `0x0000`; last successful read `2026-11-03T11:05:38.281732Z`.
- D400–D401: signed32 current Axis4 diagnostic; latest shown raw `7386215`. Đây không phải encoder-at-capture hoặc belt mm/count đã nghiệm thu.
- Canonical queue: capacity 8, max depth 7, overflow 0; terminal `STOPPED`, error null.
- Gateway: `HOLDING_INVALID_CANDIDATES`, source2 `BLOCKED`, writer inactive, dispatch false.
- Safety: `plc_write_performed=false`, `motion_command_created=false`, `auto_dispatch_enabled=false`.
- Calibration `9b9d6c46-b2a3-426b-b618-c633b9e94244` vẫn UNVALIDATED; BOARD chỉ provisional, MACHINE/TCP và encoder-at-capture chưa hợp lệ.

Q2 Basic Stability, Q3 Pick Target, Q4 Conveyor Shadow và Milestone 2 Motion Job shadow vẫn có offline/prior-hardware evidence như tài liệu phase. Hotfix chỉ sửa launcher identity modules. Không có post-hotfix hardware artifact để chứng minh các subsystem này cùng chạy trong lượt operator vừa báo; trạng thái đó là **NOT VERIFIED**, không phải regression đã phát hiện.

## Mailbox V2 Sequence 1

Durable evidence được đọc nguyên trạng, không replay hoặc sửa ledger:

- Ledger: `.runtime/mailbox_v2_test/one_real_transaction_ledger.jsonl`.
- Test identity: `REVD-PLC-LIVE-20261102T102326Z`, source `SIMULATED_TEST`, sequence `1`.
- Terminal ledger state: `UNCERTAIN_PLC_EPOCH_CHANGED` sau 3 write datagrams.
- Web status: `ack_valid=false`, ACK `UNKNOWN`, `automatic_resend=false`, `job_done=UNKNOWN`, `motion_done=UNKNOWN`, reason `STOP — RECONCILIATION REQUIRED`.
- Q4 later read thấy epoch/lease và ACK all zero, mapped thành `NOT_READY_ZERO_EPOCH_LEASE` và `ALL_ZERO_UNVERIFIED`.

Sequence 1 không được phát lại. Operator statement về Physical PASS chưa đủ để đổi durable terminal state; PLC specialist cần cung cấp read-only ACK/epoch/lease evidence correlated đúng test ID/sequence/CRC để reconcile.

## Open issues

1. Thiếu complete post-hotfix `START → >=60 s → STOP → START → >=60 s → STOP` artifacts có identity v2.
2. `active.json` chưa được một session mới cập nhật; nó vẫn giữ lỗi cũ.
3. Forced hung-child cleanup trên camera hardware chưa có evidence; graceful ownership path mới chỉ PASS offline.
4. Mailbox Sequence 1 durable ledger vẫn `UNCERTAIN_PLC_EPOCH_CHANGED`; cấm resend.
5. Recipe chưa APPROVED; calibration UNVALIDATED; BOARD→MACHINE/TCP, tool/TCP, encoder latch/timebase/belt scale chưa nghiệm thu.
6. PLC AUTO Executor contract/device map và receipt/EXECUTING/DONE correlation chưa được specialist bàn giao/accept.

## Git baseline staging list

Không dùng `git add -A`. Review và stage từng nhóm sau khi operator cung cấp post-hotfix artifacts và maintainer xác nhận phạm vi.

### Source — launcher và lifecycle

- `RUN_BLISTER_SYSTEM.py`
- `START_BLISTER_SYSTEM.ps1`
- `run_vision.py`
- `scripts/start_scada_backend.ps1`
- `scripts/launcher_process_ownership.ps1`
- `core/launcher_identity.py`
- `core/atomic_status.py`

### Source — Vision, Canonical và contracts

- `vision/standalone.py`
- `vision/standalone_session.py`
- `vision/canonical_runtime.py`
- `vision/job_observation.py`
- `vision/tracking.py`
- `vision/detection_roi.py`
- `vision/quality_decision.py`
- `vision/product_recipe.py`
- `vision/pick_target.py`
- `vision/conveyor_tracking.py`
- `vision/encoder_sync.py`
- `vision/config/detection_roi_v1.json`
- `vision/config/product_recipes/blister_live_2x5_draft_20261029.json`

### Source — Gateway, PLC read-only và Web SCADA

- `gateway/job_candidates.py`
- `gateway/job_gateway.py`
- `gateway/terminal_journal.py`
- `gateway/motion_job.py`
- `gateway/plc/mc_udp.py`
- `gateway/plc/axis4_encoder.py`
- `gateway/plc/result_mailbox.py`
- `backend/main.py`
- `backend/integration_status.py`
- `backend/vision_preview.py`
- `backend/mailbox_test_status.py`
- `dashboard/index.html`
- `dashboard/dashboard.js`
- `dashboard/style.css`

`gateway/main.py`, FakePLC, `gateway/plc/result_mailbox_sim.py` và phase test fixtures không thuộc REAL launcher runtime; chỉ stage nếu checkpoint test tooling được review riêng.

### Tests

- `tests/test_launcher_process_ownership.py`
- `tests/test_system_launcher.py`
- `tests/test_python_system_launcher.py`
- `tests/test_vision_standalone.py`
- `tests/test_atomic_status.py`
- `tests/test_canonical_runtime.py`
- `tests/test_job_observation.py`
- `tests/test_job_candidates.py`
- `tests/test_job_gateway.py`
- `tests/test_quality_decision.py`
- `tests/test_pick_target.py`
- `tests/test_conveyor_tracking.py`
- `tests/test_encoder_sync.py`
- `tests/test_motion_job.py`
- `tests/test_phase09e_observability.py`
- `tests/test_phase09f_mailbox_v2_test.py`
- `tests/test_result_mailbox.py`
- `tests/test_vision_preview.py`
- `tests/dashboard.test.cjs`

### Documentation

- `PROJECT_CONTEXT.md`
- `Documentation/FIX_PROGRESS.md`
- `Documentation/FINAL_DEMO_RUNTIME_MANIFEST.md`
- `Documentation/FINAL_DEMO_START_STOP.md`
- `Documentation/PHASE_Q2_CANONICAL_STABILITY_CLOSEOUT.md`
- `Documentation/WEB_SCADA_Q3_PICK_COORDINATE_FOUNDATION.md`
- `Documentation/PHASE_Q3B_PHYSICAL_CALIBRATION_RECOVERY.md`
- `Documentation/WEB_SCADA_Q4_CONVEYOR_TRACKING.md`
- `Documentation/WEB_SCADA_FINAL_DEMO_ACCEPTANCE.md`
- `Documentation/MILESTONE2_INTEGRATION_CONTRACT.md`
- `Documentation/WEB_SCADA_DEMO_FINAL_SIGNOFF.md`

### Runtime và durable hardware evidence — giữ/backup, không stage Git

- Post-hotfix launcher session cần có: `.runtime/system_launcher/run-*/`, matching `.runtime/system_gui/run-*/coordinator.log`, và terminal `.runtime/system_launcher/active.json`.
- Matching Canonical: `.runtime/canonical_runtime/sessions/run-*/integration_summary.json`, `latest_status.json`, `timing_diagnostics.json`, `status_history.jsonl`, `plc_reads.jsonl`, `gateway_lifecycle.jsonl`, `motion_jobs.jsonl` và `motion_lifecycle.jsonl` nếu có.
- Matching Vision: `.runtime/vision_standalone/sessions/run-*/` cùng frame/session summary và object ledger.
- Durable Mailbox: toàn bộ `.runtime/mailbox_v2_test/`, đặc biệt `one_real_transaction_ledger.jsonl`, `active_status.json` và approval records.
- PLC handoff/acceptance packages, GX/PDF/Cross Reference và hardware screenshots/logs phải lưu trong evidence backup có hash; không đưa `.gxw`, credentials, `.env`, model weights, `venv/`, database hoặc toàn bộ `.runtime/**` vào source checkpoint.

SHA-256 của các evidence chính tại thời điểm audit:

| Artifact | SHA-256 |
|---|---|
| Q4 `integration_summary.json` | `EC51BD2C70A2BCCBC80D05B85D5C87E79838EB41E815E13F93C4CD7806CAC51C` |
| Q4 `plc_reads.jsonl` | `F4805B9AEDD42FF86EF01FF330509D88FDD555A2BD33EE6799D643816CD7C7E6` |
| Q4 coordinator log | `E672DE5726D0C61BE020AD724AA39A502AE5EBE5822980C6DE350234354027E1` |
| Mailbox `one_real_transaction_ledger.jsonl` | `9F61A8C9A2A2763497F6E953FB43F2932DF7F27F0BDD951113D2F94BD5BB0D02` |
| Mailbox `active_status.json` | `AAA4D4A37AF2E7F181624F9539CF29E257DC5691293FB0DF8CC080FF64FC58F9` |

## Điều kiện để đổi signoff thành PASS

Một post-hotfix hardware capture phải cung cấp cùng session correlation và chứng minh:

1. `vision.process.json` schema v2, approved venv launch/prefix, expected base redirector, token/session, wrapper/actual PID và ancestry hợp lệ.
2. Basler STREAMING, YOLO/frame progress, Canonical RUNNING, Web status và PLC MC reads fresh trong ít nhất 60 giây.
3. Queue overflow 0, no root error/unexpected exit; Q3/Q4/Milestone 2 vẫn fail-closed đúng contract.
4. PLC write, motion và production dispatch luôn false.
5. STOP ghi terminal state, release Camera, `active_owned_pids=[]`; START thứ hai tạo session/token/PID mới và cũng STOP sạch.

Sau khi đủ năm điều kiện, chỉ cập nhật signoff từ artifact; vẫn không tự mở source2, writer hoặc Motion.
