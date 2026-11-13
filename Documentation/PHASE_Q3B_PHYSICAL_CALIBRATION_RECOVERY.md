# PHASE Q3B — PHYSICAL CAMERA CALIBRATION RECOVERY

Ngày audit: 2026-11-03. Kết luận: **CASE B — PHYSICAL RECAPTURE REQUIRED**.
Root cause của sai số dưới 1 mm vẫn là **NOT VERIFIED**. Không tạo calibration
candidate mới, không nâng validity, không mở camera/PLC/motion.

## 1. Calibration cũ và provenance

Calibration được audit là `9b9d6c46-b2a3-426b-b618-c633b9e94244`, setup
`P1-A-20261016-132546`, source REAL, OpenCV 5.0.0 và ảnh 1280×960.

| Thuộc tính | Bằng chứng |
|---|---|
| Checkerboard A | 15×9 inner corners; 16×10 cells |
| Pitch | +BOARD X = 6 mm; +BOARD Y = 7 mm |
| Corner-grid span | 84×56 mm |
| BOARD frame | O = index 0; +X = 0→1; +Y = 0→15; Z = checkerboard face |
| Pixel frame | Pixel của BMP đã lưu 1280×960; u sang phải, v xuống |
| Software resize/crop | Không có trong tool hoặc artifact |
| Hardware ROI OffsetX/Y | Không được lưu trong artifact, nên NOT VERIFIED |
| Intrinsics/distortion | `lens=null`, `NOT_EVALUATED` |
| Reference image | `A_P1_reference(11).bmp`, SHA256 `9cf39b962149afdbe8c00939c854f3dcddfca2114157a12024fd43354e0e1967` |
| Validation image | `A_P1_validation_6_points.bmp`, SHA256 `c19524cdd96f0c1b4451660b1983baf48d698ec8550a5d821f8bacf2431d3161` |
| Calibration JSON | SHA256 `d42b81edd18bd0f5b8735d4a854092ffc3b420b9e611e70938071cabf16de732` |
| Six-point CSV | SHA256 `f51a63dbf1c04cd51696466c6b02f8fcb3b7e9280e855a36b9382dd3db28f977` |

Source image và validation image là hai file khác hash. Điều đó chỉ chứng minh
khác byte, không chứng minh cách đo vật lý độc lập. Detector chạy lại trên ảnh
reference tìm đủ 135 corner và khớp artifact với RMS/max delta đúng 0 px. Không
có dấu hiệu artifact bị resize, re-index hoặc thay corner sau khi fit.

Artifact không ràng buộc camera serial, OffsetX/OffsetY, exposure, gain, focus và
aperture. Hồ sơ khác trong project dùng serial 22452240, nhưng không được suy
serial đó đã được ghi vào calibration này.

Fit 135 corner được tái xác nhận:

- RMS: 0.0519545113 mm.
- Max: 0.1513677629 mm.
- Đây là fit error trên chính grid dùng dựng H, không phải accuracy độc lập.

## 2. Tái tính sáu điểm độc lập

Phép tính dùng nguyên H, CSV và ảnh đã gắn hash. Residual là `predicted -
expected` trong BOARD.

| Point | Pixel u,v | Expected X,Y mm | Predicted X,Y mm | dX,dY mm | Error mm | Image region |
|---|---|---|---|---|---:|---|
| P1 | 140, 127 | 81.5, 54.0 | 81.541483, 54.326680 | +0.041483, +0.326680 | 0.329303 | TOP LEFT |
| P2 | 1069, 123 | 9.5, 55.0 | 9.488465, 54.491816 | −0.011535, −0.508184 | 0.508315 | TOP RIGHT |
| P3 | 548, 328 | 50.0, 39.0 | 49.715151, 38.559291 | −0.284849, −0.440709 | 0.524751 | TOP LEFT |
| P4 | 215, 702 | 76.0, 10.0 | 75.397345, 9.479158 | −0.602655, −0.520842 | 0.796535 | BOTTOM LEFT |
| P5 | 1141, 667 | 4.0, 13.0 | 4.209863, 12.403731 | +0.209863, −0.596269 | 0.632123 | BOTTOM RIGHT |
| P6 | 620, 775 | 45.0, 4.0 | 44.114328, 3.962000 | −0.885672, −0.038000 | **0.886487** | BOTTOM LEFT |

Tổng hợp:

- RMS 0.6405849804 mm; max 0.8864869098 mm; mean 0.6129189801 mm.
- RMS X/Y = 0.4609126761 / 0.4448692192 mm.
- Bias X/Y = −0.2555608929 / −0.2962205277 mm.
- Sau khi loại bias trung bình, RMS vẫn 0.5072387467 mm. Sai số không phải chỉ
  là một offset cố định có thể sửa an toàn.
- Coverage hull controls / calibration hull = 0.7135872881.
- Dụng cụ ghi trong record là thước thép độ chia 1 mm, uncertainty 0.5 mm.
  Không có RMS/max tolerance được phê duyệt.

File validation cũ mang `VALIDATION_FAILED` vì lượt diagnostic cố ý dùng giới
hạn 0.000001 mm. Điều đó không phải tolerance máy. Dù chọn giới hạn khác, model
raw-H này vẫn không thể thành `VALIDATED_BOARD_ONLY` vì distortion chưa được
đánh giá.

## 3. Root-cause analysis

Các nguyên nhân đã loại bằng evidence:

- Metadata 15×9 inner corners, pitch 6×7 mm và reference-mm khớp hoàn toàn.
- Tráo pitch thành 7×6 mm cho RMS 10.0583 mm.
- Dùng số inner-corner như số interval cho RMS 5.5515 mm.
- Affine trend trên sáu điểm gần identity, singular values 0.9893 và 1.0092;
  không có dấu hiệu đảo trục hoặc scale thô. Leave-one-out của affine vẫn sai
  0.309–1.033 mm, nên không được dùng nó làm correction candidate.
- Reference detector replay delta 0 px; input là pixel của BMP 1280×960 và
  tool không resize.

Các nguyên nhân chưa thể phân biệt bằng dữ liệu hiện tại:

- Lens distortion: H đang fit trực tiếp raw pixel; intrinsics cũ không ổn định
  theo subset và không được ràng buộc chắc chắn với setup A.
- Độ phẳng/độ cao fixture và độ lặp lại đặt bảng.
- Sai số chọn tâm dấu hoặc đo X/Y bằng thước 1 mm.
- Hardware ROI offset/settings vì artifact không ghi.
- Pitch thực và uncertainty của bản in chưa có measurement record bằng dụng cụ
  đủ chính xác cho tolerance gắp.

Metadata có một mâu thuẫn đã chứng minh: measurement record ghi 155 mm là chênh
cao checkerboard–mặt trên vỉ, trong khi handoff P1 sau đó ghi operator đã đính
chính 155 mm là khoảng cách lens→mặt đo. Mâu thuẫn này phải được sửa trong setup
record mới; không sửa JSON cũ và chưa có bằng chứng nó gây ra residual sáu điểm.

Vì vậy root cause cuối cùng là **NOT VERIFIED**. Không được fit correction bằng
sáu điểm rồi dùng chính sáu điểm đó để báo independent PASS.

## 4. Quy trình recapture nhanh nhất

### 4.1 Chuẩn bị vật lý

1. Dừng Vision/Launcher và release camera khỏi Pylon Viewer trước khi đổi owner.
   Conveyor và XYZ giữ dừng theo quy trình an toàn của operator. Q3B không gửi
   bất kỳ lệnh PLC nào.
2. Giữ cố định Basler, lens, aperture và focus. Ghi serial, Width/Height,
   OffsetX/OffsetY, Mono8, exposure, gain và ngày giờ. Tạo setup ID mới; không
   tái dùng `P1-A-20261016-132546`.
3. Đo pitch bảng B và A theo nhiều interval ở ít nhất hai hàng/cột bằng dụng cụ
   có uncertainty nhỏ hơn đáng kể tolerance được duyệt. Ghi dụng cụ, serial,
   resolution, uncertainty và số đọc. Không mặc định lại 6×7 mm từ file cũ.
4. Cố định mặt A đúng pick plane. Đánh dấu O, +X và +Y không đối xứng. Ghi rõ
   khoảng cách lens→plane và khoảng cao giữa plane calibration với feature cần
   gắp; không dùng chung hai đại lượng.

### 4.2 Capture bằng công cụ hiện có

Các bộ cũ được chụp bằng Basler Pylon Viewer. Project hiện không có capture
operator-paced cho nhiều pose; `vision.capture_sequence` chụp burst 40–60 frame
cùng pose nên không phù hợp cho intrinsics. Dùng Pylon Viewer theo từng pose:

1. Xác nhận đúng serial và toàn bộ settings đã ghi; không bật auto exposure/gain
   hoặc đổi focus giữa các ảnh.
2. Bảng B: lưu BMP gốc 1280×960, đủ grid 9×5 inner corners, ở nhiều vị trí,
   khoảng cách và góc nghiêng hai trục. Phủ trung tâm và rìa nhưng vẫn thấy toàn
   bảng, rõ corner. Không dùng screenshot/preview/ảnh resize.
3. Release Pylon Viewer. Không để Vision hoặc utility khác mở camera đồng thời.
4. Bảng A: giữ cùng optical settings, đặt đúng pick plane, chụp một nhóm BMP
   1280×960. Chọn plane image trước khi xem validation error.
5. Tạo validation image riêng sau khi bố trí ít nhất sáu dấu khác grid-fit:
   bốn vùng biên và hai vùng giữa. Đo X/Y độc lập trong BOARD. Pixel lấy từ ảnh
   gốc; không lấy số dự đoán từ H.

### 4.3 Fit và validate offline

PowerShell, thư mục `D:\Blister_AI_System`. Các giá trị được hỏi phải lấy từ
measurement record mới, không copy số nominal cũ nếu chưa đo lại.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$session = 'D:\Blister_AI_System\.runtime\camera_calibration\q3b-physical-<SESSION-ID>'
$setup = Read-Host 'Setup ID moi gom serial/lens/focus/ROI/plane revision'
[double]$pitchX = Read-Host 'Pitch +BOARD X mm da do'
[double]$pitchY = Read-Host 'Pitch +BOARD Y mm da do'
[double]$maxRmsPx = Read-Host 'Intrinsic RMS px gate da duoc review'
[double]$rmsLimit = Read-Host 'Independent RMS mm tolerance da duoc phe duyet'
[double]$maxLimit = Read-Host 'Independent max mm tolerance da duoc phe duyet'
$frameNote = Read-Host 'O, +X, +Y, pick-plane, fixture va marker revision'

& $calPython -X utf8 -B -m vision.calibration intrinsics `
  --images "$session\intrinsics_B\*.bmp" --cols 9 --rows 5 `
  --cell-width-mm $pitchX --cell-height-mm $pitchY --image-size 1280 960 `
  --source REAL --setup-id $setup --max-rms-px $maxRmsPx `
  --report "$session\intrinsics-image-report.json" `
  --output "$session\intrinsics.json"

& $calPython -X utf8 -B -m vision.calibration plane `
  --image "$session\plane_A\plane.bmp" --intrinsics "$session\intrinsics.json" `
  --cols 15 --rows 9 --cell-width-mm $pitchX --cell-height-mm $pitchY `
  --image-size 1280 960 --source REAL --setup-id $setup `
  --frame-note $frameNote --overlay "$session\plane-corners.png" `
  --output "$session\board-plane.json"
```

Dừng để review overlay 0/1/15, ảnh source, K/distortion, per-view residual và
subset stability. Sau khi plane/frame đã được xác nhận, dùng point picker offline:

```powershell
& $calPython -X utf8 -B -m vision.calibration collect-controls `
  --calibration "$session\board-plane.json" `
  --image "$session\validation\validation.bmp" --image-size 1280 960 `
  --setup-id $setup --output "$session\controls-session-01"
```

Chỉ khi measurement record có hai tolerance được phê duyệt, hash còn khớp và
operator đã review frame mới chạy:

```powershell
$controls = "$session\controls-session-01"
$note = Read-Host 'Dung cu, uncertainty, frame/plane va approval reference'
& $calPython -X utf8 -B -m vision.calibration validate `
  --calibration "$session\board-plane.json" `
  --image "$session\validation\validation.bmp" `
  --points "$controls\physical-controls.csv" `
  --rms-limit-mm $rmsLimit --max-error-mm $maxLimit `
  --independent-note $note --frame-confirmed `
  --output "$session\validated-board-only.json"
```

CLI exit 0 chưa thay cho review. Không đổi mặc định Vision sang artifact mới cho
đến khi checklist bên dưới hoàn tất.

## 5. Contract nghiệm thu `VALIDATED_BOARD_ONLY`

Tất cả mục sau phải đạt:

- Source REAL, ảnh gốc/hash/serial/settings/setup ID đầy đủ.
- Pattern, inner-corner count, số cell, pitch X/Y và uncertainty nhất quán.
- Intrinsics có nhiều pose/coverage; K/distortion hữu hạn, per-view residual và
  subset stability được review. Không chỉ dùng global RMS.
- Plane image cùng optical setup và đúng pick plane; overlay 0/1/15 được operator
  xác nhận.
- Validation image tách khỏi fit; controls khác grid corners, không thẳng hàng,
  phủ ít nhất 50% fit hull và phủ vùng gắp.
- RMS và max độc lập đều không vượt tolerance đã duyệt. Tolerance phải được biện
  minh từ kích thước đầu hút, clearance sản phẩm, repeatability XYZ, uncertainty
  fixture/measurement và error budget tổng; không lấy từ fit error.
- Measurement uncertainty phải đủ nhỏ để phân biệt PASS/FAIL tại tolerance đó.
- Resolution, Width/Height, OffsetX/Y, orientation và ROI đúng artifact.
- Operator approval record tham chiếu đúng calibration ID/hash/version.

Khi đạt, artifact chỉ có ý nghĩa BOARD trong vùng validation. Các cờ
`machine_ready` và `eligible_for_motion` vẫn false. BOARD→MACHINE/TCP, Z và
encoder-at-capture là nghiệm thu riêng.

## 6. Artifact và kiểm thử Q3B

Forensic report mới:

```text
.runtime/q3b_calibration_forensics/calibration-9b9d6c46-20261103/forensic-report-v2.json
```

Nó giữ per-point residual, hash, detector replay, metadata hypotheses và mọi cờ
safety false. Field hardware ROI offset là `null/NOT_RECORDED`, không giả định
OffsetX/Y bằng 0. Không file nào là calibration candidate.

Focused offline tests bằng Vision Python:

- Q3B forensic: 3/3 PASS.
- Calibration core: 28/28 PASS.
- P1 physical guards: 11/11 PASS.
- Q3 Pick Target fail-closed: 7/7 PASS.

Không mở camera, PLC, Launcher, database hoặc motion. Không sửa model, ROI,
tracker, Q2 atomic publisher, Mailbox, GXW hay calibration cũ.

## 7. Dữ liệu cần từ PLC/Motion

Sau khi BOARD-only đạt mới nhận:

- MACHINE/CONVEYOR frame: origin, axis direction, unit, revision và relation sau
  HOME.
- XYZ actual-position snapshots, timestamps/epoch, soft limits và forbidden zones.
- TCP/suction offset, tool revision, approach/pick/clearance Z và repeatability.
- Encoder sign, scale, rollover, epoch và cơ chế capture đồng bộ camera.
- Interlocks, conveyor-settled/flying-pick policy, vacuum confirmation và
  identity-correlated ACK/DONE lifecycle.

**NEXT OPERATOR ACTION duy nhất:** chốt tolerance/error budget với cơ khí và đo
lại pitch A/B bằng dụng cụ có uncertainty phù hợp; ghi measurement record trước
khi chụp bộ Q3B mới.
