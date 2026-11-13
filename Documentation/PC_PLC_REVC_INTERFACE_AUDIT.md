# Canonical Runtime Integration + PLC Revision C Contract Audit

Ngày kiểm chứng: 2026-10-30. Phạm vi là phần mềm offline/mock. Không có PLC write, camera hardware start, motion command, GXW edit hoặc production recipe approval.

## Kết luận

`run_vision.py` vẫn là entrypoint Vision chính và chỉ có một camera owner. `VisionSession` hiện phát mỗi snapshot đã lưu theo đúng thứ tự sang một worker tích hợp có queue giới hạn:

```text
run_vision.py
  -> vision.standalone.main / owner.lock
  -> VisionSession
     -> YOLO26 -> MultiObjectTracker -> ObjectLedger
     -> frames.jsonl (durable source evidence)
     -> CanonicalRuntime queue (8, reject newest + ERROR on overflow)
        -> VisionObservation
        -> QualityDecisionEngine (PROPOSED recipe, diagnostic only)
        -> JobCandidateAdapter (one Candidate per Object UID)
        -> BlockedVisionGateway + hash-chain LifecycleLedger
        -> atomic Web SCADA status file
```

PLC RevC diagnostics và terminal journal chỉ được triển khai dưới dạng mock/local store. Không có địa chỉ journal, MC writer hoặc ACK writer mới. Physical AUTO tiếp tục bị khóa.

## 1. Source audit `run_vision.py`

`run_vision.py` là launcher 6 dòng gọi `vision.standalone.main`. Camera lifecycle thực nằm trong `VisionSession`:

- `vision.standalone.single_owner(.runtime/vision_standalone/owner.lock)` giữ singleton ở cấp process.
- Operator phải bấm Start. `BASLER LIVE` còn yêu cầu checkbox xác nhận camera/setup.
- `live_frames()` mở đúng Basler serial, dùng `GrabStrategy_LatestImageOnly`, kiểm camera settings và luôn StopGrabbing/Close trong `finally`.
- `VisionSession._run()` tải model một lần, chạy YOLO `model.predict`, `MultiObjectTracker`, parent/pocket association, ROI, `ObjectLedger`, rồi ghi `frames.jsonl` và `object-events.jsonl`.
- Object UID thuộc `(vision_session_id, tracking_generation, track_id)` và được kiểm lại trong `VisionObservationAdapter`.
- GUI lấy một latest-preview slot bằng `take_latest()`. Slot này có thể bỏ frame để giữ UI nhẹ nên không còn được dùng làm nguồn Candidate.

Trước thay đổi này, Quality/Candidate/Gateway chỉ được nối trong CLI Phase09B/09C và `scripts/phase09e_observability.py`. Script Phase09E tự tạo một `VisionSession` và giữ cùng camera lock; nó được giữ lại làm công cụ diagnostic/operator acceptance, không phải production pipeline thứ hai.

## 2. Runtime tích hợp

Điểm phát mới nằm ngay sau khi snapshot đã được ghi vào `frames.jsonl`. `VisionSession` gọi `snapshot_sink.submit(snap)`; thao tác này chỉ `put_nowait`, không chờ PLC, HTTP, database hoặc filesystem của Gateway.

`CanonicalRuntime` có các luật:

- Queue capacity mặc định 8; overflow từ chối snapshot mới, tăng counter và đặt runtime `ERROR`. Không xóa snapshot cũ và không im lặng mất identity.
- Một worker duy nhất chạy Observation, Quality, Candidate và ledger theo thứ tự snapshot.
- `JobCandidateAdapter` trả observation events đã chuẩn hóa để Quality dùng cùng evidence; Candidate vẫn dedup theo Object UID và không dùng frame ID làm Job ID.
- Recipe draft được load bằng `usage=diagnostic`; kết quả official luôn `UNKNOWN`, `quality_valid=false` dù diagnostic có thể đề xuất nhãn.
- `BlockedVisionGateway` không có Sender/MailboxWriter. Candidate REAL chỉ được lưu vào hash-chain ledger, queue depth luôn 0.
- Khi session kết thúc, QualityResult được finalize đúng một lần và gắn vào Candidate tương ứng. MACHINE/TCP, encoder sync và source2 vẫn khóa motion.
- Web backend ưu tiên `.runtime/canonical_runtime/active_status.json`; file được replace atomically và freshness gate 3 giây vẫn áp dụng. Snapshot cũ Phase09E chỉ là fallback tương thích.
- Restart tạo `vision_session_id` mới. Ledger cũ được giữ ở session directory; runtime không tự replay Candidate thành motion.

## 3. RevC evidence

`07_SHA256_MANIFEST.csv` có 19 dòng và 19/19 file khớp size/SHA-256. Source ZIP chạy lại 15/15 Python model tests PASS.

Handoff xác nhận:

- GX-export có 1,471/1,471 opcode/operand/order khớp Candidate; step END là 3448 so với Candidate 3445.
- PDF Ladder 174 trang; Cross Reference 70 trang.
- Ladder trang 159–160 ghi D3461/D3463/D3465 và BMOV active identity D3472.
- Ladder trang 165–166 ghi BMOV D3100→D3540, M867 và MOV D3185→D3198.
- Cross Reference trang 55–56 và 62–63 xác nhận các references trên; D1470/D3184 xuất hiện ở queue/retirement logic.
- GXW RevC binary, native Check Program log, CPU/latch parameters, GOT/HMI/external writer list và GX Simulator2 trace chưa có.

Vì vậy D3461..D3466, D3472..D3535, D3540..D3603, D1470 và D3184 vẫn là provisional diagnostic. D3465, M867, D3198 và latest terminal snapshot không được nâng thành Job DONE.

## 4. PLC interface compatibility

| Contract | PC implementation | RevC status | Quyết định |
|---|---|---|---|
| U16/U32 low word first | `put32/get32` trong `result_mailbox.py` | Khớp handoff | Giữ nguyên |
| Mailbox TX 64 words / CRC / commit last | Existing V2 codec/writer | Legacy contract; source1 TEST only | Không nối REAL Vision |
| ACK identity/status/CRC | Existing Sender đọc hai stable snapshots | ACK khác execution/DONE | Giữ tách biệt |
| FULL=7 | Gateway giữ pending record và retry cùng identity | Cần GX Simulator2 trace | Offline behavior đã test |
| D3461..D3603 | `revc_diagnostics.py` mock decoder | Non-atomic, overwriteable | Chỉ hiển thị diagnostic |
| Terminal journal | `terminal_journal.py` SQLite mock consumer | PLC address chưa cấp | Không hardcode D/M, không ACK PLC |

`DurableTerminalConsumer` kiểm protocol version, generation/sequence, event kind, hai lần commit, full 64-word identity, Mailbox CRC và repeated sequence. Nó lưu event và PC durable ACK trong một SQLite transaction, nhận duplicate idempotently, chặn gap và khôi phục ACK sau restart. Đây là model PC-side để joint review; chưa phải live PLC consumer.

## 5. Offline integration result

Nguồn: session Basler thật đã lưu `run-20261029T055358685286Z`.

| Chỉ số | Kết quả |
|---|---:|
| Frames | 307 |
| Current confirmed observations | 305 |
| Object UID | `2885404e-5836-5543-a0a5-6941908293f3` |
| Job Candidates | 1 |
| Same-UID duplicate observations | 304 |
| Quality official | UNKNOWN / invalid |
| Diagnostic proposal | OK, confidence 0.9645299911, production release false |
| Gateway queue | 0 |
| Runtime overflow | 0 |
| PLC | MOCK_ONLY |
| PLC write / motion | false / false |

Artifact: `.runtime/canonical_runtime/offline-acceptance-20261030`.

Test results:

- 112/112 Gateway, Quality, Candidate, Mailbox V2, MC adapter, Phase09D/E và runtime/RevC tests PASS.
- 46/46 VisionSession, V1.5.3 và tracker tests PASS bằng môi trường Basler/YOLO hiện có.
- 95/95 Web SCADA JavaScript tests PASS.
- 15/15 RevC handoff reference-model tests PASS.
- GX Simulator2: NOT_RUN. PLC hardware new RevC ranges: NOT_READ. Combined camera hardware + Web + PLC: PENDING operator.

## 6. Các field/device cần PLC phê duyệt

1. Original saved GXW RevC cùng native compile/check warnings log.
2. CPU/device/latch parameter export và bằng chứng retentivity.
3. GOT/HMI/network/external MC writer lists và sole-writer ownership.
4. Journal capacity, numeric devices, producer/consumer indices, generation, sequence, publish commit và PC ACK devices.
5. GX Simulator2 GS01..GS16, gồm FULL same-identity retry, 5/10 jobs, reset và power-cycle recovery.
6. Hardware motion feedback/safety acceptance riêng. Không dùng M699/M670/M671/M898 thay QD75 physical evidence.

## 7. Lệnh khởi động

Source trong đợt này:

- Mới: `vision/canonical_runtime.py`, `gateway/plc/revc_diagnostics.py`, `gateway/terminal_journal.py`.
- Sửa: `vision/standalone.py`, `vision/standalone_session.py`, `gateway/job_candidates.py`, `gateway/job_gateway.py`, `backend/integration_status.py`, `dashboard/index.html`, `dashboard/dashboard.js`.
- Test mới/sửa: `tests/test_canonical_runtime.py`, `tests/test_revc_contract.py`, `tests/dashboard.test.cjs`.
- Bàn giao: file audit này, `PROJECT_CONTEXT.md`, `Documentation/FIX_PROGRESS.md`.

`git diff --check` PASS. Working tree đã có nhiều thay đổi và artifact untracked từ các phase trước; không reset, không commit/tag/push. `git status --short` vì vậy không thể dùng để gán toàn bộ file dirty cho riêng đợt RevC này.

Mở PowerShell 1 tại `D:\Blister_AI_System`, chạy backend một worker:

```powershell
cd D:\Blister_AI_System
.\venv\Scripts\python.exe -X utf8 -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --no-proxy-headers --no-access-log
```

Mở PowerShell 2 tại cùng thư mục, chạy entrypoint chính bằng môi trường Vision đã có:

```powershell
cd D:\Blister_AI_System
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B .\run_vision.py
```

Trong GUI chọn `REPLAY REAL`, kiểm đúng model/calibration/ROI đang dùng và bấm Start. Kết quả mong đợi: Web SCADA chuyển sang canonical runtime, Candidate count 1 cho replay LIVE đã lưu, Quality vẫn UNKNOWN, PLC MOCK_ONLY, queue/write/motion đều 0/false.

## 8. Một bước operator tiếp theo

Chạy đúng hai lệnh trên, chọn `REPLAY REAL`, rồi lưu/trao lại file `.runtime/canonical_runtime/active_status.json` sau khi session hoàn tất để xác nhận UI trên máy operator trước khi joint-review địa chỉ terminal journal với PLC specialist.
