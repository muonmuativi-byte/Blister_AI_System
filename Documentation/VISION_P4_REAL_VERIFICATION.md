# P4 REAL TRACKING — verification 2026-10-16

Resume2026-10-17: đã kiểm tra lại746protected hashes không đổi,60BMP và60frameMP4. **P4 REAL SINGLE-OBJECT TRACKING — PASS** giữ nguyên scope dưới đây. Theo yêu cầu mới, đã tiếp tục Standalone V1 AI TEST; xem `VISION_STANDALONE_V1.md`. Các dòng “chưa GUI” bên dưới mô tả đợt P4 trước khi tiếp tục, không phải trạng thái mới nhất. Không sửa raw P4 outputs hoặc tracker.

**PASS cho kịch bản một vỉ có chuyển động thật trong FOV, ID giữ ổn định qua60frame.** Chưa nghiệm thu multi-object/lost/expiry ngoài FOV/encoder hoặc machine calibration. Không triển khai GUI.

## Dataset và timestamp

Đường dẫn thực đã tìm thấy là `D:\Blister_AI_System\.runtime\p4_tracking\input\capture-20261016T103044647005Z` (prompt thiếu dấu phân cách trước `.runtime`). Serial22452240.60BMP `0000.bmp`…`0059.bmp`, Mono8 nguyên1280×960;60/60SHA256 khớp manifest và CSV,60hash khác nhau. Calibration hash khớp H setup `P1-A-20261016-132546`. Capture COMPLETE/error=null; operator đã xác nhận setup, không biến xác nhận này thành nghiệm thu metric.

- Timestamp nguồn CAPTURE_TIME: raw camera ticks /125000000Hz; thời gian tương đối tính từ tick frame đầu, không inference/host time. CSV khớp từng dòng manifest.
- Span frame0→59: **1.855940576s**.59 khoảng frame, trung bình31.456619932ms, min31.456616ms, max31.456624ms; **31.789810925FPS** đo từ camera clock. Đây không phải FPS inference hay tốc độ băng tải.
- BlockID1→60, tăng1 mọi bước; không dấu hiệu mất frame trong clip này. Host arrival timestamp cũng đơn điệu nhưng không dùng làm exposure time.
- Settings đọc được: OffsetX5/OffsetY2, exposure10000µs, GainRaw300, Continuous/FrameStart TriggerOff. H không có baseline đủ để tự xác minh mọi thông số phần cứng; giữ operator provenance và trạng thái PROVISIONAL. Không thay cấu hình camera trong replay.

## Kết quả thật

Runner/YOLO/P3/tracker hiện hữu chạy nguyên trạng, không cần bổ sung replay mode. CPU, imgsz640/conf0.40, best.pt V0 một class Blister. Mapping kiểm tra original1280×960/detection thuộc đúng frame; không scale tọa độ lần hai sau letterbox. Snapshot dùng nguyên capture timestamp.

| Frame | Capture t(s) | Center original px (u,v) | Track | ROI | BOARD trên track(mm) |
|---|---:|---|---|---|---|
|0|0.000000|(588.389038,700.826111)|T00001|REJECT|null|
|15|0.471849|(599.038513,628.205551)|T00001|REJECT|null|
|30|0.943699|(592.161499,508.643372)|T00001|PASS|(46.279941,24.524180) PROVISIONAL|
|45|1.415548|(586.771301,389.217407)|T00001|REJECT|null|
|59|1.855941|(582.926453,290.124756)|T00001|REJECT|null|

- **1 detection/frame trên60/60frame**, confidence0.849288…0.918348. Unique track1, new-track event1 ởframe0; TENTATIVE1record rồi CONFIRMED59records. Active count1 mọiframe; LOST0, EXPIRED0, không frame thiếu detection.
- Observed ID switch/label change **0**: cùng một vỉ nhìn thấy, T00001 xuyên suốt. Không benchmark ground-truth gán ID nhiều đối tượng; không suy ra identity performance qua crossing/che khuất từ clip này.
- ROI PASS14frame **29–42**; REJECT46frame. Bbox vượt calibration ROI;10frame5–11/57–59 thêm POSSIBLE_IMAGE_CLIPPING. Tâm nằm trong ROI ởclip này nên raw detection có thể giữ projection diagnostic, nhưng **track/CSV/overlay BOARD=null ở mọi ROI REJECT**. Không tự biến center-valid thành full-bbox-valid.
- Tại cuối clip vỉ bị cắt một phần nhưng còn trong ảnh và YOLO vẫn phát hiện. LOST/EXPIRED0 là đúng với dữ liệu đang còn detection, **không phải đã kiểm chứng full exit/expiry**. Không chèn frame trống giả để ép expiry.
- `quality_status=NOT_EVALUATED`, Product_ID=null, calibration PROVISIONAL, calibration_valid=false, machine_ready=false, pick_position=null. Không OK/quality4class, không đo encoder/conveyor speed.

## Displacement và nhiễu

Tâm bbox đầu→cuối dịch vector **(-5.462585,-410.701355)px**, độ lớn **410.737681px**; v giảm ở cả59/59bước. Step2.290869…17.738536px; tổng đường đi tâm bbox486.404005px, không coi là quãng đường vật lý/TCP vì bbox bị cắt ở đầu/cuối và localization dao động.

Ngay trong14frame toàn bbox nằm ROI, tâm dịch **98.181851px**. Fit xu hướng tuyến tính theo capture time trên đoạn này cho residual RMS **4.076748px** (max5.929800px); toànclip residual RMS10.451186px chịu ảnh hưởng clipping/đổi bbox/chuyển động không đều. Đây chỉ là thang so sánh biến thiên, **không phải phép đo noise độc lập**: chưa có stationary control hoặc ground truth localization. Dịch chuyển nhất quán98px so với residual4px trong đoạn đầy đủ, cộng ảnh nguồn0/15/30/45/59 cho thấy vỉ chuyển vị trí rõ rệt, đủ kết luận **chuyển động thật, không chỉ jitter detection**. Không tính tốc độ conveyor mm/s hoặc nghiệm thu accuracy từ bbox center.

## Artifacts mới, giữ nguyên P1–P4 trước đó

Tất cả dưới `.runtime/p4_tracking/real_verification/`:

- `run-20261016T104803534323Z/frame-0000.png`…`frame-0059.png`:60overlay bbox/ID/pixel/capture t/BOARD khi ROI PASS.
- Cùng thư mục: `track-history.json`, `track-history.csv`, **`tracking-overlay.mp4`**. MP4 dùng OpenCV mp4v có sẵn,1280×960/FPS31.78981; đã decode kiểm tra60frame. Playback mỗi frame gồm thời lượng hiển thị cuối, nên không lấy video duration thay cho span timestamp59intervals.
- `audit-20261016-01/input-audit.json`, `source-contact-sheet.png` (ảnh thu nhỏ chỉ để đối chiếu, không dùng inference), `motion-and-tracking-report.json`, `frame-statistics.csv`, logs/tests/hash verification. `analyze_real_sequence.py` là script phân tích artifact cụ thể, không tracker/engine mới, không mở camera.
- Raw CLI history giữ `REAL_SEQUENCE_REVIEW_REQUIRED`/`real_tracking_accepted=false` theo output sẵn có; kết luận review có scope ở motion report/tài liệu này. Không sửa JSON gốc để giả nâng guard/acceptance sản xuất.

## Một lệnh PowerShell đã chạy thành công

Không phụ thuộc biến hoặc thư mục cửa sổ cũ; chạy lại tạo output mới. Replay saved BMP, không camera/PLC.

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m vision.tracking_offline --manifest 'D:\Blister_AI_System\.runtime\p4_tracking\input\capture-20261016T103044647005Z\sequence.json' --model 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\best.pt' --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id P1-A-20261016-132546 --output-root 'D:\Blister_AI_System\.runtime\p4_tracking\real_verification'
}
```

Lệnh tạo PNG/JSON/CSV; MP4 và phân tích displacement là bước phân tích sau replay, đã thực hiện riêng bằng dependency hiện có. Không tự chạy camera khi gọi replay.

## Tests và giới hạn

Chạy thực tế:16tracking +9P2/ROI +39calibration +8bridge = **72PASS/0FAIL/0SKIP**. Các test timestamp lỗi/mất detection/đa đối tượng vẫn là unit fixtures, phân biệt với60BMP thật. Source/tests không sửa. HEAD705ecff, index trống; git diff check và746protected hashes kiểm tra riêng trong verification. Thay đổi repo chỉ tài liệu P4/context/FIX_PROGRESS; artifact mới ởignored runtime, không overwrite dữ liệu/model/H.

Chưa có dữ liệu thật cho hai vỉ, mất detection/reassociation, vỉ rời hoàn toàn FOV đủ thời gian expiry, encoder position/clock sync, metric tolerance/BOARD→MACHINE/TCP. Không yêu cầu thu lại chỉ để chứng minh chuyển động clip này: đã có bằng chứng.

**Một cách thu bổ sung nếu muốn kiểm chứng exit/expiry:** dùng lại recorder60frame ởFPS thực31.79, đặt vỉ gần mép ra trong vùng thao tác an toàn khi cơ cấu đã dừng; sau Enter di chuyển bằng tay để vỉ rời hoàn toàn ảnh trước khoảng1.2s, để trống ít nhất20frame cuối (~0.63s, vượt expiry0.6s). Giữ camera/setup, không tự chạy motor, không đổi ngưỡng để ép PASS. Chưa yêu cầu hoặc triển khai capture mới trong phiên này.

**P4 REAL TRACKING — PASS cho một vỉ di chuyển trong FOV.** Standalone AI TEST SIMPLE/FULL dùng chung module là mục tiếp theo khi người dùng duyệt; chưa tạo GUI, chưa PLC LIVE/flying pick. STOP BEFORE COMMIT.
