# Real Camera + PC + PLC + Web SCADA Acceptance

Ngày chuẩn bị: 2026-10-30. Trạng thái tổng: **OPERATOR_LIVE_ACCEPTANCE_PENDING**.

Phần mềm canonical và PLC READ thật đã được nối/chạy kiểm chứng. Basler LIVE + Dashboard trong cùng phiên chưa được operator khởi động, vì vậy chưa tuyên bố REAL END-TO-END PASS.

## Runtime sau tích hợp

```text
run_vision.py
  └─ vision.standalone.main
      ├─ single owner.lock
      └─ một VisionSession
          ├─ Basler LIVE → YOLO26 → MultiObjectTracker → ObjectLedger
          ├─ frames.jsonl
          └─ CanonicalRuntime bounded queue
              ├─ Observation → Quality diagnostic → one Candidate/UID
              ├─ BlockedVisionGateway + durable hash ledger
              ├─ ReadOnlyPLCWorker (thread riêng)
              │   └─ existing MitsubishiMCUDPReader / MC 0401 only
              └─ atomic active_status.json + status_history.jsonl
                         ↓
                  backend /integration/status
                         ↓
                    Web SCADA VISION
```

Canonical runtime là process duy nhất ghi `.runtime/canonical_runtime/active_status.json`. PLC worker không ghi status và không chạy trong inference thread. `scripts/phase09e_observability.py` chỉ còn là diagnostic cũ, không cần chạy cùng canonical system.

## Source đã sửa

- `vision/canonical_runtime.py`: sở hữu một `ReadOnlyPLCWorker`, refresh PLC bằng latest slot, freshness 3 giây, session correlation, status/history/PLC logs và integration summary.
- `backend/integration_status.py`: chấp nhận trạng thái `SYSTEM_INTEGRATION` trước khi camera Start, vẫn kiểm safety và freshness.
- `dashboard/index.html`, `dashboard/dashboard.js`: hiển thị camera/model/UID/class/confidence/quality, Gateway, D200, D270, ACK, epoch/lease, PLC RTT/read count và provenance runtime/generation.
- `tests/test_canonical_runtime.py`, `tests/dashboard.test.cjs`: kiểm CONNECTED→DISCONNECTED, zero epoch fail-closed, cùng status Web và no-write gates.

Không sửa `run_vision.py`, best.pt, ROI, tracker, camera configuration, Mailbox V2, GXW hoặc Ladder.

## PLC READ thật qua canonical runtime

Artifact: `.runtime/canonical_runtime/real-plc-smoke-20261030/active_status.json`.

- Runtime session: `72c8aee4-032f-4930-bb50-e7a5ae17c054`.
- Endpoint: `192.168.0.10:5040`, MC 3E Binary UDP.
- Polls: 2; valid responses: 10/10.
- Vòng cuối: 5/5 valid, mọi end code `0x0000`.
- RTT vòng cuối: min `3.4296 ms`, median `4.7141 ms`, max `4.7426 ms`.
- D200 `[0]`; D270 `[0]`; D1100..D1115 all zero; D1480..D1483 all zero; D3080..D3082 `[0,0,0]`.
- Communication: `CONNECTED`; readiness: `NOT_READY_ZERO_EPOCH_LEASE`; ACK: `ALL_ZERO_UNVERIFIED`.
- PLC write/motion/dispatch: `false/false/false`.
- RevC D3461..D3603 không được live read và tiếp tục hiển thị `UNVERIFIED_NOT_READ`/mock diagnostic.

Đây là REAL PLC READ PASS qua canonical runtime, không phải Camera+PLC combined acceptance.

## Dữ liệu và fail-closed behavior

- Snapshot Vision được publish sau durable `frames.jsonl`; GUI preview slot không làm nguồn Candidate.
- Queue runtime capacity 8, reject newest và chuyển ERROR nếu overflow; inference không chờ PLC/SQLite/Web.
- Mỗi `(vision_session_id, tracking_generation, object_uid)` chỉ có một Candidate.
- Recipe PROPOSED giữ Quality chính thức UNKNOWN/invalid; queue Gateway bằng 0.
- PLC mất một trong năm responses sẽ thành DISCONNECTED và xóa toàn bộ current register values.
- Nếu poller không có revision mới quá 3 giây, PLC thành STALE và các values bị ẩn.
- Epoch/lease zero luôn `NOT_READY_ZERO_EPOCH_LEASE` dù MC đang CONNECTED.
- RevC provisional ranges không được trộn vào REAL PLC status.

## Tests

- 114/114 Candidate, Quality, Gateway, Mailbox V2, MC adapter, Phase09D/E, canonical runtime và RevC contract tests PASS.
- 46/46 VisionSession, V1.5.3 và tracker regressions PASS bằng môi trường Vision hiện có.
- 96/96 Web SCADA JavaScript tests PASS.
- Real canonical PLC smoke: 10/10 responses PASS.
- `git diff --check`: PASS.

Camera hardware, Dashboard screenshot và physical disconnect/reconnect chưa được chạy trong Codex. Các mục đó chờ operator acceptance bên dưới.

## Hai lệnh PowerShell chính xác

### Terminal 1 — Web SCADA backend

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -X utf8 -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1 --ws websockets-sansio --no-proxy-headers --no-access-log
```

Mở `http://127.0.0.1:8000/dashboard/`, đăng nhập và chọn trang VISION.

### Terminal 2 — entrypoint Camera đã duyệt

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$env:BLISTER_VISION_MODEL='D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt'
$env:BLISTER_DETECTION_ROI='D:\Blister_AI_System\vision\config\detection_roi_v1.json'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

Trong GUI chọn **BASLER LIVE**, đánh dấu xác nhận camera/setup, bấm Start, đưa đúng một vỉ vào vùng nhìn và giữ phiên tối thiểu 30 giây. Không chạy `scripts/phase09e_observability.py` cùng lúc.

## Evidence cần lấy sau operator run

Canonical session nằm dưới `.runtime/canonical_runtime/sessions/run-*` và có:

- `integration_summary.json`: runtime/vision/generation IDs, frame/observation/Candidate/PLC counts.
- `gateway_lifecycle.jsonl`: Candidate và quality gates.
- `job_candidates.jsonl`, `quality_trace.jsonl`, `quality_results.jsonl`.
- `plc_reads.jsonl`: timestamps, values, RTT và MC end codes.
- `status_history.jsonl`, `latest_status.json`.

Ngoài ra lưu screenshot trang VISION thấy cùng lúc UID LIVE, class/confidence, PLC CONNECTED/RTT, D200/D270, zero epoch NOT_READY, write/motion FALSE.

PASS chỉ khi một Object UID thật xuất hiện đúng một Candidate trong ledger và Web, trong cùng khoảng timestamp với PLC valid reads. Nếu camera hoặc PLC chưa chạy, status phải là IDLE/OFFLINE/DISCONNECTED/STALE; không dùng dữ liệu phiên cũ.

## Blocker riêng cho PLC WRITE/AUTO

- Recipe chưa APPROVED và chưa có ground-truth acceptance.
- MACHINE/TCP và camera–encoder synchronization chưa nghiệm thu.
- Mailbox V2 source2 chưa được PLC phê duyệt.
- Epoch/lease hiện bằng zero; PLC readiness chưa đạt.
- RevC terminal journal chưa được cấp địa chỉ/retentivity/ownership và GX Simulator2 chưa PASS.
- Online Compare, QD75 physical feedback và safety commissioning chưa có evidence.

## Git status

Working tree đã dirty/untracked từ nhiều phase trước. Đợt này không reset thay đổi người dùng và không commit/tag/push. Danh sách source ở trên là phạm vi thay đổi của task này; `git status --short` còn hiển thị nhiều artifact lịch sử không thuộc riêng đợt tích hợp.

## Một hành động operator tiếp theo

Chạy đúng hai Terminal trên, chọn BASLER LIVE, thực hiện phiên 30 giây với một vỉ, chụp Dashboard và gửi lại thư mục canonical `run-*` mới nhất. Khi chưa có bộ evidence này, trạng thái giữ nguyên **OPERATOR_LIVE_ACCEPTANCE_PENDING**.
