# CAM-CAL-03 — Intrinsics và kiểm tra calibration thực

## Hiện tại — RECAPTURE B9×5 / A15×9

Đã xử lý bộ mới:24 ảnhB/4 ảnhA, final21 B sau detection/quality review. K/d có nghiệm sốRMS1,800200px nhưng subset distortion chưa ổn định; **PROVISIONAL, chưaH/PICK**. Operator xác nhận spansB48×28/A84×56mm, setup giữ nguyên. Xem [CAM_CAL_RECAPTURE.md](CAM_CAL_RECAPTURE.md) để lấy K/d, RMS từngảnh, stability/exclusions và hướng dẫn controls. Artifacts `output-recapture-01/`; toàn bộ print10/screen/ảnh và báo cáo cũ bên dưới được giữ nguyên. Không còn điều kiện cứng15–25 trước mọi fit.

## Checkpoint trước recapture — numerical fit trên10 ảnh in (2026-10-14)

**CAM-CAL-03 NUMERICAL FIT COMPLETED — PROVISIONAL, NOT STABLE.** Theo quyết định mới của người dùng, đã fit ngay10 BMP bảng in6×7mm, không đợi15–25 ảnh, không trộn mẫu màn hình. CLI hiện có guard8 ảnh nên không cần sửa source/tests hoặc validity. K/d đã tính, RMS1,613912px; leave-one-outfx324,785…1963,573px cho thấy bất ổn rõ. 28/28 focused tests PASS lần này. Plane cũ chưa có hồ sơ physical placement phù hợp nên dừng corrected H/pixel→BOARD; không machine/PICK.

Báo cáo đầy đủ, exact10 files, K/d, per-image/subset/pose, góc35, commands và giới hạn: [CAM_CAL_03_NUMERICAL_FIT.md](CAM_CAL_03_NUMERICAL_FIT.md). Artifacts mới ignored: `.runtime/camera_calibration/output-cam-cal-03-numerical-01/`. Các điều kiện chờ15–25 ảnh và trạng thái chưa fit bên dưới là **lịch sử, đã được yêu cầu mới thay thế**; vẫn giữ để không mất nội dung cũ. Không stage/commit hay truy cập thiết bị.

## Lịch sử tiếp tục — 21 BMP, hai mẫu chuẩn khác nhau (2026-10-14)

**CAM-CAL-03 NEEDS MORE EVIDENCE — trạng thái lịch sử trước quyết định fit10 ảnh.** Các mục preflight10 ảnh và lệnh bên dưới cũng là lịch sử. **Không chạy wildcard toàn thư mục intrinsics với pitch6×7mm:** thư mục chứa hai mẫu chuẩn có kích thước vật lý khác nhau. Quyết định fit mới ở đầu tài liệu thay điều kiện chờ số lượng ảnh của checkpoint này.

### 1. Git và source

- HEAD `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`; S-V0.3 đã commit riêng. Index trống; calibration vẫn uncommitted. Giữ nguyên source/tests và artifacts CAM-CAL-01/02/03 cũ.
- Đọc AGENTS/context/source và kiểm tra lại `intrinsics --help`. CLI hiện dùng **một grid vật lý chung cho toàn bộ ảnh trong một lần fit**. Không tự trộn bảng in 6×7 mm với mẫu màn hình khác pitch, không đổi 6/7 theo chiều xoay ảnh.
- `index=15*r+c`, X=6*c, Y=7*r chỉ áp cho bảng in đã xác nhận: 135 điểm, span84×56 mm. Gốc index0 có thể đảo 180° trên mẫu đối xứng; phải đánh dấu gốc vật lý để plane registration, không coi index35 là mã cố định của cùng một điểm qua mọi ảnh.

### 2. Dataset thực và phân nhóm

Operator chỉ dẫn `.runtime/cam-cal-02/`. Tìm thấy **11 BMP mới** 15-13-50…15-15-22, copy nguyên byte vào `.runtime/camera_calibration/intrinsics/`, giữ nguyên bản gốc và 10 ảnh cũ. Tổng21 ảnh, tất cả1280×960; không có SHA trùng. Ảnh thumbnail/overlay chỉ để review, không dùng làm input.

| Nhóm | Số ảnh | Đủ135 góc | Trạng thái |
|---|---:|---:|---|
| Bảng in, 14-42-02…14-43-18 | 10 | 10 | Chưa đủ15–25 views, thiếu tilt rõ và còn nhạy định vị |
| Mẫu màn hình4×4mm, 15-13-50…15-15-22 | 11 | 7 | Span56×32mm; thiếu views/tilt |
| Tổng kiểm tra detection | 21 | 17 | **Không phải17 views cùng geometry đã được duyệt để fit** |

Operator xác nhận mẫu mới hiển thị trên màn hình; camera/lens/focus/ROI giữ nguyên. Sau làm rõ: **42×65mm là kích thước ảnh hiển thị, ô đen/trắng4×4mm**. Dùng pitch4mm trên cả hai trục, expected inner-corner span **14×4=56mm và8×4=32mm**. Đây là số đo operator cung cấp, chưa có uncertainty/đo span độc lập hoặc xác nhận zoom giữ nguyên cả11 ảnh. Không suy pitch từ kích thước ảnh42×65mm, không tái sử dụng6×7mm cho mẫu mới. Bản copy theo nhóm nằm tại `intrinsics/screen_4mm/`; bản copy21 ảnh ở thư mục cha và bản gốc được giữ nguyên.

Bốn ảnh reject: `Image__2026-10-14__15-13-50.bmp`, `...15-15-10.bmp`, `...15-15-17.bmp`, `...15-15-22.bmp`. Cả SB và detector classical đều không trả được grid135. Kiểm tra ảnh thấy mẫu trong khung; không gán nguyên nhân crop/occlusion khi chưa chứng minh. Có vùng trắng bão hòa và mẫu thiếu viền trắng liên tục; đây là yếu tố cần kiểm tra, **không phải nguyên nhân lỗi đã xác nhận**. Không vá góc, không dùng partial grid, không xóa ảnh gốc.

### 3. Chất lượng, ordering và pose

17 grid có cùng dấu định hướng cell, không thấy hàng/cột bị gấp hoặc nhảy thứ tự trong kiểm tra local topology. 16 ảnh dùng SB; ảnh14-42-55 dùng fallback classical+subpixel5. Ordering hình học này không tự xác nhận pitch vật lý hoặc gốc đánh dấu.

| Chỉ báo trên ảnh gốc | Bảng in10 | Màn hình7 |
|---|---:|---:|
| Hull grid / diện tích ảnh | 65,71–66,99% | 27,25–27,40% |
| Tỷ số max/min mẫu số homography grid→pixel | 1,0209–1,0373 | 1,0062–1,0285 |
| RMS fit homography grid→pixel (px) | 1,731–4,097 | 0,154–0,192 |
| Pixel trắng >=253 trong hull | 30,0–35,6% | 48,9–53,4% |
| Variance Laplacian trong hull | 92,9–98,5 | 204,6–301,0 |

Mẫu mới xoay rõ trong mặt ảnh, nhưng phối cảnh thay đổi ít; chưa chứng minh đủ tilt quanh **cả hai trục**. Tỷ số homography chỉ là chỉ báo2D, không phải góc nghiêng đã hiệu chuẩn. RMS homography nhỏ không phải RMS intrinsic, cũng không phải sai số mm độc lập. Không áp ngưỡng blur/saturation tự đặt: Laplacian phụ thuộc scale/texture, vùng trắng của checkerboard có thể bão hòa mà không đủ để kết luận ảnh vô dụng.

Không có bản sao nguyên byte; cặp gần nhất khác khoảng20,26px RMS góc sau khi cho phép đảo thứ tự180° (không đăng ký tịnh tiến/xoay). Vì vậy không có duplicate cứng, nhưng **khác pixel chưa chứng minh pose độc lập hữu ích**. Grid-line residual tối đa2,86–5,60px ở bảng in và0,27–0,39px ở màn hình; chưa tách được distortion, localization và độ phẳng. Cần kiểm tra phẳng bằng đo thực, không suy ra giấy cong từ một residual.

### 4. Góc35

Giữ nguyên chứng cứ ảnh13-05-01: index35=(806,28656;673,60156)px, raw-plane fit max0,822872mm; subpixel11/15 dịch9,76089/10,16841px. Đây là nhạy định vị cục bộ, chưa là ground truth. Không thay detector hoặc điểm để ép sai số thấp.

Trong bộ mới, chẩn đoán subpixel11 tại index35 dịch0,493–3,415px trên10 ảnh in và0,016–0,267px trên7 ảnh màn hình. Hai mẫu khác nhau và origin có thể đảo nên **không thể nói mẫu màn hình đã sửa góc35 của bảng in**. Tất cả grid đủ góc có topology nhất quán; chưa có bằng chứng lỗi đổi hàng/cột, nhưng cũng chưa xác nhận nguyên nhân duy nhất là detector, chất lượng in, phẳng hay ánh sáng. Cần chụp lại đúng vùng có đánh dấu vật lý, giữ bảng phẳng, tránh chói, lưu ảnh rõ để đối chiếu; không dùng các điểm tinh chỉnh làm validation controls.

### 5. Intrinsics, stability, plane và validation

- **K/distortion/per-view reprojection/overall reprojection: NOT_AVAILABLE, chưa fit.** Lý do: hai geometry khác nhau, nhóm in10 và nhóm màn hình7 chưa đạt15–25 ảnh đủ chất lượng/tilt; pitch màn hình4×4mm đã được operator xác nhận nhưng zoom xuyên bộ ảnh/uncertainty còn thiếu. Chưa có intrinsic RMS threshold đã thống nhất. Không chọn threshold lớn để tạo candidate giả đạt.
- **Stability: NOT_EVALUATED**, chưa so subset K/d. Sau khi đủ một nhóm hợp lệ: fit toàn bộ qua CLI hiện có, so subset cân bằng có cả hai trục nghiêng, so fx/fy/cx/cy/d và displacement khử méo trên ROI; giữ cùng mô hình/tiêu chí, không chọn subset vì nó cho RMS thấp nhất. Không dùng bộ7 màn hình làm calibrated intrinsics.
- `plane/` và `validation/` vẫn **0 file**. Không dùng ảnh màn hình đang xoay thay reference plane, không mặc định ảnh CAM-CAL-02 ở đúng cao độ vỉ. Chưa có corrected H, undistorted calibration preview hoặc dự đoán BOARD mới.
- Independent controls, RMS/max/mean/bias mm: **NOT_AVAILABLE**, không điền0. Chưa có >=6 controls đo độc lập, ảnh riêng, uncertainty, frame/cao độ và tolerance được duyệt.
- Raw transform CAM-CAL-02 giữ nguyên **PROVISIONAL**; khả năng dùng mapping **INVALID**, calibration_valid=false, machine_ready=false. BOARD mm chưa gantry ABS/PICK. Không có optical calibration VALID.

### 6. Lệnh đã chạy và artifacts

Terminal **Windows PowerShell**, thư mục `D:\Blister_AI_System`. Đã chạy kiểm tra Git, inventory/hash/detection/quality bằng Python offline và helper chẩn đoán dưới đây; **không chạy lệnh tạo intrinsics/plane/validate/predict mới**. Các lệnh fit ở phần lịch sử chỉ là hướng dẫn có điều kiện, không được áp wildcard vào folder đang trộn hai geometry.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
& $calPython -X utf8 -B -m vision.calibration intrinsics --help
git rev-parse HEAD
git status --short
git diff --cached --stat
Get-ChildItem -LiteralPath 'D:\Blister_AI_System\.runtime\camera_calibration\intrinsics' -File -Filter '*.bmp'
& $calPython -X utf8 -B '.runtime\camera_calibration\output-cam-cal-03-followup-01\inspect_saved_points.py'
```

Helper là audit một lần trên các ảnh/điểm đã lưu, không phải tool calibration mới. Lần đầu đã tạo `ordering-and-detector-audit.json`; chạy lại sẽ từ chối ghi đè. Muốn tái hiện, copy helper và `quality-report.json` vào **thư mục output review mới**, rồi chạy helper ở đó; các input image paths vẫn là đường dẫn tuyệt đối thật.

Lệnh **dự kiến cho nhóm màn hình, CHƯA CHẠY**: chỉ thực hiện sau khi đủ15–25 ảnh được review về geometry/zoom/tilt, đã thống nhất intrinsic RMS và setup revision. Ngay lúc này nhóm chỉ7 detection nên không chạy. Không lấy ngưỡng RMS này làm tolerance gắp.

```powershell
$calSetup = Read-Host 'Setup revision camera/lens/focus/ROI da xac nhan'
[double]$calIntrinsicLimit = Read-Host 'Nguong intrinsic RMS px da thong nhat'
$calNextOutput = 'D:\Blister_AI_System\.runtime\camera_calibration\output-screen4mm-reviewed-01'
if (Test-Path -LiteralPath $calNextOutput) { throw 'Chon output moi, khong ghi de' }
New-Item -ItemType Directory -Path $calNextOutput | Out-Null
& $calPython -X utf8 -B -m vision.calibration intrinsics --images 'D:\Blister_AI_System\.runtime\camera_calibration\intrinsics\screen_4mm\*.bmp' --cols 15 --rows 9 --cell-width-mm 4 --cell-height-mm 4 --image-size 1280 960 --source REAL --setup-id $calSetup --max-rms-px $calIntrinsicLimit --report "$calNextOutput\intrinsics-image-report.json" --output "$calNextOutput\intrinsics.json"
if ($LASTEXITCODE -ne 0) { throw 'Candidate failed; doc report, khong tiep plane' }
```

Kết quả mong đợi sau đủ dữ liệu: JSON candidate và image report. Exit0 vẫn chưa chứng nhận optical validity; cần review accepted/rejected, residuals, pose/subset stability. Tham số4/4 chỉ dành cho màn hình đã đo, không áp cho bảng in6/7.

Outputs đều Git-ignored trong `.runtime/camera_calibration/output-cam-cal-03-followup-01/`: `quality-report.json`, `ordering-and-detector-audit.json`, `contact-sheet-review-only.png`,17 overlays `*-corners.png`, `baseline.json`, `status-and-missing-evidence.json`, `dataset-groups.json`, `preservation-check.json`. Các JSON quality là **diagnostic**, không giả danh intrinsic calibration JSON. Giữ nguyên artifacts cũ.

### 7. Đo/chụp tiếp theo

1. Ô màn hình4×4mm đã xác nhận. Đo kiểm tra span14 khoảng theo chiều15 góc (expected56mm),8 khoảng theo chiều9 góc (expected32mm); đo lặp ở vài hàng/cột và ghi uncertainty. Xác nhận zoom không đổi trong11 ảnh và các ảnh bổ sung. Kích thước ảnh42×65mm không phải span góc trong.
2. Ưu tiên tiếp tục **nhóm màn hình4mm**, lưu ảnh mới vào `intrinsics/screen_4mm/`. Bổ sung8–10 ảnh đạt để từ7 lên15–17; nếu có ảnh reject cần chụp thêm. Không fit chung hai mẫu bằng CLI hiện tại. Hoàn thiện15–25 views tốt của cùng mẫu: nhóm nghiêng trái/phải, trước/sau và kết hợp hai trục, di chuyển phủ vùng dùng; gợi ý thao tác15–30° nếu giữ được đủ bảng và focus (đây là hướng dẫn chụp, không phải góc đã đo/điều kiện pass). Không chỉ xoay bảng trên mặt băng. Bảng phẳng, full135 góc, có lề, ảnh gốc1280×960. Giữ camera/lens/focus/ROI và zoom mẫu không đổi; không tự khởi động camera.
3. Kiểm tra chói/bão hòa và giao ô; dùng viền trắng quanh mẫu để hỗ trợ detector theo [OpenCV calibration documentation](https://docs.opencv.org/4.8.0/d9/d0c/group__calib3d.html). Không khẳng định việc thêm viền tự chữa bốn ảnh lỗi. Nếu đổi điều kiện thu ảnh, ghi lại setting và không trộn calibration giữa các setup chưa đối chiếu.
4. Cung cấp ảnh riêng trên reference plane tại cao độ feature vỉ, dấu gốc/+X/+Y, bằng chứng độ phẳng; lưu `plane\reference.bmp`. Đo >=6 controls độc lập phủ usable ROI, ảnh riêng và `validation\controls.csv` với header `u,v,x_mm,y_mm`, ghi phương pháp/uncertainty. Chốt intrinsic RMS px và tolerance RMS/max mm theo yêu cầu sử dụng, không suy từ fit error.
5. Sau khi BOARD validation đạt mới thiết kế/đo registration BOARD→gantry sau HOME, hướng trục, TCP/offset/Z và controls kiểm chứng riêng. Chưa thực hiện bước này, không phát lệnh máy.

### 8. Thay đổi và kiểm chứng

Chỉ cập nhật tài liệu CAM_CAL_03/context/FIX_PROGRESS/handoff và artifacts ignored; không sửa calibration source/tests, backend/SCADA, worker/model. Kiểm tra thực hiện: inventory/hash, detection cả hai nhánh, topology/quality audit và Git/ignore. **28/28 là checkpoint trước**, không tuyên bố đã chạy lại tests không đổi. Không PLC/camera startup/motion/tracking/Product Sensor/Digital Twin, không stage/commit/tag/push. Bàn giao kiểm tra hash cuối được lưu trong `preservation-check.json`.

**CAM-CAL-03 NEEDS MORE EVIDENCE — STOP trước physical calibration fit.**

---

## Lịch sử preflight trước khi bổ sung11 ảnh màn hình

Ngày 2026-10-14. **CAM-CAL-03 AWAITING REAL IMAGES**. Dừng phần hiệu chuẩn thực vì chưa đủ bộ ảnh/đo độc lập. Mapping vẫn **INVALID** để sử dụng; không có tọa độ PICK/gantry được xác minh.

## 1. Git và source

HEAD thực tế `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, S-V0.3 commit riêng. Đầu task chỉ có hai tài liệu context/progress modified và CAM-CAL-01/02 source/tests/docs untracked; index trống. Giữ nguyên tool `vision.calibration` và toàn bộ tests; không stage/commit.

Đã đọc AGENTS/context/CAM_CAL_01/CAM_CAL_02/handoff và source. CLI có đủ `intrinsics`, `plane`, `validate`, `predict`; hai bước ô riêng được hỗ trợ. `grid(15,9,cell_width_mm=6,cell_height_mm=7)` tạo 135 điểm từ (0,0) tới (84,56) mm. Các số đo bảng và span hiện do người dùng xác nhận, không phải agent đo trên máy.

Source intrinsics kiểm tra tối thiểu 8 views, ảnh trùng/gần trùng, K hợp lệ và RMS toàn bộ/từng ảnh. **Những kiểm tra này chưa tự chứng minh độ đa dạng pose hoặc tính ổn định K/d.** CAM-CAL-03 yêu cầu 15–25 ảnh chất lượng; không hạ điều kiện xuống 8 chỉ vì CLI cho phép. Không sửa tool để vượt điều kiện dữ liệu. Kết quả 28/28 tests là checkpoint CAM-CAL-02; không chạy lại suite không đổi chỉ để báo kết quả mới.

## 2. Dữ liệu thật hiện có

Đã tạo đúng ba thư mục Git-ignored:

```text
D:\Blister_AI_System\.runtime\camera_calibration\intrinsics\
D:\Blister_AI_System\.runtime\camera_calibration\plane\
D:\Blister_AI_System\.runtime\camera_calibration\validation\
```

Trong lúc kiểm tra, bộ ảnh tại `.runtime/cam-cal-02` được thay đổi từ bên ngoài task. Báo cáo hiện tại sử dụng **snapshot mới nhất v3**, không dùng kết quả bộ ảnh cũ:

- Bộ đầu: 15 BMP `14-23-26`…`14-24-31`, chỉ 1 ảnh (`14-24-14`) tìm đủ 135 góc; nhiều ảnh cắt bảng ở biên. Các file này sau đó không còn ở vị trí cũ. Inventory/contact sheet đầu chỉ giữ làm lịch sử kiểm tra.
- Bộ mới nhất: **10 BMP khác nhau**, 1280×960, đủ **135/135 góc trong ở cả 10 ảnh**. Đã copy nguyên byte từ `.runtime/cam-cal-02` sang `camera_calibration/intrinsics`, không resize/crop ảnh đầu vào, không sửa bản gốc.
- `plane/` và `validation/` hiện chưa có ảnh hay CSV controls. Ảnh plane cũ CAM-CAL-02 vẫn nằm nguyên trong thư mục cũ, không tự đưa vào thư mục plane mới như thể mặt phẳng/setup đã xác nhận.

Tên 10 file hiện dùng:

```text
Image__2026-10-14__14-42-02.bmp
Image__2026-10-14__14-42-16.bmp
Image__2026-10-14__14-42-23.bmp
Image__2026-10-14__14-42-30.bmp
Image__2026-10-14__14-42-50.bmp
Image__2026-10-14__14-42-55.bmp
Image__2026-10-14__14-43-03.bmp
Image__2026-10-14__14-43-08.bmp
Image__2026-10-14__14-43-13.bmp
Image__2026-10-14__14-43-18.bmp
```

Kết quả và SHA-256 từng file: `.runtime/camera_calibration/output-cam-cal-03/dataset-inventory-v3.json`. Contact sheet v3 chỉ resize để xem tổng quan; **calibration/detection dùng ảnh gốc**, không dùng contact sheet.

## 3. Intrinsics và pose diversity

**Chưa tính intrinsics:** 10 ảnh chưa đạt 15–25 ảnh theo yêu cầu, chưa có xác nhận setting/focus/ROI không đổi và chưa có ngưỡng intrinsic RMS pixel được chốt. K=null, distortion=null, reprojection RMS=null, numerical stability=NOT_EVALUATED. Không công bố calibrated intrinsics từ một ảnh cũ hoặc từ bộ thiếu điều kiện.

Quan sát mới: bảng vẫn gần phủ toàn FOV, chủ yếu thay đổi vị trí/xoay trong ảnh. Hull các góc trong chiếm khoảng **65,71–66,99%** diện tích ảnh. Tỉ lệ max/min mẫu số homography board→image khoảng **1,021–1,037** chỉ là chỉ số phối cảnh 2D; **không phải góc nghiêng camera-board**, không đủ chứng minh tilt đa dạng hoặc sự ổn định K/d. Không giải pose thật khi chưa có K đáng tin.

Khi có đủ ảnh cần review: đủ góc/không nhòe/chói/cắt biên; phân bố vị trí/scale và tilt hai trục; per-view reprojection residual theo vị trí; tính hữu hạn và hợp lý của K/d; độ ổn định K/d và vị trí khử méo khi fit các nhóm ảnh độc lập/bỏ từng view. RMS nhỏ một mình không chứng minh model ổn định. Không loại điểm/ảnh chỉ nhằm hạ RMS mà không ghi lý do.

## 4. Ordering, plane và giữ đúng 6/7 mm

`--cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7` luôn mô tả **trục vật lý của bảng**: ID 0→1 là bước cột 6 mm, ID 0→15 là bước hàng 7 mm. Nếu bảng xoay trong ảnh, vector +X có thể hướng lên/xuống; không tráo 6/7 theo chiều ngang/dọc màn hình. Không tự đổi sang cols=9/rows=15 mà giữ nguyên pitch. Review ảnh đánh số và dấu vật lý ở lề cho mỗi setup. Bảng đối xứng có thể đảo 180° thứ tự index, cần phân biệt với đổi trục metric.

Chưa có actual intrinsics và ảnh được xác nhận nằm đúng mặt phẳng conveyor, nên **chưa chạy plane mới**. Không tạo undistorted preview giả khi K/d chưa có. CAM-CAL-02 vẫn là H raw provisional với fit RMS 0,111725 mm/max 0,822872 mm. Không có so sánh corrected-vs-raw hợp lệ ở CAM-CAL-03; chưa chuyển BOARD mm sang gantry ABS mm.

## 5. Validation độc lập

Chưa có CSV/ảnh controls, chưa có tolerance được duyệt. X/Y residual, Euclidean error, mean, RMS, max và bias độc lập đều **null/NOT_AVAILABLE**, không điền 0. Không gọi `validate --frame-confirmed` khi chưa xác nhận frame và số đo.

Cần ít nhất 6 điểm đo thật **khác các góc dùng fit**, trải đều tâm/biên và nằm trong vùng sử dụng. Theo tool hiện tại hull controls phải phủ >=50% hull fit; đây chỉ là guard độ phủ. `u,v` đo trên ảnh gốc, `x_mm,y_mm` đo độc lập trong cùng BOARD, không tính ngược từ H để làm đáp án. Ghi thiết bị/cách đo, uncertainty, cao độ/độ phẳng, mốc vật lý và thời điểm. Không di chuyển hệ mốc giữa plane và controls nếu chưa đo phép chuyển frame.

## 6. Điều tra góc 35 trên ảnh cũ

Ảnh cũ `Image__2026-10-14__13-05-01.bmp`, index 35: pixel lưu `(806,28656;673,60156)`, nominal `(30;14)` mm. Residual fit cũ `(-0,707164;-0,420758)` mm, Euclidean **0,822872 mm**.

Đã xem crop gốc quanh góc và thử `cornerSubPix` riêng để chẩn đoán, không thay artifact/source:

| Half-window | Pixel tinh chỉnh | Dịch so với điểm cũ |
| --- | --- | --- |
| 5 px | (806,28656;673,60156) | 0 px |
| 11 px | (797,72522;668,91345) | 9,76089 px |
| 15 px | (797,37000;668,71368) | 10,16841 px |

Crop cho thấy giao cạnh cần định vị nằm gần nhóm kết quả cửa sổ lớn hơn. Độ nhạy theo cửa sổ là bằng chứng nghi ngờ **sai định vị detector/subpixel cục bộ**, chưa là chứng minh vị trí vật lý đúng hoặc toàn bộ nguyên nhân (print/flatness/lens/lighting). Không dùng điểm tinh chỉnh làm control độc lập, không thay điểm cũ hoặc refit H để che max error. Cần chụp lặp vùng đó rõ nét, kiểm tra giấy/phẳng/ánh sáng và so sánh các góc tương tự trước khi quyết định sửa detector.

Evidence: `corner-35-original-crop.png` và `corner-35-investigation.json` trong output-cam-cal-03. Crop là ảnh phân tích, không phải ảnh calibration.

## 7. Hướng dẫn chụp bổ sung cho operator

1. Giữ camera cố định, lens 8 mm và focus/aperture/ROI/binning/rotation không đổi; ghi serial/settings. Ảnh camera nguyên 1280×960, BMP/PNG, không preview trình duyệt hoặc ảnh YOLO vẽ bbox.
2. Bổ sung **ít nhất 5 ảnh hợp lệ** để đạt 15, nên hoàn thiện bộ 15–25 ảnh có đa dạng thực. Di chuyển/nghiêng **bảng chuẩn** quanh cả hai trục, không chỉ xoay trong mặt ảnh hoặc dịch bảng đến bị cắt. Có nhóm nghiêng trái/phải và trước/sau; bảng luôn phẳng cứng, đầy đủ 15×9 góc và có lề. Giữ chắc bảng, ảnh không nhòe/chói.
3. Bảng gần kín FOV nên dịch chuyển vừa đủ để toàn bảng vẫn trong khung. Nếu không đủ không gian để lấy đa dạng pose mà giữ đủ bảng, báo giới hạn bố trí; không cắt bảng, ghép góc, resize hoặc đổi kích thước ô trong phần mềm để bù. Không tự đổi camera mounting/settings giữa bộ ảnh.
4. Lưu ảnh intrinsics mới trong `D:\Blister_AI_System\.runtime\camera_calibration\intrinsics\`, tên mới, không ghi đè. Các ảnh cắt biên không được bù bằng bản copy của ảnh tốt.
5. Đặt bảng đúng cao độ mặt đặc trưng vỉ ở vùng camera, ghi dấu gốc/+X/+Y vật lý; chụp ảnh riêng và lưu `plane\reference.bmp`. Đây là tên đích cần operator cung cấp, **chưa có file**.
6. Đo >=6 controls độc lập, chụp riêng cùng mặt phẳng/setup; lưu `validation\reference-check.bmp` và `validation\controls.csv`, header `u,v,x_mm,y_mm`. Ghi chứng cứ đo trong `validation\measurement-notes.txt`. Không tạo dòng dữ liệu mẫu thay cho số đo thật.
7. Cung cấp ngưỡng intrinsic RMS px, validation RMS mm/max mm đã được lựa chọn/duyệt theo yêu cầu sử dụng. Chưa có tolerance gắp mặc định. Không thao tác PLC/motion để thực hiện lệnh phần mềm trong tài liệu này.

## 8. Lệnh PowerShell tái hiện

Terminal **Windows PowerShell**, chạy từ `D:\Blister_AI_System`. Đã kiểm tra tên tham số với CLI `intrinsics --help` và `validate --help`. Các lệnh tạo calibration bên dưới **chưa chạy**; chỉ dùng sau khi đủ dữ liệu/kiểm tra ở mục 7. Không lấy việc CLI exit 0 làm chứng nhận readiness.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calRoot = 'D:\Blister_AI_System\.runtime\camera_calibration'
& $calPython -X utf8 -B -m vision.calibration intrinsics --help
& $calPython -X utf8 -B -m vision.calibration validate --help
Get-ChildItem -LiteralPath "$calRoot\intrinsics" -File -Filter '*.bmp'
```

Tạo candidate intrinsics sau khi có 15–25 BMP tốt. Không dùng threshold suy đoán: nhập giá trị đã thống nhất. Chọn output mới; tool không ghi đè file cũ.

```powershell
$calImages = @(Get-ChildItem -LiteralPath "$calRoot\intrinsics" -File -Filter '*.bmp')
if ($calImages.Count -lt 15 -or $calImages.Count -gt 25) { throw 'Chon 15-25 anh BMP goc cho bo review; khong fit khi chua du.' }
$calSetup = Read-Host 'Setup revision da xac nhan (camera/lens/focus/ROI)'
[double]$calIntrinsicLimit = Read-Host 'Nguong RMS intrinsic px da thong nhat'
$calOutput = "$calRoot\output-reviewed-01"
if (Test-Path -LiteralPath $calOutput) { throw 'Chon ten output moi; khong ghi de.' }
New-Item -ItemType Directory -Path $calOutput | Out-Null
& $calPython -X utf8 -B -m vision.calibration intrinsics --images "$calRoot\intrinsics\*.bmp" --cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id $calSetup --max-rms-px $calIntrinsicLimit --report "$calOutput\intrinsics-image-report.json" --output "$calOutput\intrinsics.json"
if ($LASTEXITCODE -ne 0) { throw 'Intrinsic candidate failed; xem report anh.' }
```

**Dừng review** accepted/rejected, ordering, đa dạng pose, K/d stability và residual trước plane. Bộ input có 15 ảnh nhưng chỉ vài ảnh được nhận vẫn chưa đạt yêu cầu task. Chưa thực hiện review stability trên dataset thiếu hiện tại.

Sau review intrinsics và xác nhận ảnh `plane\reference.bmp`/cao độ/frame:

```powershell
$calFrameNote = Read-Host 'Mo ta dau goc 0, +X, +Y va cao do mat phang da xac nhan'
& $calPython -X utf8 -B -m vision.calibration plane --image "$calRoot\plane\reference.bmp" --intrinsics "$calOutput\intrinsics.json" --cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id $calSetup --frame-note $calFrameNote --overlay "$calOutput\plane-raw-corners.png" --output "$calOutput\plane.json"
if ($LASTEXITCODE -ne 0) { throw 'Plane failed; khong validate tiep.' }
```

CLI hiện tạo overlay trên ảnh raw, **không có option undistorted-preview**. Đoạn offline dưới dùng K/d thật vừa lưu và hàm hiện có để xuất preview khử méo tại cùng kích thước/K; không có camera access và không tạo công cụ calibration khác:

```powershell
@'
import sys
from pathlib import Path
import cv2
from vision.calibration.core import load_model, read_image, lens_arrays, undistort, overlay
out = Path(sys.argv[1])
m = load_model(out / 'plane.json', 'plane')
im = read_image(m['reference_image']['path'], m['image_size_px'])
k, d = lens_arrays(m['lens'])
preview = cv2.undistort(im, k, d, None, k)
p = undistort(m['reference_pixels'], m['lens'])
overlay(out / 'plane-undistorted-corners.png', preview, p, 15, 9)
'@ | & $calPython -X utf8 -B - $calOutput
```

Chỉ sau review overlay/frame và có controls/limits được duyệt:

```powershell
[double]$calRmsMm = Read-Host 'Nguong RMS mm da duyet'
[double]$calMaxMm = Read-Host 'Nguong MAX mm da duyet'
$calIndependentNote = Read-Host 'Cach do doc lap, uncertainty, frame va chung cu tolerance duyet'
& $calPython -X utf8 -B -m vision.calibration validate --calibration "$calOutput\plane.json" --image "$calRoot\validation\reference-check.bmp" --points "$calRoot\validation\controls.csv" --rms-limit-mm $calRmsMm --max-error-mm $calMaxMm --independent-note $calIndependentNote --frame-confirmed --output "$calOutput\validated-plane.json"
if ($LASTEXITCODE -ne 0) { throw 'Validation khong dat; doc residual report, khong dung mapping.' }
& $calPython -X utf8 -B -m vision.calibration predict --calibration "$calOutput\validated-plane.json" --pixel 640 480 --image-size 1280 960 --setup-id $calSetup | Set-Content -LiteralPath "$calOutput\prediction.json" -Encoding UTF8
```

Pixel 640/480 là vị trí ví dụ để kiểm tra API, không phải điểm gắp hoặc control đo thật. Luôn đọc validity/reasons; BOARD valid chỉ có phạm vi BOARD, chưa gantry ABS.

## 9. Outputs, missing evidence và kiểm chứng

Outputs hiện thực sự có, đều ignored:

- `dataset-inventory-v3.json`: danh sách mới nhất, original/copy paths, SHA-256, size, full-grid detection/corners.
- `contact-sheet-v3-review-only.png` và 10 ảnh `*-corners.png`: chỉ để review; không thay ảnh đầu vào.
- `corner-35-original-crop.png`, `corner-35-investigation.json`: bằng chứng chẩn đoán cục bộ.
- `status-and-missing-evidence.json`: source/validity, pose-geometry metrics, null kết quả chưa có, checklist và tham chiếu checkpoint cũ.

Chưa tạo intrinsic calibration JSON, corrected plane JSON, undistorted preview, independent residual report đầy đủ hoặc dự đoán mới vì thiếu điều kiện. Status report không giả danh calibration artifact. Không thêm ảnh/measurement giả hoặc dùng ảnh bài giảng/dự án khác. Chưa đánh dấu phần chưa thực hiện là PASS.

Thiếu: >=5 view tốt bổ sung và đa dạng tilt được review; xác nhận cùng optical setup; ảnh plane và gốc/hướng/cao độ/phẳng; ảnh validation + >=6 controls đo độc lập/uncertainty; limits approved; review stability K/d. Các yêu cầu BOARD→gantry, HOME/TCP/Z vẫn thuộc bước sau, không thao tác máy ở đây.

## 10. Bàn giao

Source/tests CAM-CAL-01/02 giữ nguyên. Chỉ thêm báo cáo CAM-CAL-03, cập nhật context/progress/handoff và artifacts ignored. Không sửa worker/model/FastAPI/WebSocket/SCADA, không dependency install, PLC/camera access, motion, conveyor tracking, Product Sensor hoặc Digital Twin. Không stage/commit.

Kiểm tra bàn giao cuối: SHA-256 **157 tệp có sẵn ngoài ba tài liệu cập nhật không đổi**, gồm toàn bộ calibration source/tests và worker/model. 10 BMP bản copy khớp inventory, 10 bản gốc vẫn còn; đếm cuối intrinsics=10, plane=0, validation=0. Whitespace/`git diff --check` PASS; cả bốn thư mục dữ liệu/output Git ignored, index trống, HEAD giữ `705ecff`.

**CAM-CAL-03 AWAITING REAL IMAGES** — operator chuẩn bị ảnh/đo theo mục 7; dừng physical calibration stage.
