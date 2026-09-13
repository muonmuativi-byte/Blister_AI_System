# Hardware Integration Handoff

Ngày: 2026-09-13. Milestone: **SIMULATION SOFTWARE BASELINE FROZEN**.

## 1. Baseline hiện tại

- Repo: `D:/Blister_AI_System`; source baseline `1db8a6c`, MAIN `blister_ai`.
- Tag dự kiến của commit tài liệu đóng băng: `simulation-baseline-v1`; kiểm tra Git để xác nhận tag thực tế, không suy ra tag đã tồn tại chỉ từ tài liệu này.
- PLC/Vision hiện tại là FakePLC/SimulatedVision, source SIMULATION. Mitsubishi PLC và VisionPro/camera thật **NOT INTEGRATED**.
- Evidence và giới hạn: `FINAL_SOFTWARE_E2E.md`. Regression gần nhất 113 Python / 53 JS PASS; không chạy lại E2E khi viết handoff.
- Excel feature PASS ở Phase 5, file mới NOT RE-VERIFIED; SMTP DISABLED SAFE; AI transport PASS nhưng độ đúng nội dung là KNOWN LIMITATION. Không che các giới hạn này bằng mốc freeze.

## 2. Kiến trúc hiện tại và hướng tích hợp

```text
FakePLC
  → PLC Interface
  → Gateway
  → PostgreSQL
  → FastAPI
  → SCADA
```

```text
Mitsubishi PLC
  → MitsubishiPLC Adapter
  → same PLC Interface
  → Gateway
  → PostgreSQL
  → FastAPI
  → SCADA
```

Vision: **SimulatedVision → VisionPro/camera adapter**, cùng normalized vision result contract. Đây là kiến trúc dự kiến; chưa có kết nối/driver thiết bị thật được nghiệm thu.

## 3. Các phần giữ nguyên khi contract không đổi

Giữ PostgreSQL/domain và nguồn aggregate, FastAPI normalized APIs, Auth/RBAC, Web SCADA, Events/Alarms, History, Excel và AI integration. Frontend không biết địa chỉ thiết bị, byte order hoặc thư viện giao tiếp PLC. Source/quality phải đi qua contract chung; không sửa frontend chỉ để thích nghi một địa chỉ PLC.

Các phần tích hợp dự kiến: FakePLC → Mitsubishi adapter, PLC communication/config, device mapping/decode/scaling ở server, lựa chọn adapter/source trong runner; SimulatedVision → VisionPro/camera adapter. Giữ simulator để kiểm thử độc lập. Chỉ đổi domain/schema/API khi có gap thực tế và được review riêng; không migration ngầm trong bước kết nối thiết bị.

## 4. Điểm nối thực tế cần đọc trước khi code

| File | Contract hiện tại / điểm cần lưu ý |
| --- | --- |
| `gateway/plc/interface.py` | `PLCInterface.read_data()` hiện chưa khai báo return type hoặc product trigger trong abstract interface. |
| `gateway/plc/fake_plc.py` | Trả dict máy; `product_event` là thuộc tính riêng được Gateway đọc sau mỗi sample. Driver thật phải có cơ chế trigger/handshake được thống nhất, không phát product mỗi poll. |
| `core/models.py` | `Machine`, `Frame`, `Inspection` validate dữ liệu normalized; timestamp có timezone, result OK/NG/ERROR/TIMEOUT. |
| `gateway/main.py` | Simulation runner khởi tạo trực tiếp FakePLC/SimulatedVision và collection source SIMULATION; có guard từ chối inspect REAL trigger. Không thể chỉ đổi tên class rồi gọi đó là REAL integration. |
| `database/repository.py`, `database/products.py` | Persistence/lifecycle và retry phải giữ idempotency, product ID, collection/machine-run association. |
| `vision/interface.py` | `inspect(product_id) -> Inspection`; giữ product ID, trả normalized result, không ghi DB từ adapter. |
| `vision/simulator.py` | Inspection time 0 và sorting acknowledgement là synthetic; real sorting phải dựa feedback xác minh từ thiết bị. |
| `database/service.py`, `backend/main.py` | Snapshot/API là nguồn cho dashboard, reporting và AI. |

Một số field Machine hiện bắt buộc (`position_x`, `speed`, `counter`, `alarm`, `connected`); `running`/`servo_ready` cho phép null. Trước khi nối thiết bị, xác định field nào thật sự có và cách biểu diễn unavailable. Không tự điền 0 để vượt validation. Nếu contract hiện tại không biểu diễn được dữ liệu thiếu, đề xuất thay đổi nhỏ để review trước khi nhận REAL data.

Mapping còn thiếu là **TBD**. Source SIMULATION độc lập quality FRESH/STALE/UNKNOWN; chỉ ghi REAL khi adapter thật cung cấp dữ liệu đã xác minh. Không dùng giá trị mẫu của simulator làm units, scaling hoặc ngưỡng alarm của máy thật.

## 5. Thông tin bắt buộc trước khi triển khai PLC

| Thông tin | Trạng thái cần chốt |
| --- | --- |
| Exact PLC model/CPU | TBD — xác nhận nhãn máy và project hiện hành; thông tin chat cũ chỉ tham khảo. |
| Communication hardware/module/method | TBD — Ethernet tích hợp/module, cấu hình truyền thông thực tế. |
| PLC IP | TBD — xác nhận tại lab, không lấy IP cũ làm cấu hình mặc định. |
| PC IP/subnet | TBD — NIC, subnet và đường kết nối được phép. |
| Protocol/library | TBD — tương thích PLC, framing, port, timeout, reconnect; chưa chọn chỉ từ ví dụ. |
| GX Works project | TBD — GX Works2/GX Works3, project đúng máy, phiên bản và người phụ trách. |
| Confirmed Device Map | TBD — address, datatype, bit/word, byte/word order, scaling, unit, ownership. |
| RUN/STOP | TBD — ý nghĩa tín hiệu, transition hợp lệ, startup/unknown. |
| Speed | TBD — tín hiệu, datatype, scaling, unit và phạm vi thật. |
| Servo ready | TBD — semantics ready/fault/unavailable. |
| Trigger/product handshake | TBD — edge/cycle ID, giữ trigger, acknowledgement, retry, timeout, reset và chống đếm đôi. |
| Alarm/status signals | TBD — mã, severity, raise/clear condition, connection quality. |
| Allowed write commands | Chưa có lệnh nào được phê duyệt ở checkpoint freeze; chốt allowlist/TBD trước khi triển khai ghi. |
| PLC safety/interlock ownership | PLC giữ realtime/interlock/safety; cần xác nhận với người phụ trách máy và chương trình PLC. |

Không tự bịa M/D/X/Y address. Không ghi secret/credential vào bảng mapping hoặc Git. Bắt đầu kiểm chứng giao tiếp bằng đọc; mọi lệnh supervisory tương lai phải có phạm vi, quyền và feedback rõ ràng, PLC quyết định thực thi.

## 6. VisionPro/camera handoff

Trước khi thay SimulatedVision cần xác nhận camera/model, SDK/runtime/license đang dùng, VisionPro job/toolblock, cơ chế trigger/acquisition, association ảnh ↔ product ID, schema OK/NG/ERROR/TIMEOUT, defect labels, timestamp/unit inspection time, xử lý ảnh thiếu/lỗi/timeout và đường trả kết quả.

Adapter phải giữ `product_id`; không gán ERROR/TIMEOUT thành OK; NG cần defect, OK không mang defect; `sorted_to` là feedback sorting, không suy ra chắc chắn từ classification. `Inspection` hiện có defaults mô phỏng như model_version/camera_id: phải cấu hình giá trị đúng hoặc review contract khi chưa biết, không để defaults mô phỏng trở thành metadata thiết bị thật. Image storage và retention cần chốt riêng, không nhúng ảnh/raw device payload vào API hiện tại tùy tiện.

## 7. Phiên làm việc tiếp theo

**REAL HARDWARE INTEGRATION**:

1. Mitsubishi PLC: thu thập/chốt thông tin bảng trên; review adapter/runner/contract gaps; kiểm thử normalized data và recovery theo kế hoạch được chấp nhận.
2. VisionPro / camera: chốt acquisition/result/handshake và tích hợp cùng normalized contract.
3. Final hardware E2E: PLC → Gateway → database → API → SCADA, product/vision/sort feedback, alarm, history, reporting và failure/recovery bằng phần cứng thật.

Mốc này chỉ bàn giao tài liệu. Chưa code adapter thật, chưa migration, chưa ghi PLC hoặc thay safety/interlock.
