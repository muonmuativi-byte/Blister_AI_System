# CAM-CAL-02 — REAL checkerboard calibration

Ngày 2026-10-14. **CAM-CAL-02 READY FOR REVIEW**. Mapping thô **PROVISIONAL**, chưa calibration VALID và chưa dùng cho PICK. Không commit, không chạy thiết bị.

## 1. Git HEAD và working tree

HEAD đã xác minh: `705ecff2aa28b64fcf5f90fc667419e802ffbe0c` — `feat: integrate basler vision live preview into scada`. Điều kiện S-V0.3 commit riêng đã đạt.

Đầu task: `PROJECT_CONTEXT.md`, `Documentation/FIX_PROGRESS.md` modified; CAM-CAL-01 untracked gồm `Documentation/CAM_CAL_01.md`, `VISION_PICK_HANDOFF.md`, `tests/test_camera_calibration.py`, `vision/calibration/` (3 Python files). Index trống. Giữ toàn bộ công việc này; không reset/stage/commit. Các trạng thái `af36758`/S-V0.3 chưa commit trong CAM-CAL-01 là lịch sử, không phải trạng thái hiện tại.

## 2. Review công cụ và thay đổi giới hạn

Đã đọc AGENTS, context, CAM_CAL_01, VISION_PICK_HANDOFF và source/test. Trước sửa, `grid()` nhân cả hai trục bằng `square_mm`; CLI bắt buộc `--square-mm`. Vì vậy **chưa hỗ trợ bảng 6×7 mm**, không được dùng 6 hoặc 7 làm một hệ số chung.

Bổ sung ngay trong công cụ hiện hữu:

```text
--cell-width-mm 6 --cell-height-mm 7
```

`--square-mm` còn tương thích cho bảng thực sự vuông; không được trộn với hai tham số mới. Bắt buộc cung cấp cả width/height hữu hạn, dương. Board point `(j,i)=(j*6,i*7)` mm. Metadata lưu riêng `cell_width_mm`, `cell_height_mm`, `corner_grid_span_mm`; không thêm `square_mm` gây hiểu nhầm cho bản rectangular. Schema v1 được mở rộng metadata, vẫn đọc artifact cũ. Quy trình detector/intrinsics/H/validation/predict được giữ nguyên.

Người dùng xác nhận pitch ngang **6 mm**, dọc **7 mm**; detector xác nhận **15×9=135 góc trong**. Span suy ra là **84×56 mm** (14 và 8 khoảng), chưa phải phép đo độc lập chiều dài toàn lưới. Đơn vị kết quả mm, không phải tọa độ máy.

## 3. Ảnh thật đã tìm thấy

Tìm BMP trong repository, khu vực tài liệu dự án `D:\KhoaHocDoAn`, Downloads/Desktop/Pictures. Không lấy các ảnh bài giảng/VisionPro/dự án pin khác làm dữ liệu máy này. Hai file phù hợp trong Downloads:

| File tại `C:\Users\TnTT PC\Downloads` | Kích thước | Kết quả |
| --- | --- | --- |
| `Image__2026-10-14__13-04-37.bmp` | 1280×960; 1.229.878 bytes | Ảnh băng tải, không có checkerboard; CLI reject |
| `Image__2026-10-14__13-05-01.bmp` | 1280×960; 1.229.878 bytes | Có checkerboard, đủ 135 góc |

SHA-256 lần lượt:

```text
a6a4f0644be76ab2a98434f8376244c3b4f87da05e76f7664b19c1f12775096b
ce127df2b80357f2e12ae3f021730edae73babf28135c20cf21fee0a38c2d53b
```

Đã sao chép nguyên byte vào `D:\Blister_AI_System\.runtime\cam-cal-02\input\`; `.runtime/` được Git ignore, đã kiểm tra bằng `git check-ignore`. File gốc không thay đổi. Calibration đọc BMP, không resize/crop, không dùng browser preview; PNG chỉ phục vụ xem ảnh/overlay. Kích thước/format phù hợp ảnh native được yêu cầu, nhưng chưa có metadata serial/settings/readback chứng minh lịch sử acquisition. Không coi 1280×960 tự chứng minh đúng focus/ROI/plane.

Ảnh thứ hai đủ để ước lượng **homography thô** trên vùng lưới; chưa đủ để chốt calibration. Chỉ có **một** ảnh checkerboard thực sự, không phải hai pose. Ảnh phủ sát mép, một số mép ngoài sát/cắt biên; lần chụp mới nên chừa lề, giữ đủ lưới và làm phẳng bảng.

## 4. CLI thực tế đã chạy

Windows PowerShell, thư mục `D:\Blister_AI_System`. CLI được gọi bằng subprocess với các tham số bên dưới; argv/stdout/stderr/exit code chính xác lưu tại `.runtime/cam-cal-02/commands.json`. Không import/chạy worker hoặc SDK camera. Không chạy lại nguyên tên output vì tool cố ý không overwrite; phiên mới dùng tên v2/thư mục mới.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calRoot = 'D:\Blister_AI_System\.runtime\cam-cal-02'
$calNote = 'PROVISIONAL: measured column pitch 6 mm; row pitch 7 mm per user. Origin=detector index 0; +X=1; +Y=15. Physical origin, plane height and camera setup not independently verified.'
& $calPython -X utf8 -B -m vision.calibration plane --image "$calRoot\input\Image__2026-10-14__13-04-37.bmp" --cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id CAM-CAL-02-20261014-UNVERIFIED --frame-note $calNote --overlay "$calRoot\output\empty-belt-corners.png" --output "$calRoot\output\empty-belt-plane.json"
& $calPython -X utf8 -B -m vision.calibration plane --image "$calRoot\input\Image__2026-10-14__13-05-01.bmp" --cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id CAM-CAL-02-20261014-UNVERIFIED --frame-note $calNote --overlay "$calRoot\output\board-corners.png" --output "$calRoot\output\board-plane.json"
& $calPython -X utf8 -B -m vision.calibration predict --calibration "$calRoot\output\board-plane.json" --pixel 640 480 --image-size 1280 960 --setup-id CAM-CAL-02-20261014-UNVERIFIED
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

Kết quả: plane ảnh trống exit **2** `INCOMPLETE_GRID`, không tạo transform; plane bảng exit **0** `UNVALIDATED`; predict exit **2** `INVALID` nhưng có số dự đoán phục vụ kiểm tra. Suite **28/28 PASS**, gồm 24 test cũ và 4 test rectangular mới (span/mapping, tham số thiếu/trộn/sai, intrinsic recovery, CLI metadata/persistence). NumPy 2.2.6/OpenCV 5.0.0, Python Vision 3.10 sẵn có; không cài dependency. Test tổng hợp không phải bằng chứng độ chính xác ảnh thật.

Không chạy `intrinsics`: thiếu nhiều pose và chưa có ngưỡng RMS pixel được thống nhất. Không chạy `validate`: thiếu controls đo độc lập, ảnh validation và ngưỡng RMS/max mm. Không điền dữ liệu giả chỉ để chạy hết bốn lệnh.

## 5. Góc, thứ tự và tọa độ bảng

Trong artifact lần chạy này:

| Index | Pixel gốc xấp xỉ | BOARD mm theo khai báo |
| --- | --- | --- |
| 0 | (1183,117; 852,168) | (0; 0) |
| 1 | (1106,428; 852,417) | (6; 0) |
| 14 | (89,502; 859,699) | (84; 0) |
| 15 | (1182,579; 759,497) | (0; 7) |
| 120 | (1176,890; 110,225) | (0; 56) |
| 134 | (94,052; 105,731) | (84; 56) |

Gốc detector nằm **dưới-phải**; tăng cột +X sang **trái**, tăng hàng +Y **lên trên** ảnh. Cột chạy theo chiều ngang có bước người dùng xác nhận 6 mm, hàng theo dọc 7 mm; không tráo hai pitch. Đây chưa là xác nhận gốc/hướng máy. Bảng đối xứng có thể đổi chiều thứ tự khi chụp lại; phải review overlay và đánh dấu vật lý, không tự coi index 0 luôn cùng góc giấy giữa các phiên.

## 6. Intrinsics, distortion, plane và persistence

Intrinsics **NOT_AVAILABLE**; K=null, distortion coefficients=null, RMS intrinsic=null. Không dùng lens “8 mm” làm K, không điền hệ số méo bằng zero để giả có calibration. Tool tối thiểu 8 ảnh nhận được, khuyến nghị bộ 15–25 ảnh đa dạng vị trí/nghiêng hai trục với cùng camera/lens/focus/ROI. Với ảnh hiện có, còn thiếu tối thiểu 7 view được chấp nhận; nên thu thêm 14–24 ảnh chất lượng phù hợp, không chỉ ảnh lặp cùng pose.

Homography thô (ma trận bên dưới làm tròn để đọc; JSON giữ đầy đủ precision):

```text
H = [ -0.0770186741   0.0002455510   90.9111315032 ]
    [ -0.0005556559  -0.0738426123   63.6215392342 ]
    [ -0.0000170730   0.0000044505    1.0000000000 ]

[a,b,w]^T = H · [u,v,1]^T
(x_BOARD,y_BOARD) = (a/w,b/w) mm
```

Vì `lens=null`, đầu vào ở lần này là **IMAGE_RAW**, chưa khử méo. Tên field tương thích `homography_undistorted_px_to_board_mm` vẫn giữ từ CAM-CAL-01; phải đọc cùng `lens`/`distortion_status=NOT_EVALUATED`. Bản transform tách riêng đã ghi rõ input IMAGE_RAW. H không được ngoại suy ra ngoài hull các góc trong; càng không dùng cho cao độ khác.

Đã load lại JSON qua `load_model()`, kiểm tra span 84×56, lens null, validity false; H lưu/đọc lại dự đoán cùng kết quả với sai khác <1e-12 mm trong kiểm tra số học. Điều này xác nhận persistence, không xác nhận calibration thực đã đạt.

## 7. Error report và ví dụ dự đoán

| Metric | Fit trên chính 135 góc | Validation độc lập |
| --- | --- | --- |
| Số điểm | 135 | 0, chưa được cung cấp |
| RMS mm | **0,111725** | null / NOT_AVAILABLE |
| Max mm | **0,822872** | null / NOT_AVAILABLE |
| Mean khoảng cách mm | 0,079838 | null / NOT_AVAILABLE |
| Bias X/Y mm | (+2,46e-8; −2,01e-8) | null / NOT_AVAILABLE |

Bias fit gần 0 là tính chất fit, **không chứng minh sai số máy gần 0**. Max ở **index 35**, pixel `(806,287;673,602)`, nominal BOARD `(30;14)` mm; residual predicted−nominal `(-0,707164;-0,420758)` mm. Overlay cho thấy điểm này cần kiểm tra kỹ; chưa kết luận nguyên nhân do detector, bảng/in/phẳng hay lens. Không loại outlier hoặc sửa điểm bằng tay để làm đẹp RMS. Không có dung sai đã chốt nên chưa kết luận metric đạt yêu cầu gắp.

Ví dụ CLI: pixel **(640;480)** → BOARD **(42,107188;28,068199) mm**. Đây là dự đoán tại một pixel ảnh thật, **không có phép đo độc lập để so sánh**. `validity=INVALID`, `calibration_valid=false`, `machine_ready=false`. Reasons: `INDEPENDENT_VALIDATION_MISSING_OR_FAILED`, `DISTORTION_NOT_EVALUATED`.

## 8. A–F outputs và quyết định validity

Tất cả dữ liệu ảnh/output trong thư mục ignored `.runtime/cam-cal-02/`, không đưa ảnh camera vào Git:

| Yêu cầu | Artifact |
| --- | --- |
| A. Ảnh chú thích | `output/board-corners.png` — đủ 135 index, 1280×960 |
| B. Metadata | `output/board-plane.json` — source REAL, 6/7 mm, H, points, residuals, chưa valid |
| C. Transform | `output/pixel-to-board-transform.json` — H/pixel→BOARD mm, source và giới hạn |
| D. Error/validation report | `output/error-validation-report.json` — fit metrics thật, independent metrics null, thiếu chứng cứ |
| E. Example prediction | `output/prediction.json` — pixel 640/480, số dự đoán và INVALID |
| F. Missing checklist | `missing_evidence` trong error report và mục 9 dưới đây |

`commands.json` lưu command evidence; `image-provenance.json` lưu đường dẫn gốc/copy/SHA-256. Bản báo cáo này được review trong Git; raw artifacts không commit.

- **VALID:** chưa đạt; không có independent validation hoặc lens calibration. BOARD valid tương lai vẫn không phải PICK valid.
- **PROVISIONAL:** có homography thô và kích thước/mm đúng theo dữ liệu người dùng, dùng xem xét ảnh/đo sai số tiếp.
- **INVALID:** ảnh không có bảng bị loại; calibration/prediction hiện tại chưa đủ điều kiện sử dụng. `PROVISIONAL` là mức đánh giá artifact, không thay đổi hay nâng cờ `INVALID` của CLI.

## 9. Chứng cứ cần bổ sung chính xác

1. **Ảnh intrinsics:** tổng 15–25 BMP/PNG gốc 1280×960, bảng đủ góc, có lề, nhiều vị trí và nghiêng X/Y, cùng lens/focus/ROI; tối thiểu 8 view khác nhau được chấp nhận. Không cần chạy camera từ Python của task này; người dùng tự thu ảnh khi phù hợp.
2. **Bảng/mặt phẳng:** giữ xác nhận 6 mm ngang/7 mm dọc; thêm cách đo, độ không chắc chắn, độ đều ô, đo kiểm cả span kỳ vọng 84×56, độ phẳng, cao độ so với mặt đặc trưng vỉ. Kiểm tra/chụp lại vùng index 35 và mép bảng. Không yêu cầu đo lại để đổi thành ô vuông.
3. **Frame:** dấu vật lý tương ứng index 0, +X, +Y trong overlay; xác nhận bảng không dịch chuyển giữa ảnh plane và phép đo validation. Nếu đã di chuyển phải có phép chuyển frame được đo riêng.
4. **Validation:** ảnh độc lập cùng setup/mặt phẳng, ít nhất **6 điểm đo độc lập không trùng góc fit**, trải đều tâm và biên (hull >=50% vùng fit của tool). CSV header `u,v,x_mm,y_mm`; x/y lấy từ phép đo độc lập trong BOARD, không suy ra bằng chính H. Cần RMS/mm và max/mm tolerance do yêu cầu cơ khí lựa chọn.
5. **Camera:** provenance/serial và setting crop/ROI/rotation/binning, focus/aperture, frame size. Đổi setup thì calibration/validation lại; setup-id hiện chứa `UNVERIFIED` có chủ ý.
6. **Ngưỡng:** thống nhất intrinsic RMS px, independent RMS mm/max mm. Không tự lấy threshold test tổng hợp làm acceptance máy.

Đặt bản sao ảnh mới vào `D:\Blister_AI_System\.runtime\cam-cal-02\input\intrinsics\` (có thể tạo bằng Explorer), đặt controls tại `input\controls.csv`, ảnh kiểm tra tại `input\validation.bmp`. Giữ nguyên ảnh gốc, không resize, không ghi đè file hiện có. Không chạy `validate --frame-confirmed` cho đến khi thực sự xác nhận frame và có controls.

## 10. Bước tiếp theo BOARD → gantry và phạm vi thay đổi

Sau khi lens/BOARD validation đạt: thiết kế phép đăng ký BOARD→MACHINE từ nhiều điểm vật lý đo tương ứng (>=3 điểm không thẳng hàng cho fit phẳng có kiểm tra dư thừa, cộng controls độc lập), xác nhận gốc/hướng sau HOME, cao độ plane, TCP/offset đầu hút và độ lặp lại HOME. Camera cố định; không áp eye-in-hand hoặc cộng offset camera→PICK chưa đo. Việc đo có chuyển động cần phạm vi cho phép riêng; task này chỉ tài liệu, không thực hiện HOME hoặc motion. Xem `VISION_PICK_HANDOFF.md` cho phần thiết kế logical.

Files thay đổi CAM-CAL-02: mở rộng `vision/calibration/core.py`, `__main__.py`; thêm 4 tests vào `tests/test_camera_calibration.py`; tài liệu mới này; ghi chú cập nhật CAM_CAL_01, handoff, context và FIX_PROGRESS. Không tạo lại tool, không thay thuật toán/detector để che sai số, không sửa `best.pt`, `basler_yolo.py`, Web SCADA hoặc database. Không PLC read/write, conveyor tracking execution, Product Sensor, Digital Twin, servo/vacuum hoặc automatic PICK.

Kiểm tra bàn giao: AST 4 Python files/whitespace/`git diff --check` PASS; SHA-256 baseline xác nhận 152 tệp ngoài phạm vi không đổi (gồm worker/model), đúng 7 tệp có sẵn được cập nhật và thêm báo cáo này. Hai BMP gốc và bản copy khớp hash, output/input đều Git ignored. Index trống; HEAD vẫn `705ecff`.

**CAM-CAL-02 READY FOR REVIEW** — dừng trước commit và thao tác máy thật.
