# PHASE Q1 — CANONICAL QUEUE BOTTLENECK DIAGNOSTICS

Status: **OFFLINE VALIDATED — HARDWARE TIMING EVIDENCE PENDING**.

Q1 giữ queue capacity 8, `REJECT_NEWEST_FAIL_CLOSED`, Gateway source2 blocked và toàn bộ PLC write/motion disabled. Không thay YOLO, tracker, preview rate hoặc backpressure policy.

## Timing evidence

Mỗi canonical status có `timing` với clock `PERF_COUNTER_MONOTONIC`. Các stage gồm `QUEUE_WAIT`, `QUALITY_PROCESSING`, `CANDIDATE_LEDGER_IO`, `PREVIEW_JPEG`, `STATUS_PUBLICATION`, `JSONL_WRITE` và `TOTAL_CONSUMER_PROCESSING`. Mỗi stage giữ count/average/max/p95/last và tối đa 256 sample trong RAM. `status_update_gap`, queue depth/max depth, latest successful frame, current stage và tối đa 32 slow events cũng được giữ. Threshold mặc định 250 ms và có thể truyền vào `CanonicalRuntime`; không phát sinh synchronous slow-event log trên critical path.

Khi overflow, status/final artifacts giữ `error_detail`: runtime/vision/tracking/frame identity, capacity/depth/count, current consumer stage, latest successful processing, UTC observation, code và message. Sau STOP, `timing_diagnostics.json`, `latest_status.json`, `status_history.jsonl` và `integration_summary.json` vẫn còn trong canonical session folder.

Launcher ghi nhận canonical runtime UUID trước khi mở Vision, bỏ qua document cũ có cùng baseline UUID, pin UUID mới đầu tiên và fail nếu UUID thay đổi. `Read-CanonicalHealth` chuyển tiếp `error_detail.code/message`, nên coordinator không còn chỉ báo `CANONICAL_RUNTIME_ERROR:` trống.

## Offline validation

- Fast consumer: timing persisted; overflow=0; Quality production false; PLC write/motion false.
- Injected 2.5 s consumer: overflow vẫn bị phát hiện; `TOTAL_CONSUMER_PROCESSING.max_ms >= 2500`; evidence giữ đúng session/frame/queue/current stage/latest success; error còn trong integration summary; dispatch/write/motion vẫn false.
- Q1 chưa chứng minh stage gây chậm trong phiên hardware cũ vì phiên đó chưa có instrumentation. Không tối ưu/tách preview trước khi có artifact mới.

## Operator collection

Từ PowerShell tại `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
```

Chọn `LOCAL_REAL_READ_ONLY`, xác nhận camera, START và để chạy ít nhất 60 giây hoặc đến khi lỗi tự xuất hiện; sau đó dùng STOP SYSTEM nếu hệ thống vẫn chạy. Không chạy thêm camera reader.

Artifact cần gửi lại nằm trong folder mới nhất của `.runtime\canonical_runtime\sessions\run-*`:

- `timing_diagnostics.json`
- `latest_status.json`
- `integration_summary.json`
- `status_history.jsonl`
- `gateway_lifecycle.jsonl`
- launcher `active.json`, `coordinator.log`, `vision.stdout.log`, `vision.stderr.log`

Đọc max/p95 của từng stage và `slow_events` trước khi quyết định tối ưu stage, tách preview hoặc thay đổi backpressure.

Issue ngoài Q1: PID `Start-Process` và interpreter child có thể khác nhau; Q1 không sửa process cleanup.
