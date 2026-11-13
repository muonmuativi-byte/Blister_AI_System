# BLISTER AI SYSTEM — ĐẶC TẢ V3: VISION STANDALONE + WEB SCADA + PHÂN LOẠI BĂNG TẢI LIÊN TỤC

> **Phiên bản:** V3 · 14/10/2026  
> **Dự án:** Thiết kế và điều khiển hệ thống phân loại vỉ thuốc tốc độ cao sử dụng thị giác máy  
> **Project root:** `D:\Blister_AI_System`  
> **Nơi tiếp nhận:** Chat **“Thiết kế Web SCADA”**, đồng thời làm tài liệu bàn giao cho Codex/Work khi cần  
> **Trạng thái:** **ĐẶC TẢ/QUYẾT ĐỊNH THIẾT KẾ — CHƯA ĐƯỢC PHÉP SỬA CODE**. Chỉ triển khai khi phần OpenCV đã hoàn tất và chủ dự án duyệt kế hoạch thay đổi sau audit repo.
>
> **Phạm vi kế thừa:** Tài liệu này **thay thế V2** và giữ nguyên các yêu cầu nền tảng của V1/V2: một entrypoint `.py`, hai view `SIMPLE`/`FULL`, một lõi Vision dùng chung với Web SCADA, chế độ test/live tách biệt, không chiếm Camera/PLC trùng lặp. Các câu trả lời mới ở phần 1 có quyền ưu tiên hơn những phương án đang để mở ở V2.

---

## 1. BA QUYẾT ĐỊNH MỚI ĐÃ ĐƯỢC NGƯỜI PHÁT TRIỂN CHỐT

### 1.1. Băng tải vận hành liên tục — **ĐÃ CHỐT**

- Trong chu kỳ phân loại bình thường, **băng tải chạy liên tục, không dừng khi camera nhận dạng hoặc khi một vỉ được phân loại**.
- **Không dùng kiến trúc stop-and-pick** của đồ án Press-Fit làm kiến trúc điều khiển chính.
- Phải thiết kế cho **moving conveyor**: đồng bộ thời điểm chụp, vị trí từng vỉ và tác động của cơ cấu phân loại; đo độ trễ tổng và kiểm tra deadline theo tốc độ băng tải.
- Nên ưu tiên **encoder băng tải/position-based tracking** nếu có thể tích hợp. Nếu chưa có encoder, phải xác minh giải pháp khác bằng đo thực nghiệm; **không được mặc định công thức vận tốc × thời gian là đủ chính xác cho high-speed**.
- “Chạy liên tục” mô tả **chu kỳ bình thường**; khi E-stop, liên động an toàn hoặc lỗi nghiêm trọng, PLC/phần cứng vẫn phải có khả năng đưa máy về trạng thái an toàn (có thể yêu cầu dừng băng tải). Không hiểu thành “tuyệt đối không được dừng trong mọi tình huống”.

### 1.2. Python độc lập hỗ trợ **AI TEST** và **PLC LIVE** — **ĐÃ CHỐT**

| Chế độ | Được phép làm | Giới hạn bắt buộc |
|---|---|---|
| **AI TEST** (mặc định) | Chạy Camera Basler, OpenCV, YOLO, hiệu chuẩn, ROI, tracking, mô phỏng phân luồng, tính toán điểm/timing; hiển thị SIMPLE hoặc FULL; có thể chạy với nguồn hình/video nếu repo hỗ trợ | **Không gửi lệnh điều khiển actuator thật**, không tự chuyển băng tải/servo sang RUN, không ghi device PLC điều khiển; mọi dữ liệu mô phỏng ghi nhãn rõ `SIMULATED` |
| **PLC LIVE** (kích hoạt có chủ đích) | Dùng cùng lõi nhận diện/track, liên lạc PLC qua giao thức được xác minh và gửi mục tiêu/đích phân loại theo giao thức đã duyệt | Phải có xác nhận chế độ, kiểm tra PLC ready/interlock, xác minh Device Map và quyền PLC writer; PLC là bên quyết định và thực hiện motion; có timeout, ACK, từ chối dữ liệu stale và cơ chế fail-safe |

**Chú ý:** `AI TEST`/`PLC LIVE` là **chế độ điều khiển**, còn `SIMPLE`/`FULL` là **chế độ hiển thị**. Người dùng có thể ghép `AI TEST + FULL` hoặc `PLC LIVE + SIMPLE`; đổi view **không được tự đổi chế độ điều khiển**.

### 1.3. Định tuyến bốn lớp sản phẩm — **ĐÃ CHỐT**

| Kết quả AI | Tuyến xử lý/đích đến | Nguyên tắc |
|---|---|---|
| `MISSING` | **BOX 1 — MISSING** | Phân riêng vỉ thiếu thuốc |
| `BROKEN` | **BOX 2 — BROKEN** | Phân riêng vỉ có thuốc/vỉ hỏng |
| `WRONG_MODEL` | **BOX 3 — WRONG_MODEL** | Phân riêng vỉ sai mẫu |
| `OK` | **Đi thẳng đến CUỐI BĂNG TẢI** | Không chuyển vào ba box lỗi; đây là tuyến PASS |

- **Ba box là ba đích vật lý riêng**; chưa chốt vị trí, thứ tự dọc băng tải, khoảng cách hoặc cơ cấu chuyển vỉ vào box. Tên `BOX 1/2/3` ở đây là **nhãn logic**, không khẳng định thứ tự lắp đặt thực tế.
- `OK` **không có lệnh gắp/đẩy lỗi**, tiếp tục trôi tới cuối băng tải.
- `UNKNOWN`, `LOW_CONFIDENCE`, không đọc được hình, nhiều lớp xung đột, mất tracking hoặc mất liên lạc: **KHÔNG được mặc định thành OK**. Chính sách xử lý sản phẩm không chắc chắn cần chủ dự án phê duyệt; ưu tiên giữ rủi ro lọt lỗi ở mức thấp. Nếu chưa có cơ cấu loại riêng, phải cảnh báo và dùng giải pháp an toàn đã được thiết kế.
- Các giá trị `Class_ID` trong bảng **không được suy ra từ thứ tự liệt kê**; phải đọc đúng `data.yaml`/model thực tế trước khi ánh xạ qua PLC.

---

## 2. MỤC TIÊU KẾT QUẢ CUỐI CÙNG

Sau khi hoàn thiện OpenCV và sau khi được phép triển khai:

1. Có **một file khởi động mỏng**, ví dụ `run_vision.py`, nằm trong dự án `D:\Blister_AI_System`; người dùng chỉ cần một thao tác RUN / một lệnh phù hợp môi trường để mở chương trình vision độc lập. File này **gọi các module dùng chung**, không sao chép toàn bộ code vào một file khổng lồ.
2. Cùng một launcher hỗ trợ **hai UI OpenCV**:
   - **SIMPLE:** ảnh camera lớn, YOLO bbox/class/confidence, `Object_ID`, ROI/tracking cơ bản và thông số tối thiểu.
   - **FULL:** giao diện dashboard công nghiệp riêng cho **Blister AI**, đầy đủ camera, 4 tuyến phân loại, tracking, PLC, chất lượng, vận hành và chỉ số high-speed.
3. Chuyển `SIMPLE ↔ FULL` ngay trong lúc chạy (đề xuất phím `V` hoặc `Tab`, chốt phím sau), **không restart Basler, không reload YOLO, không reset request/ACK hoặc tracking**.
4. Web SCADA đang có tại dự án nhận **cùng một dữ liệu từ một Vision Engine**, không viết YOLO/calibration/PLC lần thứ hai.
5. Nếu UI Python và Web SCADA mở đồng thời thì một nơi là **owner** Camera/AI và có tối đa **một PLC writer**; UI còn lại chỉ subscribe/attach. Cách IPC/API/service phải chọn sau khi kiểm tra repo thật.
6. Hướng tới chạy dài hạn, đo được timing và thống kê năng suất thực, không chỉ demo nhận diện một frame.

**Điểm khác đồ án tham khảo:** `Final.py` là tham chiếu cách kết nối Basler–YOLO–PLC và quan sát trạng thái; dự án này cần **conveyor tracking nhiều vỉ, router 4 luồng (3 reject + 1 pass), một Vision Engine dùng chung với Web SCADA**. Không copy `Final.py`, dashboard, ROI X85, địa chỉ M204/M205/M208/D200 hoặc công thức servo của họ.

---

## 3. HIỂU ĐÚNG PHẠM VI PHẦN CỨNG / NHỮNG GÌ CHƯA XÁC MINH

### 3.1. Thông tin đã biết từ quá trình thảo luận

- Dự án phần mềm: `D:\Blister_AI_System` với các khu vực đã được nhắc tới như `core`, `backend`, `dashboard`, `database`, `scripts`, `Documentation`, `ai_agent`.
- Đã có trao đổi về backend FastAPI, Web SCADA và launcher `scripts/start_scada_backend.ps1`.
- PLC Mitsubishi **Q04UDEH**; người phát triển đang học GX Works2, điều khiển chuyển động/Pick & Place.
- Camera Basler + YOLO + OpenCV và bốn lớp chất lượng là thành phần dự án.
- Có các file bối cảnh như `AGENTS.md`, `PROJECT_CONTEXT.md`; **phải đọc bản đang có trong repo**, không dựa vào sơ đồ phỏng đoán trong tài liệu này.

### 3.2. Các thông tin cần kiểm tra hoặc quyết định trong giai đoạn thiết kế

- **Cơ cấu phân loại 3 box:** tay gắp/robot gắp khi vỉ **đang chuyển động**, hay xi lanh/gạt/air-jet/diverter tại ba vị trí? Đây là **một câu hỏi quan trọng vẫn mở**. Không tự mặc định theo tên Pick & Place rằng tất cả sản phẩm lỗi đều được gắp bởi robot.
- Sơ đồ thực tế: vị trí Camera, ba cơ cấu/box, điểm cuối băng tải, kích thước vỉ, khoảng cách tối thiểu giữa các vỉ, số vỉ có thể xuất hiện cùng khung hình.
- Có encoder hay không; tỷ lệ xung/mm, tốc độ thực, độ trượt băng, ảnh hưởng quán tính, trường hợp dừng do safety.
- PLC Device Map, ladder/state machine, module định vị, thông số servo/stepper, thời gian tác động cơ cấu, I/O cảm biến xác nhận, handshake hiện hữu.
- Camera model thực dùng; ảnh phân giải, exposure, trigger mode, chiếu sáng, mount, homography và hệ tọa độ robot.
- Model YOLO hiện hành và ánh xạ class từ dữ liệu huấn luyện; trường hợp một vỉ có nhiều lỗi cùng lúc.
- Phương thức khởi động/dừng của backend/Web, quy trình deploy hiện tại và quyền truy cập PLC.

**Không được biến các mục chưa xác minh thành giả định thực tế hoặc cam kết hiệu năng.**

---

## 4. KIẾN TRÚC KỸ THUẬT ĐỀ XUẤT — MỘT NGUỒN SỰ THẬT

```text
        BĂNG TẢI CHẠY LIÊN TỤC
                     |
       [ BASLER CAMERA ]            [ ENCODER / SPEED FEEDBACK? ]
              |                              |
              v                              v
      +-------------------------------------------------+
      |             SHARED VISION ENGINE                |
      | Camera -> OpenCV -> YOLO -> Calibration          |
      | -> Object Track(ID) -> Position/Time Prediction  |
      | -> Quality/Route Decision -> Event Publication   |
      +--------------------+----------------------------+
                           |
              Canonical Frame + Result + Events
                           |
           +---------------+-------------------+
           |               |                   |
           v               v                   v
     Python UI         FastAPI/Web        PLC Gateway
   SIMPLE / FULL       SCADA client       (ONE WRITER)
      read/view          read/view              |
                                              v
                                    MITSUBISHI PLC
                                    motion & interlocks
                                              |
                         +--------------------+----------------------+
                         |                    |                      |
                        BOX 1                BOX 2                  BOX 3
                       MISSING              BROKEN                WRONG_MODEL

          OK (không reject) -----------------> CUỐI BĂNG TẢI
```

- **Data Plane:** frame, detection, track, class, confidence, world coordinate, encoder position/timestamp, route, queue, ACK và event.
- **Control Plane:** quyền ghi PLC, live enable, handshake, liên động, timeout, phản hồi trạng thái, thông báo lỗi.
- **Presentation:** OpenCV SIMPLE, OpenCV FULL và Web SCADA chỉ trình bày dữ liệu/cho phép những thao tác được phân quyền. Không mỗi nơi tự chạy inference/điều khiển một phiên riêng.
- Engine có thể là service/process độc lập hoặc module nằm trong tiến trình chính. **Chỉ chốt thiết kế sau audit repo và đánh giá cách chạy đồng thời**.

### 4.1. Quy tắc một camera / một writer

- Không có hai `pypylon.InstantCamera()` độc lập cùng chiếm thiết bị vật lý.
- Không load cùng YOLO model hai lần chỉ vì người dùng mở thêm một UI (trừ khi có lý do kỹ thuật và được duyệt).
- PLC live chỉ nhận lệnh từ **một PLC writer được cấp quyền**; backend/standalone không đồng thời ghi các device điều khiển.
- Chạy `run_vision.py` khi engine đã hoạt động: launcher phải **attach** hoặc báo trạng thái rõ ràng, **không tự chiếm camera và PLC lần hai**.
- Tắt standalone viewer không được tùy ý tắt engine đang phục vụ Web/PLC; quy tắc shutdown và takeover cần được xác định rõ.

### 4.2. Quy tắc an toàn

- Chạy file Python **không được tự bật động cơ/băng tải**. `PLC LIVE` chỉ trao đổi và yêu cầu phân loại khi PLC đã thỏa điều kiện sẵn sàng; việc cho phép máy chạy theo mạch vận hành đã phê duyệt.
- E-stop và interlock phải thuộc thiết kế an toàn PLC/phần cứng; kết nối Python/Web **không phải một tầng safety đáng tin cậy**.
- Không tự ý thay Device Map PLC do thầy hướng dẫn đã định; ví dụ địa chỉ từ Press-Fit không phải mapping của dự án vỉ thuốc.
- Giao diện phân biệt dữ liệu `LIVE / TEST / SIMULATED / STALE` để không hiểu nhầm trạng thái thực.

---

## 5. ĐẶC TẢ THUẬT TOÁN VÌ BĂNG TẢI KHÔNG DỪNG

### 5.1. Pipeline tối thiểu

1. **Capture:** nhận frame mới và `frame_id`, thời gian chụp/thiết bị (nếu sẵn có), vị trí encoder tại thời điểm chụp (nếu có); không xử lý lặp frame cũ thành nhiều đối tượng mới.
2. **Detect & classify:** YOLO/OpenCV xác định từng vỉ, bbox, class và confidence. Kiểm tra phân loại bất định; không đồng nhất `MISSING/BROKEN/WRONG_MODEL` với lỗi hệ thống.
3. **Calibrate:** đổi tọa độ ảnh sang mặt phẳng băng tải (mm), kiểm tra phiên bản calibration, ROI, offset camera–actuator; nếu cần chuyển sang hệ robot thì có phép biến đổi camera-world → robot-world/TCP riêng.
4. **Track/Associate:** gán `object_id` **ổn định xuyên nhiều frame**, xác định hướng di chuyển và quản lý khi nhiều vỉ cùng lúc; không trộn nhãn/tọa độ giữa hai vỉ.
5. **Plan route:** `MISSING → BOX 1`, `BROKEN → BOX 2`, `WRONG_MODEL → BOX 3`, `OK → END`; đánh dấu kết quả chưa chắc chắn theo chính sách riêng; mỗi ID chỉ được lên lịch xử lý hợp lệ một lần.
6. **Predict/schedule:** tính thời điểm/vị trí vỉ đến cơ cấu phân loại bằng **vị trí băng tải thực/encoder khi có**, kèm thời gian đáp ứng cơ cấu và độ trễ truyền thông; kiểm tra deadline, khoảng cách vỉ, khả năng actuator đang bận.
7. **Dispatch:** gửi sự kiện/target phân loại tới PLC qua giao thức ACK/sequence đã duyệt, để PLC điều khiển xi lanh/servo/robot tùy thiết kế cơ khí đã chốt; PC không điều khiển I/O an toàn trực tiếp.
8. **Verify and record:** theo dõi PLC accepted/started/completed và cảm biến xác nhận có thật (nếu có); không tự tuyên bố vỉ đã vào box chỉ vì Python đã gửi lệnh. Cập nhật thống kê/cảnh báo cho cả hai UI và Web SCADA.

### 5.2. Thời gian và vị trí

Gợi ý khi có encoder:

```text
object_id
capture_encoder_count (số xung tại thời điểm chụp)
current_encoder_count (số xung hiện tại)
encoder_scale_mm_per_pulse (đã đo/calib)
actuator_position_mm (vị trí đích đã xác minh)
actuator_delay_ms (đã đo)
position_prediction_mm
position_uncertainty_mm
latest_safe_dispatch_deadline
```

Nếu dùng vận tốc ước lượng thì quan hệ cơ bản `Δx ≈ v × Δt` chỉ là cơ sở tính sơ bộ; với high-speed phải đo jitter, trượt băng, tăng/giảm tốc và thay đổi tốc độ. **Không được tin rằng timestamp từ UI đủ để định vị robot chính xác**.

**Nếu cơ cấu là robot gắp trên băng tải đang chạy:** cần bài toán *on-the-fly pick/conveyor tracking*, quỹ đạo tương đối với vỉ, giới hạn tăng tốc, vùng làm việc, thời gian kẹp/gắp và xử lý hụt. Đây là mức phức tạp khác hẳn gạt/đẩy tại ba trạm cố định; phải chốt phần cứng trước khi viết motion planning.

**Nếu cơ cấu là xi lanh/air-jet/diverter:** cần bố trí vị trí mỗi trạm, độ trễ đóng/mở, chiều rộng vỉ, khoảng cách giữa vỉ, thời gian hồi cơ cấu và xác nhận phân loại.

### 5.3. Xử lý trường hợp rủi ro

| Tình huống | Yêu cầu logic |
|---|---|
| Nhiều vỉ trong một frame | Multi-object tracking và hàng đợi riêng theo `object_id` |
| Mất một vài frame | Dự đoán ngắn hạn trong giới hạn tin cậy; không phát lệnh theo track đã hết hạn |
| YOLO class thay đổi giữa các frame | Chính sách hợp nhất kết quả/temporal voting có kiểm soát, không tự đổi đích sau khi đã commit route |
| Vỉ chưa phân loại chắc chắn | `UNKNOWN / REVIEW_REQUIRED`; **không tự chuyển PASS** |
| Vỉ đến trạm mà deadline đã qua | Báo MISSED_DEADLINE, chặn lệnh tác động muộn và xử lý theo chính sách reject/fault đã duyệt |
| Hai vỉ cùng tranh một cơ cấu | Capacity/occupancy interlock, quy tắc xếp lịch hoặc báo `SORT_CONFLICT`; không double-trigger |
| ACK PLC mất/chậm | Timeout + sequence/ACK và cơ chế chống gửi lệnh trùng; xác minh trạng thái thực trước retry |
| Mất camera/encoder/calibration/PLC | Dữ liệu INVALID/STALE; PLC áp dụng timeout & interlock, máy về trạng thái an toàn theo safety design |
| Sau restart/reconnect | Không dùng queue/track cũ để tác động nhầm vỉ mới; cơ chế resync theo thiết kế |

**Thông số mục tiêu như m/s, vỉ/phút, tỷ lệ đúng, độ trễ, thời gian cơ cấu hiện chưa được chủ dự án xác nhận.** Phải đo và lập bảng deadline/ngân sách thời gian trước khi khẳng định đạt tốc độ cao.

---

## 6. THIẾT KẾ DASHBOARD FULL MỚI — KHÁC ĐỒ ÁN PRESS-FIT

### 6.1. Ý tưởng riêng: **BLISTER FLOW COMMAND** (tên làm việc, có thể đổi)

Giữ **độ đầy đủ chức năng quan sát công nghiệp** trong ảnh `Final.py`, nhưng **không sao chép kiểu bố cục “sidebar trái 4 ô + camera phải + header xanh”**.

**Ngôn ngữ thiết kế riêng:** dark/slate trung tính, điểm nhấn cyan/teal cho thông tin hệ thống, màu nhãn lớp phải có text + biểu tượng/legend (không phụ thuộc chỉ vào màu), màu đỏ/cam chỉ dùng cho lỗi/hạn xử lý, typography rõ, responsive. Không dùng một thanh xanh lớn mặc định ghi `READY TO PICK` vì hệ thống của bạn hoạt động **liên tục** và đích `OK` đi thẳng.

**Bố cục ưu tiên:** camera/tracking chiếm **vùng lớn bên trái/trung tâm**; luồng phân loại/track-queue/timing ở **cột phải**; top bar là KPI hệ thống; footer là event timeline. Đây là nhận diện UI khác đáng kể so với dashboard Press-Fit.

### 6.2. Wireframe FULL (không phải mã đã triển khai)

```text
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ BLISTER FLOW COMMAND   ● AI TEST / PLC LIVE    Camera / AI / PLC / Encoder   [Alarm] [Time]│
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ Throughput vỉ/phút │ Capture FPS │ Inference FPS │ Latency p95 │ Track Queue │ PLC ACK     │
├────────────────────────────────────────────────────┬───────────────────────────────────────┤
│                                                    │ SORT ROUTES / PRODUCTION FLOW         │
│             LIVE BASLER CAMERA                     │ ┌────────────┬──────────────────────┐ │
│                                                    │ │ MISSING    │ BOX 1  · count/status│ │
│   [bbox + object_id + class + confidence]          │ ├────────────┼──────────────────────┤ │
│   [world position + velocity/encoder overlay]      │ │ BROKEN     │ BOX 2  · count/status│ │
│   [CALIBRATED DETECTION ROI]                        │ ├────────────┼──────────────────────┤ │
│                                                    │ │ WRONG_MODEL│ BOX 3  · count/status│ │
│   ── conveyor direction ──→                        │ ├────────────┼──────────────────────┤ │
│                                                    │ │ OK / PASS  │ END    · count/status│ │
│                                                    │ └────────────┴──────────────────────┘ │
│                                                    │                                       │
│                                                    │ TRACK & DISPATCH QUEUE                │
│                                                    │ ID | CLASS | TARGET | ETA | STATE     │
│                                                    │                                       │
│                                                    │ SYSTEM HEALTH / PLC HANDSHAKE        │
│                                                    │ calib · frame age · seq/ACK · fault  │
├────────────────────────────────────────────────────┴───────────────────────────────────────┤
│ EVENT TIMELINE: ID#... detected → tracked → routed → queued → PLC accepted → confirmed     │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

Không bắt buộc kích thước 1920×1080. Cần resize, giữ aspect ratio camera, tránh overlay che vỉ, có placeholder khi offline.

### 6.3. Nội dung các vùng

| Vùng | Dữ liệu tối thiểu | Phân biệt với Press-Fit |
|---|---|---|
| **Top system bar** | Tên BLISTER FLOW, AI TEST/PLC LIVE, owner status, Camera/YOLO/PLC/Encoder, health, alarm | Không dùng `READY TO PICK` cố định |
| **KPI strip** | Capture FPS, inference FPS, latency ms/p95 nếu đo, throughput vỉ/phút, số track chờ và ACK PLC | Nhấn mạnh **sản lượng & timing** của high-speed |
| **Camera canvas** | Đúng frame và bbox (`frame_id` ghép đúng), ID, class, confidence, ROI và hướng băng tải; tọa độ X/Y mm chỉ khi calib valid | Tập trung tracking **nhiều vỉ đang chạy**, không chỉ một phôi ở X85 |
| **SORT ROUTES** | 4 lane: MISSING→BOX1, BROKEN→BOX2, WRONG_MODEL→BOX3, OK→END; counts, lệnh chờ, lệnh hoàn thành được xác nhận | Điểm đặc trưng: **3 box lỗi + 1 PASS** |
| **TRACK & DISPATCH QUEUE** | object_id, route, khoảng cách/ETA đến trạm, deadline, trạng thái pending/committed/ACK/missed | Quản lý vỉ theo hành trình |
| **SYSTEM HEALTH / PLC** | model & calib version, frame age/stale, encoder/speed source, state handshake, kết nối, timeout/fault/interlock | Trạng thái dữ liệu thật, không map giả M204/M205/M208 |
| **Event Timeline** | Detect → track → quyết định route → gửi PLC → ACK → xác nhận vật lý nếu có | Trace từng object, hỗ trợ phân tích lỗi |

**Thống kê cần phân biệt:** `detected_count`, `classification_count`, `dispatch_count`, `plc_ack_count`, `physically_confirmed_count` **không phải cùng một con số**. Tránh gọi “Đã phân loại thành công” khi chưa có sensor xác nhận.

### 6.4. SIMPLE VIEW

- Camera chiếm hầu hết cửa sổ.
- Bbox/ID/class/confidence/ROI rõ, không phủ quá nhiều chữ lên hình.
- Một dải nhỏ có FPS, độ trễ/tuổi frame, mode AI TEST/PLC LIVE, calibration valid và lỗi nghiêm trọng.
- Có tùy chọn bật/tắt overlay debug, trajectory/tracking IDs để phục vụ giai đoạn học OpenCV.
- Dù là SIMPLE, vẫn hiển thị cảnh báo lớn khi `CAMERA_OFFLINE`, `STALE`, `MODEL_ERROR`, `PLC_FAULT` (PLC_FAULT chỉ có khi có nguồn dữ liệu thật).

### 6.5. Quy tắc UI chung

- Đổi SIMPLE ↔ FULL **chỉ thay render UI**, không tạo camera/YOLO mới, không reset tracking, queue, handshake hoặc chế độ machine.
- UI thread không chặn vòng điều khiển theo thời gian thực; ảnh hiển thị có thể giảm FPS riêng, event điều khiển không được drop vô điều kiện.
- Khi camera/PLC chưa kết nối hoặc offline: không hiển thị dữ liệu cũ như live; `N/A` hoặc `STALE` có tuổi dữ liệu.
- Overlay và frame **bắt buộc đúng frame ID**; phân loại theo object có ID không đổi để không hiển thị đích vỉ A lên vỉ B.
- Trong `AI TEST`, đánh dấu rõ `SIMULATION ONLY — NO PLC COMMAND`; trong `PLC LIVE`, hiển thị trạng thái interlock và chủ thể ghi PLC.
- Web SCADA có thể theo visual identity này nhưng dùng layout web phù hợp, không cần pixel-perfect với OpenCV.

---

## 7. HỢP ĐỒNG DỮ LIỆU CHUNG CHO PYTHON / WEB / PLC (ĐỀ XUẤT, CHƯA TỒN TẠI TRONG REPO)

```text
SystemHealth:
  engine_state, control_mode, view_mode, camera_status,
  model_status, calibration_status, plc_status, encoder_status?,
  camera_fps, inference_fps, latency_ms, latency_p95_ms?,
  frame_age_ms, heartbeat_timestamp, last_error

FrameResult:
  frame_id, capture_timestamp, inference_timestamp,
  encoder_count_at_capture?, calibration_version, model_version,
  source_is_live, detections[]

TrackedBlister:
  object_id, class_name, confidence, uncertainty_reason?,
  bbox_px, position_world_mm?, velocity_mm_s?, trajectory?,
  tracking_state, class_stability?, route_destination,
  routing_status, target_actuator_id?, predicted_arrival_time?,
  predicted_encoder_count?, dispatch_deadline?,
  request_seq?, plc_ack_seq?, physical_confirmation?

RouteStats:
  MISSING_BOX1, BROKEN_BOX2, WRONG_MODEL_BOX3, OK_END,
  unknown_count, queued_count, missed_count,
  accepted_count, physically_confirmed_count?

Event:
  event_id, object_id?, event_type, source, timestamp,
  frame_id?, request_seq?, error_code?, human_readable_message
```

- Một `object_id` đi xuyên suốt detect → track → route → PLC ACK → verify (nếu có).
- Có `sequence_id`/`request_seq` và state machine chống trùng lệnh/nhầm sản phẩm.
- Data validity, `STALE`, `UNKNOWN`, `CALIB_INVALID`, `PLC_UNAVAILABLE` phải được biểu đạt rõ.
- PLC data map **không tự lấy nguyên schema Python để map vào D/M**; chuyển đổi và kích thước word/dword, signedness, unit scaling phải được phê duyệt theo Ladder/motion module thực.
- Đối với `OK`: route END, không gửi lệnh reject; vẫn phải tracking/count có điều kiện xác thực.
- Với sản phẩm không chắc chắn: không bao giờ đặt mặc định `route_destination = OK_END`.

---

## 8. VẬN HÀNH / STARTUP / ĐỘ TIN CẬY

### 8.1. Một lệnh RUN, nhưng không phải toàn bộ code trong một file

Cú pháp **minh họa**, chưa áp đặt cho repo thật:

```powershell
cd D:\Blister_AI_System
python run_vision.py --mode ai-test --view simple
# Tùy chọn chỉ sau khi phê duyệt an toàn:
python run_vision.py --mode plc-live --view full
```

Có thể thiết kế GUI khởi động chọn chế độ; dù chọn cách nào, một tác vụ RUN không được tự tạo phiên writer thứ hai. Muốn chỉ bấm RUN trong VS Code thì **default phải là `AI TEST`**, với một default view do người phát triển cấu hình.

### 8.2. Sự kiện và nhật ký

- Log theo `event_id`, `object_id`, `frame_id`, thời gian và route; đủ để đối chiếu video/ảnh debug với lệnh PLC.
- Có thể lưu snapshot khi lỗi/thất bại, nhưng cần retention/rotation, tránh đầy ổ đĩa.
- Mất Web UI không được làm mất luồng phân loại khi PLC LIVE đang hoạt động (nếu phần mềm engine vẫn khỏe và kiến trúc cho phép); mất engine phải được PLC phát hiện qua heartbeat/timeout.
- Có cơ chế startup/shutdown/resync có kiểm soát, không phát lệnh muộn cho vỉ đã đi qua trạm.
- Cần biết ai sở hữu Camera và PLC writer, không có auto-reconnect nào được phép âm thầm reset fault máy khi chưa kiểm chứng nguyên nhân.

### 8.3. Đo hiệu năng thực

- Đo riêng: thời gian chụp, truyền frame, YOLO inference, tracking/planning, mạng/PLC, cơ cấu tác động, sensor confirm (nếu có).
- Báo cáo throughput (vỉ/phút), miss/deadline, chất lượng theo lớp, false reject, false accept, jitter, queue occupancy.
- Chốt mục tiêu test theo tốc độ băng tải **đã đo**, không hứa high-speed chỉ từ camera FPS/YOLO FPS.

---

## 9. YÊU CẦU BẢO TOÀN DỰ ÁN HIỆN TẠI

1. **Audit trước, thiết kế sau, xin duyệt mới code:** đọc `AGENTS.md`, `PROJECT_CONTEXT.md`, sơ đồ repo, entrypoints, backend FastAPI, dashboard, event transport, AI worker, cấu hình và Device Map thật.
2. Không làm hỏng Web SCADA đang có: login/auth, CSRF/TrustedHost, API, WebSocket, simulation, database, Cloudflare/tunnel và launcher hiện hành (nếu đang được sử dụng).
3. Không phá cấu trúc project hoặc nhân bản core YOLO/OpenCV/calib giữa các entrypoint.
4. Không tự đổi PLC Mitsubishi device address, Ladder, thông số servo hoặc wiring.
5. Không đổi nhãn dữ liệu/model `OK/MISSING/BROKEN/WRONG_MODEL` khi chưa xác minh mapping.
6. Không tự viết lại thuật toán vision khi người phát triển còn đang hoàn thiện OpenCV ở chat khác.
7. Tên `run_vision.py`, cấu trúc thư mục và lệnh CLI trong tài liệu chỉ là **đề xuất minh họa**.
8. Không gọi một tính năng là đã chạy được nếu mới chỉ tạo mock UI/schema; cần có chứng cứ test hardware/simulation đúng cấp độ.

---

## 10. LỘ TRÌNH TRIỂN KHAI SAU OPEN CV

| Giai đoạn | Việc cần làm | Kết quả bàn giao |
|---|---|---|
| **0 — Hiện tại** | Chốt yêu cầu, không chỉnh runtime | Đặc tả V3 này và danh sách hạng mục mở |
| **1 — Repo audit** | Đọc repo và xác minh cơ chế camera, YOLO, calib, PLC, Web SCADA | Sơ đồ *AS-IS*, điểm tận dụng, rủi ro |
| **2 — Hardware/control audit** | Chốt cơ cấu chuyển vỉ vào ba box; xác minh encoder/độ trễ/khoảng cách, Ladder/map | Sơ đồ máy, trạm, latency budget, Device Map chuẩn |
| **3 — Shared Vision Engine** | Tách/làm sạch core đã có, tracking ID, canonical events | Vision pipeline dùng chung, unit tests |
| **4 — Python standalone** | Một launcher, `AI TEST/PLC LIVE`, SIMPLE/FULL, chuyển view runtime | Demo test độc lập an toàn |
| **5 — Conveyor routing** | Scheduler theo encoder/timing, state machine, handshake PLC, stale/ACK/miss | Phân loại đúng tuyến bằng simulation trước |
| **6 — Web integration** | Web subscribe engine, thống kê 4 tuyến, trạng thái và event | Python và Web đồng bộ cùng object/result |
| **7 — Commissioning** | Test tốc độ tăng dần, tình huống lỗi, log, E-stop/interlock, xác nhận cảm biến | Biên bản nghiệm thu thực nghiệm |

**Chú ý thứ tự:** nếu không chốt *cơ cấu reject* và *đồng bộ vị trí băng tải*, chưa thể chốt thuật toán dispatch đến ba box; vẫn có thể làm UI mock với dữ liệu mô phỏng được đánh dấu rõ.

---

## 11. TIÊU CHÍ NGHIỆM THU (CHECKLIST)

### Một engine và hai giao diện

- [ ] `run_vision.py` hoặc entrypoint được chốt chạy được độc lập với một thao tác RUN trên PC Windows đã cấu hình đúng.
- [ ] Một source code Vision/calibration/tracking/PLC gateway dùng chung cho viewer Python và Web SCADA.
- [ ] SIMPLE ↔ FULL chuyển qua lại khi chạy, không restart Basler, không reload YOLO, không reset track/PLC request.
- [ ] AI TEST là mặc định và **không phát lệnh actuator thật**.
- [ ] PLC LIVE có kiểm tra quyền writer, PLC ready và interlock được duyệt; không kích hoạt máy chỉ do mở file Python.
- [ ] Cùng lúc Python viewer + Web SCADA không tranh camera, không có hai PLC writer.

### Phân loại liên tục

- [ ] Vỉ vẫn di chuyển khi vision phân loại trong quy trình chạy bình thường; không gọi PLC stop-and-pick làm cách điều khiển mặc định.
- [ ] Bốn route chính xác: `MISSING→BOX1`, `BROKEN→BOX2`, `WRONG_MODEL→BOX3`, `OK→END`.
- [ ] Mỗi vỉ có `object_id` duy nhất và ID duy trì xuyên nhiều frame, không nhận/lệnh nhầm khi nhiều vỉ xuất hiện.
- [ ] Có biện pháp đồng bộ vị trí với băng tải được kiểm chứng (ưu tiên encoder); có timeout/stale/deadline/duplicate handling.
- [ ] Unknown/low-confidence không tự thành OK; policy chưa chốt thì công khai `UNRESOLVED` và ngăn khẳng định pass.
- [ ] Dashboard phân biệt phân loại AI, lệnh đã gửi, ACK PLC, phân loại thành công thực tế.
- [ ] Chỉ báo các tuyến và thống kê không tự tăng sai mỗi frame (đếm theo object/event đã xác nhận).

### UI và độ tin cậy

- [ ] Dashboard FULL **khác hình Press-Fit**: Camera lớn bên trái; 4 tuyến + queue bên phải; top KPI; bottom event timeline; màu/typography riêng.
- [ ] Đủ camera/YOLO/PLC/encoder health, capture/inference FPS, latency, lỗi hệ thống, ảnh/box/ROI tọa độ, thông tin object/route.
- [ ] Overlay ghép đúng `frame_id`; không dùng bbox từ ảnh khác và không trình bày kết quả stale là LIVE.
- [ ] Hoạt động đúng khi resize, màn hình nhỏ, camera offline, lỗi model/calibration, PLC disconnect, queue overload, trễ/lỡ cơ cấu, restart.
- [ ] Không suy đoán tỷ lệ thành công; hiệu năng phân loại và deadline được đo dưới nhiều tốc độ.
- [ ] Web SCADA hiện tại không bị regress; repo còn có hướng dẫn chạy và kiểm tra lỗi.

---

## 12. CÁC QUYẾT ĐỊNH ĐÃ ĐÓNG / CÂU HỎI CÒN MỞ

### ĐÃ ĐÓNG — không hỏi lại

- ✅ **Băng tải liên tục; không dừng cho mỗi vỉ khi phân loại.**
- ✅ **Standalone hỗ trợ cả `AI TEST` và `PLC LIVE`, mặc định AI TEST.**
- ✅ **Ba lớp lỗi vào ba box riêng, `OK` đi cuối băng tải.**
- ✅ **Một file RUN để khởi động viewer standalone; một engine dùng chung với Web SCADA.**
- ✅ **Một launcher hỗ trợ hai giao diện OpenCV `SIMPLE` và `FULL`, chuyển runtime.**
- ✅ **FULL đầy đủ như mục tiêu ảnh tham khảo nhưng thiết kế riêng, không sao chép giao diện.**
- ✅ **Hiện chỉ soạn tài liệu, chưa sửa code khi OpenCV chưa hoàn thiện và chưa duyệt kế hoạch.**

### OPEN — cần xác minh trước khi thiết kế phần cơ khí/PLC thực

1. **QUAN TRỌNG NHẤT:** Ba vỉ lỗi được đưa vào box bằng **robot/tay gắp bắt vật trên băng tải đang chạy**, hay **cơ cấu gạt/đẩy/khí nén tại các trạm**? (Hoặc cơ cấu lai.)
2. Băng tải đã có **encoder phản hồi vị trí/tốc độ** chưa? Nếu có loại/tín hiệu/nguồn dữ liệu nào?
3. Vị trí camera, ba trạm/box, khoảng cách và tốc độ mục tiêu? Có cảm biến xác nhận vỉ đã vào từng box không?
4. Khi `UNKNOWN/LOW_CONFIDENCE` hoặc bỏ lỡ lượt phân loại, chính sách vận hành: trạm reject dự phòng, cảnh báo rồi dừng an toàn, hay quy trình khác?
5. Launcher `.py` có cần **khởi động backend/Web** hay chỉ quản lý Vision Engine và cho Web SCADA khởi động theo launcher riêng? (Chốt sau audit.)

**Quy tắc:** Dù mục OPEN chưa trả lời, vẫn giữ yêu cầu đã chốt. Không phỏng đoán hardware và không tự ghi lệnh vào PLC.

---

## 13. NGUỒN GỐC VÀ GIỚI HẠN KHẲNG ĐỊNH

- **Chủ dự án đã trực tiếp xác nhận:** băng tải liên tục; AI TEST + PLC LIVE; ba loại lỗi ra ba box riêng, OK tới cuối; hai giao diện SIMPLE/FULL; file `.py` test riêng dùng cùng engine/Web.
- **Tài liệu/ảnh Press-Fit tham khảo:** `Final.py` trong `XYZ_PressFit_HuyDuy.zip` và screenshot dashboard trong `DATN.docx` cho thấy cách trình bày Camera + ROI + trạng thái PLC. **Không chứng minh** dự án vỉ thuốc đã có conveyor tracking, 3 box, encoder hay cùng cấu hình PLC.
- **Từ trao đổi trước của dự án:** tên repo, phần cứng Mitsubishi Q04UDEH, các thành phần FastAPI/Web SCADA và bộ bốn nhãn chất lượng.
- **Đề xuất thiết kế mới của tài liệu V3:** tên BLISTER FLOW COMMAND; tracking/queue/route/events/scheduler; wireframe; schema; gợi ý hotkey, CLI; encoder-based tracking và các tình huống lỗi. Chúng phải được kiểm chứng/điều chỉnh sau audit repo, phần cứng và đo thực nghiệm.

---

## 14. PROMPT GỬI TRỰC TIẾP SANG CHAT “THIẾT KẾ WEB SCADA”

> Tôi gửi bạn file `DE_XUAT_VISION_STANDALONE_WEB_SCADA_V3.md`. Hãy **đọc toàn bộ tài liệu này** và coi phần **ĐÃ CHỐT** ở mục 1 và 12 là yêu cầu mới nhất của dự án `D:\Blister_AI_System`: **băng tải chạy liên tục**, ba lớp lỗi `MISSING/BROKEN/WRONG_MODEL` đi vào **ba box riêng**, `OK` **chạy đến cuối băng tải**; chương trình Python standalone có **AI TEST (mặc định) và PLC LIVE**; một file `.py` để RUN có **hai view OpenCV SIMPLE/FULL chuyển runtime**; cả Python và Web SCADA dùng **một Vision Engine**, không chiếm Camera/PLC trùng lặp.
>
> Dashboard FULL phải có **thiết kế riêng BLISTER AI** chứ không copy giao diện `Final.py` của Press-Fit. Tôi muốn **Camera + Tracking** lớn bên trái, **4 SORT ROUTES + Object Queue + PLC/health** bên phải, **KPI tốc độ/độ trễ** ở trên và **Event Timeline** ở dưới. Bốn tuyến phân loại và trạng thái đúng vỉ phải đồng bộ giữa Python/Web/PLC. Chú ý bài toán **conveyor tracking, encoder/timestamp, object_id, scheduling/deadline**, vì băng tải không dừng. Không được mặc định có cơ cấu gắp hay gạt khi tôi chưa xác nhận.
>
> **Hiện tại CHƯA YÊU CẦU SỬA CODE.** Sau khi tôi hoàn thành OpenCV, hãy audit `AGENTS.md`, `PROJECT_CONTEXT.md`, repo hiện hành, FastAPI/Web/AI/PLC Device Map, trình bày *AS-IS*, đề xuất kiến trúc tối thiểu thay đổi, những chỗ phải xác minh phần cứng và checklist kiểm thử, **rồi chờ tôi duyệt**. Giữ nguyên bảo mật Web SCADA và Device Map PLC. Không copy nguyên địa chỉ, ROI hoặc công thức servo từ `Final.py` tham khảo.
