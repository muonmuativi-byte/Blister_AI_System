# Axis4 D400–D401 read-only diagnostic

2026-10-21. RUNNABLE / PENDING OPERATOR LIVE TEST. Không request PLC trong lượt Codex.

## Evidence mới và audit

USER xác nhận SM403 → DMOV U8\G1150 D400; Md.101 low56406/high0 và D40056406.
Mirror D400–D401 do operator chọn, chưa chứng minh không có writer khác từ
Ladder/HMI/AutoRefresh/indexed access. Không thay Device Map. Hồ sơ audit cũ
ghi mirror TBD là trạng thái lịch sử; task này dùng đúng pair mới USER chỉ định.

Reuse nguyên `gateway/plc/mc_udp.py` và `gateway/plc/axis4_encoder.py`.
0401/0000, low-word trước, int32 hai word một request; payload thiếu/thừa hoặc
endcode/header/route/sender lỗi bị từ chối. Negative decode đã test. Response
đủ2word vẫn có thể chứa snapshot không nhất quán; parser không tự xác nhận atomicity.

Chỉ thêm `scripts/axis4_readonly_diagnostic.py`, tests tương ứng và tài liệu.
Không sửa MC transport/parser, Vision, Ladder, HMI, Auto Refresh hay artifact cũ.

## Cách chạy

PowerShell, từ project root. Lệnh offline đã chạy thực tế:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.axis4_readonly_diagnostic
```

Không có cờ → DRY_RUN_OFFLINE, chỉ in frame, không socket/files/session.
Frame: `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 90 01 00 a8 02 00`.

**Lệnh dưới dành cho operator; Codex chưa chạy trên PLC thật:**

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.axis4_readonly_diagnostic --live --confirm-stationary-d400-d401-read-only
```

Cả hai cờ là xác nhận phiên đọc đúng192.168.0.10:5040, D400/D401, 2Hz,
tối đa20requests/10s. Không có tùy chọn đổi device/command hay write.
Timeout0.5s mỗi socket operation, dừng lỗi đầu tiên; không retry/catch-up burst.
Request đang chạy lúc hết hạn có thể hoàn tất muộn thêm thời gian timeout.
Local lock chặn hai bản script này; không chặn GX hoặc client ngoài.
Ctrl+C dừng và lưu kết quả đã có; thoát cưỡng bức có thể để lại lock.
Chỉ xóa lock thủ công sau khi xác nhận không còn phiên diagnostic chạy.

1. Giữ Axis4 đứng yên, trạng thái máy an toàn; không khởi động conveyor.
2. GX Device Monitor xem D400/D401 và U8\G1150/G1151. Xem pair dưới dạng
   signed32 hoặc lưu rõ low/high dạng hex/unsigned16. Chụp cùng thời gian test.
3. Chạy đúng một lệnh LIVE trên, đợi kết thúc; terminal in thư mục mới
   `.runtime/axis4_encoder/read-<UTC>-<id>/`.
4. Gửi `result.json`, `samples.csv`, ảnh GX; giữ `samples.jsonl` và `session.json`.
   Nếu đứng yên vẫn cùng56406 thì mm=5.6406. Đây là giá trị tham chiếu lịch sử,
   không ép kết quả hiện tại phải bằng56406; nếu khác phải đối chiếu GX hiện tại.
5. Không chạy thử chuyển động trong task này.

## Contract / giới hạn

- JSON/CSV có raw signed32, mm,2word, request/responsehex, endcode/error,
  host monotonic start/end/RTT, source và device. RTT bao gồm socket+parse+cleanup
  của read_once, không phải đo network latency thuần.
- `host_timestamp_monotonic` là lúc host kết thúc read_once, không phải thời điểm
  QD75MH4 lấy mẫu. `host_response_age_ms` là độ trễ xử lý sau return;
  `host_request_fresh` chỉ kiểm tra vòng request trong0.5s, không chứng minh mirror fresh.
- `sample_age=null`, `encoder_epoch=null`, CPU/module/servo status=null.
  clock_id chỉ nhận diện phiên host, không chứng minh đồng bộ qua các phiên.
  Không tự tạo sequence, reset hoặc epoch PLC; camera UNSYNCHRONIZED.
- `validity=false`, `machine_ready=false`, consistency unverified dù read_result
  VALID_READ_RESPONSE. Raw/mm vẫn dùng đối chiếu diagnostic, không dùng motion.
- Không thể phân biệt băng đứng yên với mirror frozen chỉ bằng raw không đổi.
  Chưa có source tick/heartbeat/epoch/atomic-copy evidence; torn read và competing
  writers phải kiểm chứng trước conveyor tốc độ cao. Không ghép timestamp camera.

## Kiểm thử

32MC regression +10encoder +7diagnostic = **49PASS/0FAIL/0SKIP**.
Tests mới: default/partial flags không network, frame đúng pair/command, negative
scaling, unknown freshness/epoch,20requests/10s simulated clock, CSV/JSON logging,
timeout dừng ngay, Ctrl+C cleanup, existing-owner lock. Network mocked/blocked.
Lần đầu lỗi Windows ACL của Python3.14 TemporaryDirectory; đổi fixtures sang
thư mục UUID mkdir thông thường dưới runtime, không thay code transport.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
& '.\venv\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_mc_udp*.py'
& '.\venv\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_axis4*.py'
```

Mẫu xem schema: `.runtime/axis4_encoder/sample-SIMULATED-20261021/sample.json`
và `sample.csv`: **SIMULATED_PACKET_AND_TIME_NOT_LIVE**, raw56406 →5.6406mm,
RTT giả10ms. Fixtures trong `offline-tests/SIMULATED-*` cũng là mock, kể cả
field LIVE_MC_DIAGNOSTIC do nhánh code được test tạo ra; không phải hardware evidence.

HEAD705ecff, tree còn thay đổi cũ, không stage/commit. Git diff --check PASS.
Chờ operator logs trước đánh giá LIVE; không tích hợp Vision Standalone.

**AXIS 4 ENCODER — PYTHON READ-ONLY DIAGNOSTIC RUNNABLE.**
