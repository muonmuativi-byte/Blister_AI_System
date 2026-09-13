# Final Software E2E — Simulation Software Baseline

Ngày đóng gói: 2026-09-13 (Asia/Saigon). Source baseline: `1db8a6c` — `feat: add alarm email notifications`.

## Mục đích và phạm vi

**SIMULATION SOFTWARE BASELINE FROZEN**: lưu phiên bản phần mềm hiện tại và bằng chứng đã kiểm chứng để bàn giao sang phần cứng. Mốc này giữ các giới hạn đã biết; không tuyên bố mọi tính năng đã nghiệm thu trên thiết bị thật.

Lượt đóng gói chỉ sửa bốn tài liệu, kiểm tra Git, commit và tạo tag. Không chạy lại E2E/regression, không mở browser verification mới, không sửa source/dependency/.env, không migration hoặc truy cập/ghi database. Các kết quả runtime bên dưới thuộc những lượt kiểm chứng trước, không phải kết quả mới của lượt viết tài liệu.

## Kiến trúc và MAIN database

```text
FakePLC / SIMULATION → PLCInterface → Gateway → PostgreSQL blister_ai
SimulatedVision / SIMULATION ────────────┘               ↓
                                             FastAPI normalized APIs
                                                       ↓
                                                    Web SCADA

AI: SCADA → FastAPI → snapshot/domain → AI agent → Ollama → SCADA
Email: worker riêng đọc alarm transitions → SMTP khi được cấu hình/bật
```

- MAIN đã xác nhận là `blister_ai`; schema nghiệp vụ `blister` đã được kiểm chứng ở các phase database. Không reset lịch sử để chạy E2E.
- Gateway ghi collection/machine run, samples, product trigger/result và lifecycle events. `database.service.snapshot` giữ nguồn số liệu dùng chung cho API, UI, reporting và AI.
- Frontend chỉ dùng API/domain đã chuẩn hóa. Mapping địa chỉ PLC thuộc adapter phía server; PLC giữ realtime/interlock/safety. AI không có đường thực thi machine command.
- `gateway/main.py` hiện là simulation runner, khởi tạo FakePLC và SimulatedVision, gắn source SIMULATION. Khả năng chạy adapter REAL vẫn là công việc tích hợp tương lai.

## Bằng chứng được giữ tại checkpoint

| Hạng mục | Trạng thái | Bằng chứng và phạm vi |
| --- | --- | --- |
| PostgreSQL / FastAPI / Ollama | PASS | Đã chạy trong checkpoint runtime; Ollama có model qwen2.5:1.5b. Không khẳng định service còn chạy tại thời điểm đọc tài liệu. |
| FakePLC + SimulatedVision + Gateway | PASS | Luồng chuẩn tạo samples và products có cả OK/NG trên MAIN. |
| FakePLC → Gateway → PostgreSQL → FastAPI → SCADA | PASS | Dữ liệu được đọc lại từ MAIN và hiển thị trên browser thật với nhãn SIMULATION. |
| Auth/RBAC | PASS | Real Observer và Manager login, role và monitoring đã được xác nhận. /auth/me là nguồn user/role của shell. |
| HOME / OVERVIEW / PRODUCTION / VISION | PASS | Navigation, dữ liệu normalized, source và xử lý dữ liệu live/lịch sử đã kiểm chứng. Subsystem chưa biết hiển thị NOT AVAILABLE. |
| EVENTS | PASS | Cursor/load-more 50 → 100 và filter category/source/machine run đã kiểm chứng bằng MAIN. |
| ALARMS | PASS | Active/History, severity/state/source; Manager ACK thật, điều kiện còn active sau ACK, tự clear theo simulator. |
| HISTORY / Charts | PASS | Danh sách/select/From-To/reset/empty filter; ACTIVE/ENDED/INTERRUPTED; summary/products và biểu đồ đúng dataset. Browser 1366×768, không overflow toàn trang hoặc JS error quan trọng được quan sát. |
| Excel feature | PASS | Phase 5 backend/runtime export, workbook structure và browser download với fixture/session test đã PASS. |
| Excel file mới ở final checkpoint | NOT RE-VERIFIED | UI đã thông báo filename nhưng chưa có artifact bytes mới được kiểm tra openpyxl. File timestamp cũ không thay thế bằng chứng download mới; đây không phải kết luận feature export lỗi. |
| Email | DISABLED | DISABLED SAFE khi chưa cấu hình SMTP; không gửi email thật, không có real SMTP smoke. |
| AI transport/runtime | PASS | Câu hỏi gửi từ SCADA qua FastAPI/agent/Ollama trả một response; loading và khóa gửi hoạt động, không có duplicate response hoặc machine control. |
| AI response quality | KNOWN LIMITATION | Nội dung mẫu có Product ID bị phân loại mâu thuẫn và câu trả lời bị cắt; chi tiết bên dưới. |
| Stop/recovery | PASS | Gateway dừng sạch → UNKNOWN, speed ẩn, production historical; restart → collection mới, FRESH/RUN. |

## Production/Vision, Events và Alarms

Machine run khác collection run. Production dùng aggregate theo phạm vi backend; không tính sản lượng từ Product ID. Các kết quả OK/NG/ERROR/TIMEOUT, pending, sorted count và mismatch được giữ riêng. SimulatedVision không có ảnh thật; inspection time mô phỏng không phải performance benchmark.

Events là audit history immutable, có filter/cursor và actor theo session đối với hành động người dùng. Alarm ACK không CLEAR. Trong lượt runtime ngày 13/9, alarm `2e3ee8ff-bb1b-4886-b2e7-24139d222336` / PLC_ALARM:

- Raised 09:04:41, Manager ACK 09:04:42 (giờ local), UI còn ACTIVE_ACKNOWLEDGED / Condition KNOWN.
- Simulator tự clear lúc 09:04:44; UI chuyển sang History, state CLOSED.
- `acknowledged_by` lưu UUID principal của tài khoản `hieukay`, không lưu literal username. SELECT đối chiếu users và audit `actor_name=hieukay` xác nhận đúng người. UI hiện UUID ở cột người ACK là giới hạn hiển thị đã biết.

Observer ACK HTTP 403 và logout/revoke có bằng chứng Auth/API MAIN ở phase promotion, xem `MAIN_DATABASE_PROMOTION.md`. Không gọi đó là một lần kiểm tra 403/logout mới trong final browser checkpoint; thao tác logout Manager ở cuối lượt browser chưa hoàn tất do công cụ bị chặn quota.

## History/Charts và đối chiếu MAIN

Run `a4a6e5a2-6a89-42e7-9ad6-eafa8c04dd11` thuộc collection `0187eeda-c1ea-4f45-aec6-df9a8f23aa4a`, source SIMULATION:

- SQL và snapshot/UI khớp: Total 8, OK 4, NG 2, ERROR 1, TIMEOUT 1; pending 0, sorted 6, mismatch 0; 16 samples.
- OK rate 66.67%, NG rate 33.33% trên OK + NG. Biểu đồ OK/NG vẽ 4/2; inspection chart có 8 giá trị mô phỏng bằng 0, ghi đơn vị chưa xác minh.
- Filter local From 13/9/2026 09:04 đến To 09:05 trả đúng 6 run có started_at trong khoảng. Filter không có kết quả và Reset đã kiểm tra.
- ENDED có STOP/end/duration; INTERRUPTED không giả STOP/duration; ACTIVE ghi chưa final và End là —. History không áp semantics live lên giá trị đã lưu.

Giới hạn hiện tại: danh sách tối đa 100 run, bảng product tối đa 10 kết quả gần nhất, chưa pagination cho hai bảng này. Speed/cumulative production chart là NOT AVAILABLE vì API chưa cung cấp series theo machine run. Empty-products run chủ yếu có regression coverage; không chèn run giả vào MAIN để kiểm tra.

## Excel và Email

| Endpoint GET | Sheets | Phạm vi |
| --- | --- | --- |
| `/exports/history.xlsx?machine_run_id=...` | Summary, Products, Telemetry | Selected machine run |
| `/exports/events.xlsx` | Events | Bộ lọc đã Apply và policy của role |
| `/exports/alarms.xlsx?run_id=...` | Active, History | Flow của collection được chọn |

Phase 5 đã xác minh workbook/SQL MAIN, cấu trúc sheet, an toàn text và filename/bytes qua browser fixture/session test; xem `EXCEL_REPORT_EXPORT.md`. Dependency `openpyxl==3.1.5` thuộc baseline. Giới hạn export 10000 products/samples/events; Alarm History giữ giới hạn 100 instance của API. Không commit workbook/log/ảnh runtime. Excel mới của final checkpoint là **NOT RE-VERIFIED**, không nâng fixture thành real-session evidence.

Email worker độc lập, opt-in, skip backlog, một lần thử SMTP/instance; không delivery ledger/retry và không bảo đảm inbox. SMTP hiện **DISABLED SAFE**; runtime delivery/lock của worker bật không được suy ra từ việc PostgreSQL đã hoạt động. Chi tiết và giới hạn multi-producer ở `EMAIL_NOTIFICATION.md`.

## AI/Ollama — known limitation

Câu hỏi thật: `Summarize the current production status.` Đường gọi thành công và UI chỉ có một câu trả lời. Tuy nhiên model xếp cùng Product ID vào cả OK và NG. Ví dụ `BL6658933b99c0423c8fd81efe93be68bb` và `BL62776b8f8c1d4d2b998033dfdc773f25` được SQL xác nhận là OK nhưng response cũng liệt kê dưới NG. Câu trả lời kết thúc giữa một Product ID, không đáp ứng yêu cầu tóm tắt chính xác.

Đây là **KNOWN LIMITATION về chất lượng nội dung**, không phải PASS về độ đúng của AI. Chưa sửa model/prompt/runtime ở checkpoint này. Giới hạn output hiện tại có thể liên quan việc cắt câu; chưa xác minh nguyên nhân kết thúc từ metadata của Ollama. AI chỉ hỗ trợ tham khảo; số liệu có thẩm quyền là domain/API/SCADA, không lấy câu trả lời AI làm lệnh máy hoặc quyết định safety.

## Stale/recovery và regression

Stop sạch collection trước: SCADA hiển thị UNKNOWN, speed —, servo UNKNOWN, freshness ENDED và production LỊCH SỬ / KHÔNG LIVE. Vì runner đã finalize collection nên quan sát này dùng ENDED, không tuyên bố đã test crash không finalize.

Restart chuẩn `python -B -m gateway.main --count 26 --interval 2` tạo collection `4758f532-46b1-471b-9b4c-918fa0b55b7d`. Browser nhận FRESH/RUN và data mới. Readback cuối: 26 samples/26 seq, 9 products/9 IDs/9 sample links (7 OK, 2 NG), hai machine run đúng chu kỳ (một INTERRUPTED do disconnect, một ENDED do STOP), 8 audit events, active alarms 0. Runner tự kết thúc sạch. Không phát hiện duplicate bất thường trong scope này.

Regression gần nhất từ lượt E2E ngày 13/9/2026, **không chạy lại trong lượt đóng gói**:

- Python unittest discover: **113 PASS / 0 FAIL / 0 ERROR**.
- Node dashboard tests: **53 PASS / 0 FAIL**.
- `node --check dashboard/dashboard.js`: **PASS**.
- `pip check`: **PASS**.
- `git diff --check`: **PASS**; kiểm tra lại riêng documentation diff khi commit.

## Hardware status và bàn giao

CURRENT HARDWARE STATUS:

- PLC source: **FakePLC / SIMULATION**.
- Vision source: **SimulatedVision / SIMULATION**.
- Mitsubishi PLC real: **NOT INTEGRATED**.
- VisionPro/camera real: **NOT INTEGRATED**.

Chưa xác minh device map, đơn vị/scaling, ảnh/camera, handshake, throughput hoặc safety của máy thật. Đóng băng software không cấp quyền ghi PLC. Các phần thay thế, contract còn cần rà và dữ liệu đầu vào bắt buộc nằm trong `HARDWARE_INTEGRATION_HANDOFF.md`.

Simulation Software Baseline:
**FROZEN FOR HARDWARE INTEGRATION**

Next: Mitsubishi PLC integration, then VisionPro/camera integration, then final hardware E2E.
