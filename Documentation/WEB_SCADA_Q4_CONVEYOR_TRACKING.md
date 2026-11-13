# Web SCADA Q4 — Demo-first Encoder & Conveyor Tracking

Ngày audit/validation: 2026-11-03. Phạm vi: offline + read-only/shadow. Không Camera/PLC hardware run, không PLC write, Mailbox, dispatch hoặc motion.

## Kết quả

Canonical Runtime hiện dùng chính `ReadOnlyPLCWorker` sẵn có để đọc thêm D400–D401 trong cùng vòng poll MC read-only. Phase09D acceptance allowlist gốc không bị sửa. D400 được decode signed int32 và hiển thị dưới nhãn QD75 module position diagnostic với scale cấu hình 0.0001 mm/raw. Scale này chưa phải mm chuyển động vật lý của băng tải.

`vision/conveyor_tracking.py` tạo `conveyor-shadow/v1` từ Pick Target hiện hữu và PLC telemetry. Nó không sở hữu Camera/PLC, không tạo object tracker khác, không gán current D400 cho ảnh đã chụp, và luôn giữ `shadow_valid=false`, `target_valid=false`, `eligible_for_motion=false`, `plc_write_enabled=false`, `production_dispatch_enabled=false` khi thiếu encoder-at-capture/epoch/clock mapping/belt scale.

Calibration `9b9d6c46-b2a3-426b-b618-c633b9e94244` được giữ nguyên UNVALIDATED. Nếu Vision đã tạo BOARD projection với đúng calibration ID và resolution, Pick Target phát trường riêng `diagnostic_board_xy_estimate` mang nhãn `PROVISIONAL_UNVALIDATED`. Trường BOARD chính, WORLD/MACHINE/TCP và motion eligibility vẫn fail-closed.

Web SCADA hiển thị UID/pixel, BOARD provisional, D400 current/delta, QD75 diagnostic position và shadow reasons. Không có nút gửi Job hoặc Motion.

## Bằng chứng REAL có thể tái sử dụng

| Session | Frames | D400 samples | MC valid | Raw first → last | QD75 diagnostic delta | Sync |
|---|---:|---:|---:|---:|---:|---|
| dual-20261022T051637545389Z-27771d89 | 319 | 19 | 19/19 | 2,490,796 → 2,698,322 | +20.7526 mm | UNSYNCHRONIZED |
| dual-20261022T051834066657Z-2c0fa546 | 319 | 20 | 20/20 | 2,698,322 → 2,920,011 | +22.1689 mm | UNSYNCHRONIZED |
| dual-20261023T040514505384Z-4301c38f | 320 | 19 | 19/19 | 29,162 → 28,691 | -0.0471 mm | UNSYNCHRONIZED |
| Run_conveyor_auto | n/a | 20 | 20/20 | 675,983 → 992,963 | +31.6980 mm | UNSYNCHRONIZED |

Các file thật đều ghi `encoder_at_capture=null`, `encoder_epoch=null`, `camera_sync_status=UNSYNCHRONIZED`; do đó không dùng để suy vị trí hiện tại của một Object UID. Ba dual sessions cũng không có Object UID từ YOLO trong cùng contract. Dữ liệu chỉ đủ kiểm tra decode, chiều biến thiên và current telemetry diagnostic.

## Contract và failure handling

- PLC mất kết nối hoặc status stale: current encoder bị ẩn.
- Sample quá hạn/non-monotonic: delta bị khóa.
- Chênh raw tuyệt đối từ `2^31`: `ENCODER_ROLLOVER_OR_RESET_UNRESOLVED`, không tính delta.
- Track thiếu/stale: shadow invalid.
- Calibration cũ: chỉ provisional BOARD diagnostic.
- Thiếu epoch, capture latch, Camera↔PLC clock mapping hoặc belt scale: displacement/current object position là `null`.
- Mọi output Q4 đều read-only; ACK/ledger/Sequence 1 không được truy cập.

## Validation offline

- 54 Python focused: PASS, 1 test hardware-path skipped.
- 11 dual-recorder tests bằng Vision environment: PASS.
- 97 Dashboard JavaScript tests: PASS.
- Tổng unique: 162 PASS, 1 SKIP.
- `git diff --check`: PASS.

Coverage gồm signed32, UID/session/frame provenance, duplicate poll, missing/stale/disconnected encoder, unresolved rollover/reset, direction/rate change diagnostic, provisional calibration hard gate, Canonical/PLC read regression, no write/dispatch/motion và Dashboard rendering.

## Dữ liệu cần từ PLC/Motion

1. Ý nghĩa/epoch reset được giữ bền cho D400–D401 và cách phát hiện reset/rollover nguyên tử.
2. Encoder latch tại exposure hoặc trigger, cùng sequence/epoch liên kết frame.
3. Clock mapping và uncertainty giữa Camera timestamp và PLC/encoder timestamp.
4. Scale vật lý belt mm/count, dấu trục và phương pháp đo acceptance.
5. Conveyor datum/frame transform sang BOARD/MACHINE và workspace bounds.
6. Camera-to-TCP/tool transform; đường kính thực của ZP3-04UM và pick-point policy.

## Nghiệm thu hardware read-only tối thiểu tiếp theo

Từ PowerShell tại `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
```

Chọn `LOCAL_REAL_READ_ONLY`, xác nhận Camera đã được giải phóng, bấm **START SYSTEM** một lần và chạy tối thiểu 60 giây. Chỉ khi bài conveyor độc lập đã được nhóm PLC/Motion cho phép, cho băng tải chạy/dừng theo quy trình của họ; launcher chỉ quan sát. Kiểm tra cùng một UID, BOARD mang nhãn PROVISIONAL, D400/delta thay đổi, shadow vẫn INVALID, PLC WRITE/Motion/Dispatch đều False. Sau STOP, giữ canonical `latest_status.json`, `status_history.jsonl`, `plc_reads.jsonl`, `integration_summary.json` và launcher session log.
