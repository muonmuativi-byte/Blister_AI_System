# BLISTER HIGH-SPEED SORTING — PHASE 12 SIMULATION HANDOFF

**Ngày:** 2026-10-29 (Asia/Ho_Chi_Minh)  
**Người nhận:** Chat box “Thiết kế Web SCADA” / nhóm tích hợp PC Vision–SCADA–PLC  
**Phạm vi:** Tình trạng đã kiểm thử từ ảnh GX Works2 và log do chủ dự án cung cấp; không phải chứng nhận an toàn, nghiệm thu máy, hay xác nhận chạy High-Speed thực tế.

## 1. KẾT LUẬN QUAN TRỌNG

- **PASS trên GX Simulator2:** Chu trình một Job (Job 108, class 2) đi từ `AUTO_READY` → nhận/snapshot → `BUSY` → tạo yêu cầu Motion giả lập → DONE → hoàn tất → về READY. Theo báo cáo cuối của chủ dự án: `M650` lên ON, `D270` chuyển 10 → 20 → 0, `D200` chuyển 20 → 40 → 10.
- **Đã kiểm thử nhiều class ở mức dữ liệu/định tuyến:** Ví dụ Job 105/class 1, Job 106–108/class 2 và class 4 trong các thử nghiệm trước. **Chưa có log hoàn chỉnh chứng minh chu trình tự động nhiều Job chạy liên tiếp**, không rơi Job/không phát xung trùng.
- **KHÔNG ĐƯỢC GỌI LÀ CHẠY AUTO MÁY THẬT:** Không có bằng chứng từ các thử nghiệm mới nhất về lệnh Motion thực được QD75MH4 phát, trục X/Y/Z hoàn thành, servo READY/HOME, E-stop hay tracking băng tải/encoder.
- **Bàn giao Web SCADA: CÓ THỂ BẮT ĐẦU NGAY** để thực hiện tầng phần mềm và kiểm thử tích hợp offline / read-only. Phần chạy máy thật vẫn phải qua commissioning và nghiệm thu an toàn riêng.

## 2. PHẦN CỨNG / PHẦN MỀM ĐÃ BIẾT

- PLC Mitsubishi `Q04UDEH`.
- Module Motion Mitsubishi `QD75MH4` (trong project tại `0080:QD75MH4`; màn hình Ladder đã thấy `U8\...`).
- GX Works2, project ở ảnh mới nhất: `pr_29_Phase10.gxw`, `MAIN` khoảng 2623 steps tại thời điểm kiểm thử Phase 11B/12. Số steps thay đổi sau Rebuild; **không dùng số Step làm định danh cố định**.
- Phía PC đã từng đọc PLC vật lý thành công bằng `MC 3E Binary`, `192.168.0.10:5040/UDP` (Phase 09C read-only); từng thử **Direct Demo** PC→PLC với một Job. Đây là địa chỉ và chế độ của thử nghiệm cũ, phải kiểm tra lại trước khi tích hợp. Không mặc định PLC vật lý đang chạy chương trình GXW Phase 12 mới nhất.
- Camera/YOLO, hiệu chuẩn hệ ảnh→tọa độ máy, encoder conveyor, web SCADA: do nhóm tích hợp PC quản lý; **không tự suy đoán đã hoàn thiện**.
- Người dùng báo có FLS/RLS/DOG trên trục X,Y,Z qua QD75MH4. **Chúng không thay thế một chức năng dừng khẩn cấp/liên động an toàn đã kiểm chứng.**

## 3. DEVICE MAP — CÁC ĐỊA CHỈ ĐƯỢC QUAN SÁT

**Lưu ý:** Ý nghĩa sau đây được suy ra từ các network và kết quả kiểm thử đã cung cấp; yêu cầu kiểm tra lại toàn bộ GXW/PDF Ladder trước khi triển khai sản phẩm. Đây không phải bảng đăng ký giao thức production được ký duyệt.

| Device | Vai trò đã quan sát |
|---|---|
| `D200` | AUTO state: `0` idle trước khởi động; `10` READY; `20` BUSY; `40` DONE/finish trước khi quay lại READY |
| `M500` / `M501` | Khởi động logic AUTO mô phỏng: xung M500 qua PLS M501, chuyển `D200: 0→10` |
| `D210..D213` | Job nhận trực tiếp trên PLC: `[job_id, class_code, value_2, value_3]`; các giá trị `[108,2,100,50]` dùng trong demo. **Đơn vị/tọa độ chưa được xác nhận** |
| `M510` / `M540` / `M511` | Trigger nhận Job; M510 hoặc M540 tạo xung M511 trong Ladder đã quan sát |
| `M512` | Điều kiện snapshot nhận Job thành công trong network nhận dữ liệu |
| `D220..D223` | Snapshot 4 words của Job nhận |
| `D231` | Job ID của snapshot |
| `M520` / `M521` | Trigger hoàn tất Job giả lập; M521 là xung |
| `M522` / `M523` | Trigger acknowledge/clear Job giả lập để về READY; M523 là xung |
| `M502` | Reset logic Job (trong chế độ test); cần kiểm tra quyền thao tác production |
| `M600` | Điều kiện Job/cache hợp lệ dùng cho phân loại/routing |
| `M601` | Cờ cache/queue đầy (network kiểm thử `D1470>=4`); **logic queue production cần kiểm tra riêng** |
| `M602` | Điều kiện class từ 2 đến 4 trong network kiểm thử |
| `M603` | Điều kiện class bằng 1 trong network kiểm thử |
| `D240` | Class code của Job đang xử lý |
| `D241` | Job ID được giữ lại để đối chiếu |
| `M640` | Xung PLS tạo Motion Request; điều kiện network đã sửa để nhận class `1..4` thay vì chỉ `class=1` |
| `D260..D263` | Bản sao `[job_id, class_code, value_2, value_3]` khi M640 phát |
| `D264` | Class code giữ cho Motion Request |
| `D265` | Job ID giữ cho Motion Request |
| `M699` | **Cờ cho phép chế độ giả lập Motion trong network 2582**; KHÔNG được mặc định ON cho điều khiển sản xuất |
| `D270` | State giả lập Motion Request/Handshake: `0` idle; `10` request; `20` done/ack phase |
| `M650` | Cờ Motion Request (phụ thuộc `M699` và `D270=10` theo network được chụp) |
| `M670` / `M671` | Trigger và xung completion giả lập; **không phải chứng minh axis DONE thực tế** |
| `D1470` | Bộ đếm/chiều sâu hàng đợi được dùng để kiểm tra điều kiện full (`>=4`), theo các hình ảnh trước |
| `D1400..D1403`, `D1480`, `D1482`, `D1063`, `D1100..D1115` | Thuộc khu vực Mailbox V2/receiver, epoch/lease/commit/ACK trong thử nghiệm cũ. **Không trộn với cơ chế Direct Demo `D210..D213/M510`**; cần đối chiếu chính xác handoff protocol hiện hành trước khi gửi lệnh |

**Chưa chốt bằng chứng:** class code 1–4 ứng với OK, NG, wrong_model, hay thùng vật lý cụ thể nào; scale của tọa độ và đơn vị; giới hạn vùng làm việc; phương án xếp hàng đối tượng trên băng tải. Không suy diễn từ con số demo.

## 4. CHUỖI TEST CÓ BẰNG CHỨNG

### 4.1 PC ↔ PLC vật lý (Phase 09)

- `phase09c_plc_job_readonly.py`: đọc PLC vật lý, READ-ONLY PASS.
- GX Works2 Verify tại thời điểm thử Phase 09 cho thấy MAIN, PLC/Network, Initial Setting match (từ screenshot). **Không chứng minh project Phase 12 hiện tại đã được nạp/verify lại vào PLC thật**.
- `phase09c4_pc_to_plc_demo_job.py --send-demo`: Job 101 được snapshot thật trên PLC (`D200=20`, `D220..D223=[101,1,100,50]`, `D231=101`). Thử nghiệm **Direct Demo**, không được tuyên bố Mailbox V2 đã tích hợp end-to-end.

### 4.2 GX Simulator2 (Phase 10–12)

- Đã thử snapshot các Job và xác định class/routing với `D200=20`, `D240`, `D241`, `M600`, `M602`, `M603`.
- Từng phát hiện network tạo `PLS M640` có điều kiện `D240=K1` nên Job 108 / class 2 không tạo được `D260`. Theo hướng dẫn đã sửa thành điều kiện `D240>=K1` và `D240<=K4`, các điều kiện khác giữ nguyên.
- **Kết quả cuối do người dùng xác nhận:** Job 108/class 2, `M650=ON`; khi giả lập hoàn tất `D270=20`, `D200=40`, rồi `M522` khiến `D200=10` và `D270=0`.
- Các xung `PLS` chỉ kéo dài một scan: monitor không nhất thiết bắt được cờ ON; kiểm qua snapshot và trạng thái chuyển tiếp.

## 5. HỢP ĐỒNG TÍCH HỢP CHO WEB SCADA (CHỈ CHỐT CHO TEST)

### 5.1 Quy tắc PC Client

- Mặc định **read-only/observer**. Phân biệt rõ `SIMULATOR`, `PLC_READ_ONLY`, `PLC_ISOLATED_TEST`, `PRODUCTION`.
- Mọi job phải có **Job ID duy nhất**, class_code hợp lệ và tọa độ qua kiểm tra phạm vi, dấu, đơn vị; không tái sử dụng ID trong cửa sổ còn hiệu lực.
- Chỉ staging job mới khi PLC công bố READY và nhận được xác nhận tương ứng. `D200=10` trong Direct Demo **chưa đủ là chứng nhận production ready**.
- Không gửi Job mới khi `D200=20`, `D270!=0`, ACK/job đang pending, hoặc communication mất/timeout.
- Phải có cơ chế timeout, retry idempotent (không phát motion trùng), stale-job rejection, watchdog, reconnect recovery, phát hiện quá tải queue, logging theo Job ID/epoch.
- Trong chế độ thử isolated/direct (đã được chủ dự án kiểm chứng): PC stage 4 words `D210..D213`; dùng cạnh xung trên `M510` để gửi một Job. **Không dùng đường này tự động trên máy thật và không gán vào luồng Mailbox V2 nếu chưa tái đối chiếu firmware/Ladder.**
- Không ghi vào Y, QD75 buffer, tham số servo/motion, `D270`, hoặc trực tiếp giả lập `M670/M699` từ Web SCADA production.

### 5.2 Dữ liệu UI nên hiển thị

`PLC connected`, `CPU RUN/STOP`, `Auto State D200`, `Active Job ID D231`, `Active Class D240`, `Incoming Job ID D210`, `Snapshot D220..D223`, `Motion Stage D270`, `Motion Request M650`, `Full/overflow M601` và thông báo lỗi/timeout/ACK của giao thức chính thức.

Các số trạng thái là **giá trị kỹ thuật thô** cho đến khi thống nhất protocol chính thức; UI phải hiển thị “simulation” khi dùng giá trị giả lập. Tuyệt đối không hiển thị “pick complete” khi mới có `M670` giả.

## 6. PHASE 12 — TRẠNG THÁI NGHIỆM THU

| Hạng mục | Trạng thái tại thời điểm bàn giao |
|---|---|
| Snapshot một Job | **PASS** (simulation; từng test riêng physical direct demo Phase 09) |
| Class 1–4 vào logic phát request | **Đã sửa điều kiện; Job 108/class 2 đã PASS** |
| Copy payload sang D260..D265 | **PASS theo chuỗi kiểm thử người dùng báo và request ON**; cần lưu log/ảnh đủ cả 6 words để đối chiếu lâu dài |
| Request→DONE→CLEAR→READY cho một Job | **PASS GX Simulator2** |
| 2–10 Job liên tiếp không duplicate/drop/stale | **CHƯA CÓ BẰNG CHỨNG** |
| Error/timeout/servo fault/recover | **CHƯA CÓ BẰNG CHỨNG** |
| PC Web SCADA→Mailbox V2→logic Phase12 end-to-end | **CHƯA CÓ BẰNG CHỨNG** |
| Motion XYZ/QD75MH4 thực tế và phản hồi DONE thực | **CHƯA KIỂM CHỨNG** |
| Camera/YOLO + Calibration + Encoder tracking + conveyor chạy liên tục | **CHƯA KIỂM CHỨNG END-TO-END** |
| Bảo vệ người vận hành/khẩn cấp/khóa liên động | **CHƯA NGHIỆM THU** |
| Tốc độ High-Speed (throughput, accuracy, reject rate, độ trễ) | **CHƯA CÓ SỐ LIỆU THỰC NGHIỆM** |

### Kiểm thử nhanh còn lại trong Simulator (không liên quan chuyển động thực)

1. Chạy hai Job *liên tiếp*, ví dụ `109/class 1` rồi `110/class 4`, mỗi lần xác nhận READY và snapshot đúng trước khi gửi Job kế tiếp. Ghi rõ `D200`, `D231`, `D240`, `D260..D265`, `D270` ở từng mốc.
2. Chạy class không hợp lệ (`0`, `5`) để xác nhận không phát `M650` và UI báo rejection (logic lỗi phải được audit trước).
3. Kiểm tra khi request chưa DONE mà nhận tiếp job mới: phải không ghi đè active request và không sinh chuyển động trùng.
4. Kiểm thử timeout/communication drop và reset/restart: không được tự phát lại Motion Request còn dang dở sau khi kết nối lại.

**Chỉ khi các điều kiện trên PASS mới gọi là “Phase 12 Simulation Acceptance” đầy đủ; máy chạy thật là một mốc nghiệm thu tách biệt.**

## 7. GATE TRƯỚC KHI CHẠY AUTO MÁY THẬT

**Tuyệt đối không dùng `M699/M670` giả để xác nhận hoàn tất trục thật.** Kiểm tra bản GXW/parameters thực tế đang chạy, ánh xạ start/status/DONE/error trên QD75MH4 và từng trục, homing, stroke/limits, vùng an toàn, trục Z/đầu gắp, trục đang di chuyển khi conveyor chạy, va chạm, mất điện, mất kết nối, chống phát lệnh trùng. Test thử với tốc độ thấp và kỹ thuật viên tại hiện trường sau khi liên động an toàn đã nghiệm thu.

**An toàn đang CHƯA PASS:** Người dùng thông báo `Pr.82=1: Invalid` và có FLS/RLS/DOG trên mỗi trục. Theo tài liệu chính hãng Mitsubishi, `Pr.82=1` vô hiệu chức năng forced stop của module; hãng yêu cầu mạch an toàn độc lập và sử dụng forced stop (EMI) của servo amplifier. FLS/RLS/DOG không chứng minh đã có emergency stop độc lập. Không hoãn mục này tới *sau* khi chạy AUTO thực tế.

**Nguồn kỹ thuật:** Mitsubishi Electric — `QD75MH Positioning Module User's Manual (Details)`, phần 12.4.5, trang 12-39: https://www.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300117/ib0300117b.pdf

## 8. VIỆC CẦN LÀM NGAY SAU BÀN GIAO

**Chat box Thiết kế Web SCADA:**
1. Nạp bộ context này; yêu cầu bản `.gxw` cuối cùng và PDF Ladder có đủ network/state, thêm tài liệu giao thức Mailbox V2 trước khi kết nối write.
2. Đối chiếu protocol chính thức với cả Direct Demo và Mailbox V2; thống nhất một source-of-truth về COMMIT/ACK, epoch, lease, timeout, endian, data types, job ID và quyền ghi.
3. Tạo dashboard read-only trước; tích hợp camera detections và Job builder; tách simulation backend khỏi physical backend. Không triển khai thao tác run servo từ web.
4. Cùng PLC specialist thiết kế acceptance test cho pipeline multi-job, logging và lỗi; tạo báo cáo PASS/FAIL dựa trên dữ liệu thật, không tự sinh số đo.

**PLC/Motion specialist:** Hoàn thiện những mục còn thiếu ở phần 6, kiểm tra mạng/parameters, real feedback trục, liên động an toàn, rồi thử commissioning có kiểm soát.

## 9. THÔNG ĐIỆP NGẮN ĐỂ BẮT ĐẦU CHAT BOX WEB SCADA

> Tôi bàn giao tiến độ Phase 12 logic của PLC Mitsubishi Q04UDEH + QD75MH4 trong hệ thống phân loại vỉ thuốc High-Speed. Chu trình một Job 108/class 2 đã PASS trên GX Simulator2 (D200: 10→20→40→10; D270: 0→10→20→0; M650 ON ở giai đoạn Request). Hãy dùng tài liệu bàn giao đính kèm làm cơ sở, **không kết luận máy đã chạy AUTO thực tế**. Trước tiên phân tích sự khác biệt giữa Direct Demo D210–D213/M510 và Mailbox V2 trong code hiện tại, thiết lập mapping nhận Job, trạng thái và ACK cho Web SCADA, thiết kế test end-to-end trên simulator/read-only. Không gửi lệnh Motion thật hay giả mạo DONE. Hãy yêu cầu file GXW/PDF Ladder và tài liệu handoff protocol trước khi cho phép PLC write.
