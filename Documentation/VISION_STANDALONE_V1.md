# Vision Standalone V1 — AI TEST

Ngày 2026-10-17 (Asia/Saigon). **P4 REAL SINGLE-OBJECT TRACKING — PASS. V1 AI TEST runnable với REPLAY REAL. LIVE HARDWARE NOT VERIFIED.**

## Chạy một file

Windows PowerShell, từ bất kỳ thư mục nào; không cần biến từ terminal cũ:

```powershell
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

Launcher mở **IDLE**, chưa load YOLO hoặc mở camera. Chọn **REPLAY REAL → Start** để chạy lại 60 BMP đã thu. **Stop** chờ inference hiện tại hoàn tất; **Exit** chờ worker giải phóng nguồn rồi đóng cửa sổ. Không cưỡng bức kết thúc thread hoặc camera. Chuyển **SIMPLE/FULL** bằng nút hoặc phím **V** không reset ID/model/session. Start lần mới tạo session/ID mới, không phải Product_ID xuyên phiên.

**Setup / files** mở cấu hình manifest/model/H/setup/serial. Các đường dẫn hiện tại được điền sẵn, có Browse; không tự download model. Cấu hình bị khóa trong phiên. Start tự thu gọn cấu hình để dành chỗ cho preview. Lỗi hiển thị ở status và timeline. FULL có bảng track, pixel/BOARD, calibration/quality/system health và log; SIMPLE giữ preview, KPI, timestamp, trạng thái và điều khiển. Preview chỉ scale để hiển thị theo đúng aspect ratio; inference/mapping luôn nhận ảnh gốc1280×960.

## Nguồn và kiến trúc

- `run_vision.py`: entrypoint duy nhất. Windows OS lock chặn launcher thứ hai trước khi load model/mở camera; lock được OS giải phóng khi process kết thúc. Không tự attach/đóng worker Web đang chạy.
- `vision/standalone.py`: Tkinter/Pillow hiện có, không thêm GUI framework/service/database. Triển khai bố cục SIMPLE/FULL của `DE_XUAT_VISION_STANDALONE_WEB_SCADA_V3.md`: preview lớn, KPI trên, tracks/health phải, timeline dưới. V3 mô tả OpenCV nhưng yêu cầu mới cho phép desktop GUI; Tk được chọn để Start/Stop, chọn file và cập nhật UI không chặn inference. Không có bản Final.py/docx tham chiếu trong repo; không tuyên bố sao chép pixel-perfect bản đó.
- `vision/standalone_session.py`: một worker sở hữu một model, một tracker và tối đa một camera trong session. Đây là orchestration cho các module hiện hữu: **YOLO V0 → P2/P3 `map_result` → BaslerBridge memory-only/calibration.predict → P4 `MultiObjectTracker`**. Dùng lại `load_sequence`, `render_overlay`, `select_camera`; không sửa hay viết lại P1–P4 algorithms.
- UI nhận một **latest packet** gồm overlay và snapshot cùng frame; không queue frame tăng vô hạn. Tất cả frame replay được xử lý, lịch sử ghi tuần tự ra disk. GUI có thể bỏ qua việc vẽ frame trung gian nếu bận; không biến chúng thành mất capture. LIVE dùng SDK LatestImageOnly; BlockID gap hiển thị trong acquisition metadata, không tự gọi đó là mất gói mạng.
- REPLAY chỉ chấp nhận COMPLETE REAL_BASLER_ACQUISITION/CAPTURE_TIME, đúng setup/calibration ID/H hash, BMP SHA, CSV/ticks/BlockID. Đọc ảnh original; hash lại trước dùng. Không dùng mtime/inference timestamp. Pacing replay có thể chậm hơn tốc độ capture; timestamp tracker vẫn là camera time.
- Capture FPS = camera interval (replay cả clip); LIVE dùng delta BlockID / delta camera time khi có dữ liệu hợp lệ, thiếu thì N/A. Inference FPS = nghịch đảo trung bình thời gian `model.predict` trên tối đa30frame, không phải FPS toàn pipeline. Frame display age dùng host monotonic riêng, không trừ clock camera với UTC. Ảnh dừng/completed/error ghi HISTORICAL; hiển thị chậm >2s ghi STALE DISPLAY, chỉ là cảnh báo UI.

## Basler LIVE: đã viết adapter, chưa chạy phần cứng

Chỉ operator chọn **BASLER LIVE**, vào **Setup / files**, xác nhận đã release camera ở Viewer/worker và giữ focus/plane/setup, rồi bấm **Start** mới mở camera. Serial phải khớp manifest tham chiếu22452240. Camera accessibility được kiểm tra qua hàm `select_camera` hiện có, không force-takeover/retry. Không chạy cả worker Basler cũ và Standalone LIVE trên cùng camera.

Adapter đọc và so cấu hình hiện tại với capture reference (size/offset/pixel format/acquisition/trigger/exposure/gain); khác thì dừng để operator kiểm tra. Không sửa node camera. Chỉ nhận Mono8 1280×960, hardware tick frequency và timestamp tăng; không fallback thời gian giả. Grab được copy rồi Release trước inference; Stop/error/Exit StopGrabbing và Close trong finally. Retrieve timeout500ms dẫn đến ERROR, không giả LIVE. Mock tests không chứng minh driver/hardware đã hoạt động; V1 chưa bảo đảm live throughput, reconnect hay vận hành dài hạn.

## Kết quả thật đã kiểm chứng

Nguồn giữ nguyên `.runtime/p4_tracking/input/capture-20261016T103044647005Z/`:60BMP hash khớp, serial22452240, BlockID1–60, span1.855940576s, capture31.789810925FPS. Model `best.pt` V0 một class Blister, SHA256 `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`. DirectH setup P1-A-20261016-132546, calID9b9d6c46-b2a3-426b-b618-c633b9e94244, SHA256 `d42b81edd18bd0f5b8735d4a854092ffc3b420b9e611e70938071cabf16de732`.

- P4 real một vỉ chuyển động410.737681px, một T00001 qua60frame, không IDchange/lost/expired quan sát được.14ROI PASS/46REJECT. Chưa multi-object, full exit/reassociation/expiry hoặc encoder/flying pick trên dữ liệu thật. Chi tiết giữ tại `VISION_P4_REAL_VERIFICATION.md`.
- GUI chạy chính launcher bằng `runpy` và nhấn nút thật qua Tk: YOLO thật xử lý60/60BMP. So sánh **từng** timestamp/frame/detection/active_track/guards với raw P4 history: **khớp chính xác**. Không dùng detections giả cho bằng chứng GUI.
- Đổi FULL/SIMPLE giữ nguyên worker. Sau replay đầy đủ, Start một phiên mới rồi Stop trong replay; tiếp tục Start một phiên nữa rồi Exit khi đang xử lý. Thread kết thúc, summary STOPPED được ghi. Không import pypylon trong replay.
- Frame30: pixel(592.161499,508.643372) → BOARD~(46.279941,24.524180)mm, ROI PASS. Mọi track ROI REJECT xuất BOARD=null. Raw detection vẫn giữ projection diagnostic theo P3, không dùng làm current track/PICK coordinate.
- Calibration **PROVISIONAL**, calibration_valid=false/machine_ready=false, quality NOT_EVALUATED, Product_ID=null, pick_position=null. Không quality count OK/MISSING/BROKEN/WRONG_MODEL; các nhóm này N/A. PLC LIVE bị khóa, không có writer/encoder/routing.

## Output và kiểm chứng

Mỗi Start lưu thư mục mới `.runtime/vision_standalone/sessions/run-.../`:

- `frames.jsonl`: một snapshot mỗi frame, gồm acquisition/camera time, detection/track/ROI, guarded BOARD, inference metrics, totals.
- `summary.json`: trạng thái COMPLETED/STOPPED/ERROR, tổng frame/detection/new/lost/expired/ROI, setup/calibration/model provenance và input hashes. Không ghi đè output hoặc artifacts P1–P4.

Bằng chứng GUI, ảnh chụp cửa sổ HWND thật (Win32 PrintWindow, không mockup), script kiểm chứng và logs nằm dưới `.runtime/vision_standalone/verification/`. `gui-real-verification.json` trong mỗi lần verify ghi rõ pass/fail và đường dẫn session; chỉ dùng lần **passed=true** mới nhất. Các lần thử chụp màn hình thất bại và driver thử nút trước khi enabled được giữ lại, không phải kết quả nghiệm thu. Chi tiết đường dẫn cuối cùng ở `final-verification.json`.

Tests: **91 PASS / 0 FAIL / 0 SKIP** =39calibration +9P2/ROI +16tracking +8capture(mock) +8bridge +11Standalone mới. Tests mới kiểm tra manifest/hash/time/setup, không tải model lạ, single owner, stop khi load/inference, latest slot không backlog, live confirmation/settings/timestamps, Release/Close khi dừng/lỗi. GUI thực kiểm tra riêng với60BMP; không coi mock camera là LIVE PASS.

## Handoff cho bước sau

`VisionSession.start(SessionConfig)`, `stop()`, `status()`, `take_latest()` và snapshot `visual-tracking/v1` là API cấp dữ liệu cho hai view; cùng snapshot có thể cấp adapter Web sau khi được duyệt. Backend hiện dùng `VisionObservationV0`/preview API, chưa có track schema; không tự nhét capture seconds tương đối vào datetime UTC hay sửa schema trong lượt này. Standalone chưa publish sang Web, chưa attach một external worker đang chạy; đây là việc tích hợp transport/owner tiếp theo, không thêm engine thuật toán thứ hai.

Chưa nghiệm thu calibration metric/tolerance/BOARD→MACHINE/TCP; chưa quality4class, encoder synchronization, ACK/PLC/routing, flying pick hoặc V3 đầy đủ. V1 chưa test nhiều vỉ thật, mất detection thực, stop camera thực hoặc chạy liên tục dài giờ. Tracker P4 vẫn giữ tập frame IDs/track counters trong session; frame buffer/UI bounded nhưng không tuyên bố tổng memory/disk ổn định vô hạn.

Giữ nguyên P1–P4 source/test/H/model/worker/Backend/SCADA. Không camera acquisition trong phiên Codex, không PLC/motion, không commit/tag/push. Dừng để operator kiểm tra GUI.
