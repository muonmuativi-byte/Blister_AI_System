# Trạng Thái Hệ Thống Hiện Tại (Cập Nhật Cho Báo Cáo ĐATN)

**Ngày chốt trạng thái:** `2026-11-25`  
**Phạm vi tài liệu:** Cập nhật đầy đủ toàn bộ kiến trúc, phần cứng, phần mềm, kết quả kiểm chứng thực tế và các giới hạn tồn tại từ sau bản đóng băng `2026-10-23` trong [BLISTER_AI_SYSTEM_DATN_MASTER.md](file:///D:/Blister_AI_System/Documentation/DATN/BLISTER_AI_SYSTEM_DATN_MASTER.md) đến trạng thái vận hành hiện tại ngày `2026-11-25`.  
**Nguyên tắc phân tầng bằng chứng (bắt buộc giữ khi viết báo cáo):**
- **[VERIFIED_BY_RUN / TEST]:** Đo trực tiếp từ mã nguồn đang chạy, log runtime, hoặc test tự động.
- **[OPERATOR_CONFIRMED]:** Được người vận hành kiểm chứng trực tiếp trên phần cứng máy thật (`Q04UDEH`, băng tải, robot 3 trục, camera Basler).
- **[IN_TUNING / DESIGN / NOT_COMPLETED]:** Đang tinh chỉnh hoặc mới dừng ở mức thiết kế/chưa nghiệm thu — tuyệt đối không ghi thành "đã hoàn thành".

---

## 1. Bước Nhảy Lớn Nhất Từ 2026-10-23 Đến 2026-11-25

Nếu ở bản master `2026-10-23` hệ thống mới dừng ở mức **Vision Standalone + Web SCADA Simulation + Prototype Read-Only MC UDP / Mailbox**, thì đến `2026-11-25`, hệ thống đã hoàn thành nâng cấp sang **vận hành Fly-Pick Đồng Tốc Tích Hợp Thực Tế (Camera Basler – Vision AI – Auto Daemon – PLC Mitsubishi Q04UDEH / QD75MH4 – Băng tải Encoder – HMI GOT – Web SCADA / PostgreSQL)**:

1. **Đã chuyển từ chỉ đọc sang chu trình Fly-Pick & Sorting 3 Box thật** trên bộ điều khiển `Q04UDEH` + module servo `QD75MH4` (`0080:QD75MH4`).
2. **Đã triển khai chu trình mới `WAITPICK` (`MAIN2026_SNAPPICK_WAITPICK.csv`)**: sau khi nhả vỉ vào `Box 1/2/3`, Robot tự động rút về đứng chờ trên cao tại Điểm Gắp (`X=130.0 mm`, `Y=78.4456 mm`, `Z=14.0 mm` tại `Data No.2`), thay vì đứng ở tận Box và phải hạ trục Z từ `0.0 mm`, giúp rút ngắn chu kỳ xuống `~3.0 giây/vỉ` (`2000 mm/min`).
3. **Đã hoàn thiện `Auto Daemon` điều khiển tốc độ cao (`scripts/run_flypick_auto_daemon.py`)**:
   - Độc lập 2 hàng đợi (**Dual-Queue**): vỉ Đạt (`10/10` `pocket_ok`) **trôi thẳng** hết băng tải (`510 mm`); chỉ vỉ Lỗi (`Box 1/2/3`) mới kích hoạt Robot gắp đuổi.
   - Đọc động tốc độ băng tải trực tiếp từ thanh ghi HMI/PLC `D58` (`100 counts = 1 mm/min`).
   - Đọc Encoder trục băng tải (`Axis #4`, `D400` 32-bit, `10,733.34 pulses/mm`), vòng quét `~100 Hz` lúc Robot đang bay.
   - Bù tọa độ ngang trục Y cho cụm **2 đầu hút song song** quanh tâm chuẩn `78.4456 mm` kèm công thức động học bù thời gian chạy ngang (`Acc/Dec 50 ms`).
   - Tách riêng hiệu chuẩn cho từng trạng thái xuất phát: `[W]/[S]` cự ly cơ khí `374.0 mm` (đang đặt offset `-6.0 mm` = `368.0 mm`), `[Z]/[C]` Lead Time từ `HOME` (`0.958s`), `[Q]/[E]` Lead Time từ `PICK_WAIT` (`0.245s`).
4. **Đã nối thông chuỗi Web SCADA + PostgreSQL + Desktop Launcher một chạm (`RUN_BLISTER_SYSTEM.py`)**.

---

## 2. Kiến Trúc Hai Tầng Hiện Hữu (Điểm Cần Giải Trình Rõ Trong Báo Cáo)

Trong mã nguồn hiện tại tồn tại **song song 2 đường giao tiếp PLC/SCADA** phản ánh đúng tiến trình phát triển thực tế của đồ án:

1. **Tầng Kiến Trúc Tham Chiếu & Safety Guards (`gateway/`, `backend/production_control.py`, `START_BLISTER_SYSTEM.ps1`):**
   - Duy trì cờ bảo vệ trong `.runtime/system_launcher/active.json` (`plc_write_enabled=false`, `auto_motion_enabled=false`, `mailbox_production_enabled=false`), giao thức `80-word` / `Mailbox V2` yêu cầu lease/ACK/CRC cho bài toán an toàn công nghiệp tổng quát.
2. **Tầng Thực Thi Công Nghiệp Thời Gian Thực (`scripts/run_flypick_auto_daemon.py` + `scripts/scada_bridge.py` + `backend/auto_control.py`):**
   - Giao tiếp trực tiếp với `Q04UDEH` tại `192.168.0.10:5040` bằng **MC Protocol 3E Frame UDP** để đạt độ trễ thấp khi đón vỉ đang chạy (`D400` Encoder, `D200` sequencer, `D210/D212/D214` tọa độ gắp & mã Box, `M510` phóng Robot, `M511..M514` xung đếm sản lượng lên HMI, `D302..D304` & `D310..D319` Word Lamp 10 pocket).
   - `scripts/scada_bridge.py` đồng bộ trực tiếp phiên chạy (`machine_runs`, `product_events`, `kpi_snapshots`) vào **PostgreSQL** qua `database/repository.py` và xuất file telemetry `.runtime/canonical_runtime/flypick_live.json`.
   - `backend/auto_control.py` cung cấp API `/auto-control/daemon-status`, `/auto-control/start` (`M500`), `/auto-control/stop` (`M502`), `/auto-control/reset-track` (`reset_track.request`) có xác thực `require_user` cho giao diện Web SCADA (`dashboard/dashboard.js`).

> **Gợi ý trình bày trong luận văn:** Hãy mô tả rõ tầng (1) là khung an toàn/mô phỏng nền tảng đã xây dựng từ giai đoạn đầu, còn tầng (2) là nhánh điều khiển thời gian thực chuyên biệt (`Fast-Path UDP Daemon`) được phát triển để đáp ứng ràng buộc thời gian thực của bài toán High-Speed Fly-Pick, đồng thời phân tích giới hạn bảo mật/an toàn còn thiếu của nhánh này (Mục 5.6 bên dưới).

---

## 3. Thông Số Kỹ Thuật & Phần Cứng Đang Vận Hành (Đã Đọc Trực Tiếp Từ Code & PLC Export)

### 3.1. Phần Cứng & PLC (`Q04UDEH` + `0080:QD75MH4`)
- **File dự án PLC:** `D:\PLC\Final_AUTO_Integration\Pr_11_11MAIN.gxw` (`1,185 Step` — xác nhận qua màn hình GX Works2 của nhóm), chương trình Ladder active: `MAIN2026_SNAPPICK_WAITPICK.csv` (`559` dòng).
- **Thông số 4 trục trên `QD75MH4` (`[VERIFIED_BY_RUN]` từ code & GX Works2 screenshot):**
  - **Axis #1 (Trục X dọc băng tải):** Điểm gắp `Point 5` cố định `X = 130.0 mm`, tốc độ `20,000 mm/min`.
  - **Axis #2 (Trục Y ngang băng tải):** Tâm chuẩn `Point 5` = `78.4456 mm` (`78445.6 um`), tốc độ `20,000 mm/min`, `Acc/Dec = 50 ms` (`0:50`, gia tốc tương đương `6,666.67 mm/s²`). Bù động từ `648.0 px` theo `0.0772 mm/px`, giới hạn mềm `55.0..105.0 mm`.
  - **Axis #3 (Trục Z nâng/hạ đầu hút chân không):**
    - `Data No.1 (ERROR_RESET)` = `0.0 um` (`0.0 mm`, `5,000 mm/min`, `Acc/Dec 50 ms`).
    - `Data No.2 (Z_UP)` = `14,000.0 um` (`14.0 mm`, `6,000 mm/min`, `Acc/Dec 50 ms`) — vị trí đứng chờ trên băng tải giúp rút ngắn hành trình hạ.
    - `Data No.3 (Z_DOWN)` = `34,000.0 um` (`34.0 mm`, `6,000 mm/min`, `Acc/Dec 50 ms`) — mặt hút chạm vỉ.
  - **Axis #4 (Encoder băng tải):** Đọc qua `D400` (32-bit), tỉ số quy đổi `10,733.34 pulses/mm`; chiều dài băng tải tới đầu ra `510.0 mm`.
- **Các sửa lỗi PLC quan trọng gần đây (`2026-11-23`):**
  1. Bổ sung chốt `SET M125` ở `STATE 40` để `OUT T1 K2` đếm tin cậy và chuyển tiếp `STATE 40 -> 50 -> 55`, chấm dứt tình trạng treo `D200 = 40` phải đợi Watchdog `3.6s`.
  2. Gỡ khối `LD SM403` ghi đè `D34/D36/D38 -> U8\G2016/G8016/G14016` (đưa về các bit chạy tay `M11/M12/M13`), khắc phục triệt để lỗi `Data No.2` trục Z luôn bị kéo về `0.0 mm` ngoài máy thật.
  3. Bỏ qua cưỡng bức `MOV K55 D200` khi mới `AUTO START`, giữ Robot tại `HOME (D200 = 10)` khi bấm `ON` và tự động quay về `HOME` qua `M16` sau `10s` không có phôi lỗi.

### 3.2. Tầng Vision AI (`vision/standalone_session.py`, `vision/model_profiles.py`, `vision/tracking.py`)
- **Camera:** Basler GigE (Serial `22452240`), cấu hình cứng **`Mono8 1280x960`** (`GRAY2BGR` sang 3 kênh xám), chính sách đọc **`GrabStrategy_LatestImageOnly`** để không tích tụ backlog khung hình.
- **Model đang chạy:** `D:\Blister_AI_System\models\best.pt` (`5.24 MB`, kiến trúc gốc `yolo26n.pt`, `task="detect"`, `imgsz=960`, `conf=0.40`, chạy trên **`device="cpu"`**).
- **5 lớp đối tượng (`V1_BLISTER_POCKET`):** `blister_full (0)`, `blister_partial (1)`, `pocket_empty (2)`, `pocket_ok (3)`, `pocket_wrong (4)`.
- **Quy tắc gộp pocket & tracking:**
  - `group_pockets()` yêu cầu toàn bộ 4 biên bbox của mỗi pocket phải **nằm hoàn toàn bên trong** bbox vỉ cha (`a <= x1 and b <= y1 and x2 <= c and y2 <= d`).
  - Tracker `MultiObjectTracker` với `expiry_s = 0.9s`, `recovery_grace_s = 0.3s`, `edge_recovery_grace_s = 0.45s`, `gate_px = 100.0 px`, `confirm_hits = 2`.
- **Phân loại 3 Box (`scripts/run_flypick_auto_daemon.py`):**
  - `pocket_wrong > 0` $\rightarrow$ **Box 2** (`VỈ SAI`).
  - `pocket_empty >= 8` hoặc `(pocket_ok == 0 and pocket_empty > 0)` $\rightarrow$ **Box 3** (`VỈ RỖNG`).
  - `blister_partial` hoặc `total_pockets_found < 10` $\rightarrow$ **Box 3** (`VỈ BỂ / GÃY`).
  - `pocket_empty > 0` $\rightarrow$ **Box 1** (`VỈ THIẾU`).
  - `pocket_ok == 10` $\rightarrow$ **Đạt** (cho trôi thẳng qua cuối băng tải, không gắp).

---

## 4. Số Liệu Thực Nghiệm Đã Ghi Nhận (Tính Đến 2026-11-25)

1. **Hiệu năng Vision đo trực tiếp trên phiên chạy `run-20261123T120240782650Z` (`BASLER LIVE`, CPU):**
   - Tổng số frame xử lý: **`3,996` frames**.
   - Tốc độ thu từ Camera (`capture_fps`): **`31.79 FPS`**.
   - Độ trễ suy luận trung bình (`inference_ms`): **`111.2 ms/frame`** (tốc độ suy luận AI **`9.05 FPS`** trên CPU ở `imgsz=960`).
   - Số block bị bỏ qua có chủ đích bởi `LatestImageOnly`: **`11,341`** (đánh đổi FPS để giảm tuổi frame khi chạy CPU).
2. **Thông số hiệu chuẩn đang lưu trong `.runtime/canonical_runtime/flypick_calibration.json` (`[VERIFIED_BY_RUN]`):**
   - `distance_offset_mm`: **`-6.0 mm`** (Cự ly đón hiệu dụng = `374.0 - 6.0 = 368.0 mm`).
   - `y_bias_mm`: **`0.0 mm`** (Tâm Y = `78.4456 mm`).
   - `home_lead_s`: **`0.958 s`**.
   - `waitpick_lead_s`: **`0.245 s`**.
   - Chế độ `AUTO_ADAPTIVE_ENABLED = False` (khóa cố định thông số tay qua phím nóng `[W/S]`, `[A/D]`, `[Z/C]`, `[Q/E]`, không để AI tự sửa giữa chừng).
3. **Kết quả chạy băng tải thật ở `2000 mm/min` (`[OPERATOR_CONFIRMED]`):**
   - Chu trình `SNAPPICK` trước đó đạt **5/5 vỉ liên tiếp** vào Box 1; sau khi chuyển sang `WAITPICK` + đồng bộ `Acc/Dec = 50 ms`, người vận hành xác nhận hệ thống đã gắp chuẩn xác và ổn định quanh mốc `waitpick_lead_s = 0.245s` (`2026-11-23`), rút chu kỳ gắp còn ~`3.0 giây/vỉ`.
4. **Dữ liệu thử nghiệm bước đầu ở `3000 mm/min` (`.runtime/canonical_runtime/flypick_live.json`, `2026-11-23T12:10:13Z`):**
   - Phiên thử `7` vỉ: **`total = 7, ok_pass = 1, box_1_partial = 3, box_2_wrong = 3, box_3_empty = 0, missed = 0`**.
   - Sai số đón đầu ở nhịp mẫu cuối (`PICK_WAIT`, `lead_time = 0.277s` = `0.245 + 0.032` bù Y): **`pos_error_mm = +3.26 mm`** (gợi ý tăng `waitpick_lead_s` lên khoảng `0.310s`).
5. **Kiểm thử phần mềm tự động & tối ưu bộ nhớ (`2026-11-25`):**
   - Đã dọn dẹp log phiên cũ/bản backup dư thừa (`~22.48 GB` $\rightarrow$ **`~7.25 GB`**, giải phóng **`15.23 GB`** không làm ảnh hưởng code và môi trường chạy thật).

---

## 5. Các Hạng Mục Đang Thực Hiện Song Song / Chưa Hoàn Thành (Phải Nêu Rõ Trong Luận Văn)

1. **Dataset & Model Vision mới (Đang tái tạo):** Model `best.pt` hiện tại (`2026-10-20`) vẫn hay lỗi ở cấp độ pocket (đè box hoặc lọt pocket ra ngoài biên vỉ cha gây `<10` pockets) và chưa có báo cáo đánh giá tách biệt trên tập Test độc lập (`mAP@50`, Precision/Recall từng lớp).
2. **Hiệu chuẩn đa tốc độ (`3000 / 3500 / 4000 / 5000 mm/min`):** Chưa chốt xong bảng Lead Time theo từng dải tốc độ cao trên máy thật (hiện mới có 1 mẫu thử `3000 mm/min` lệch `+3.26 mm`, chưa tinh chỉnh).
3. **Cơ khí đầu hút chân không:** Đã ghi nhận thực tế khi gắp liên tục hoặc va chạm pocket khiến núm hút cao su mềm bị nghiêng/cong dẫn tới trượt tâm hút ở các vỉ sau (đang gia cố lõi ống PU cứng hơn bên trong). Chưa có cảm biến áp suất/chân không phản hồi (vacuum confirmation switch) để xác nhận vỉ thực sự đã dính lên đầu hút.
4. **3D Digital Twin (`dashboard/index.html`):** Trang `DIGITAL TWIN (S-DT-01)` trên Web SCADA hiện là khung giao diện giữ chỗ (`placeholder`), chưa dựng mô hình 3D động bám trạng thái PLC/Vision thời gian thực.
5. **Đo kiểm Jitter bằng FPGA:** Mới dừng ở tài liệu quy hoạch `Documentation/FPGA_JITTER_ANALYZER_MASTER_PLAN.md`, chưa triển khai thực tế phần cứng/HDL.
6. **An toàn & Xác nhận lệnh Supervisory:** Nhánh `Auto Daemon` đang gửi lệnh ghi trực tiếp MC UDP (`D210`, `M510`, `M14`, `Y0`) và `Web /auto-control` phát xung `M500/M502`; chưa hợp nhất lại hoàn chỉnh với kiến trúc Mailbox CRC/Lease ở `gateway/plc/result_mailbox.py` và chưa có phản hồi xác nhận đóng vòng cơ học của trục Z/hút ngoài các trạng thái `D200` + timeout Watchdog.
