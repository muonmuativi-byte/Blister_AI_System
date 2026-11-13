# CAM-CAL-01 — Camera Calibration offline

Ngày: 2026-10-14. Trạng thái: **CAM-CAL-01 READY FOR REVIEW**. Chưa commit; chưa calibration máy thật.

Tiếp nối CAM-CAL-02: S-V0.3 đã commit riêng `705ecff`. CLI nay hỗ trợ `--cell-width-mm 6 --cell-height-mm 7` (không trộn với `--square-mm`); bảng thật 15×9, expected span 84×56 mm. Một BMP thật đủ góc cho mapping thô PROVISIONAL; chưa intrinsics/validation, chưa calibration valid. 28/28 tests PASS. Xem `CAM_CAL_02.md`; các trạng thái Git và 24-test bên dưới là checkpoint CAM-CAL-01.

## 1. Git, phạm vi và bằng chứng

- HEAD lúc bắt đầu: `af36758d2399398687a3be8f6d8e09f0ba9c183d`, commit `feat: add vision v0 observation pipeline for scada` (S-V0.2).
- S-V0.3 vẫn chưa commit: **15 modified + 8 untracked**, index không có staged diff. Không dùng `git add .` để gom hai phase. Phần calibration phải review riêng; hai tài liệu context/progress có cả lịch sử S-V0.3 nên khi commit sau này cần tách đúng hunk.
- Người dùng xác nhận Vision REAL hoạt động; tối ưu trễ preview tạm hoãn. Tài liệu cũ còn ghi pending operator retest; đây là cập nhật từ người dùng, không phải agent vừa kiểm chứng camera.
- Đọc AGENTS, PROJECT_CONTEXT, Vision integration/live preview/hardware contract và source bridge/observation. `VISION_HARDWARE_CONTRACT.md` nói chưa có REAL inspection adapter; S-V0.3 là **detection-only bridge** riêng, không biến YOLO thành inspection OK/NG.
- Camera cố định đầu băng tải; cấu hình Basler acA1300-30gm, lens 8 mm, 1280×960 theo người dùng. Không mặc định số đo này thay thế ảnh gốc/settings thực tế. Không eye-in-hand calibration.
- Chưa có ảnh calibration, số góc trong, số đo ô hoặc dung sai gắp thực. Mọi test trong phase này dùng fixture tổng hợp.
- Không sửa/chạy `basler_yolo.py`, `best.pt`, SCADA hoặc database. Không PLC read/write, dịch vụ, JOG/HOME/GO ABS, servo/vacuum. Device Map FROZEN, Product Sensor DEFERRED.

## 2. Công cụ đã tạo

Module độc lập `vision.calibration`, không được import bởi backend/Gateway/Vision worker. Bốn lệnh:

| Lệnh | Đầu vào | Đầu ra |
| --- | --- | --- |
| `intrinsics` | Nhiều ảnh bảng ở tư thế khác nhau; số ô thực đo; kích thước ảnh | K, 5 hệ số méo, RMS pixel toàn bộ/từng ảnh, report ảnh nhận/loại |
| `plane` | Một ảnh bảng nằm đúng mặt phẳng làm việc; optional intrinsics | Homography, pixel/mm từng góc, fit error mm, ảnh PNG đánh số góc |
| `validate` | Ảnh độc lập và CSV điểm kiểm tra đo độc lập trong cùng hệ BOARD | Dự đoán và sai số từng điểm, RMS/max/bias, vùng đã kiểm tra, validity |
| `predict` | Artifact, pixel gốc, kích thước ảnh, setup-id | Tọa độ dự đoán mm + validity/reasons; luôn `machine_ready=false` |

Không có mặc định `square-mm`, cols/rows hay kích thước ảnh. Phát hiện đầy đủ bằng `findChessboardCornersSB`; fallback detector cổ điển + subpixel. Thiếu góc, bị che, crop hoặc nhòe sẽ bị loại nếu không tìm đủ lưới; phần mềm không xác định chắc chắn nguyên nhân từ failure chung, cũng không đo mức blur/occlusion riêng. Không ghép góc suy đoán để bù điểm thiếu.

Homography dùng toàn bộ cặp tương ứng, least squares (`method=0`), không dùng RANSAC để âm thầm loại góc sai. Cần review ảnh overlay. Board đối xứng có thể đảo chiều thứ tự góc; ID 0 không tự nhận diện một góc vật lý đã đánh dấu. Intrinsics cần tối thiểu 8 ảnh khác nhau; ngưỡng này chỉ là điều kiện phần mềm, không chứng minh đa dạng pose đủ tốt.

JSON schema `cam-cal-01/v1`: UUID calibration (không phải Product_ID), thời gian UTC, source, setup-id, OpenCV version, kích thước ảnh, K/distortion, H, checkerboard, frame note, ảnh/SHA-256, residuals, validation thresholds và ROI. Intrinsics được nhúng trong plane để tránh tham chiếu nhầm file. SHA-256 geometry gắn validation với transform/setup cụ thể; sửa geometry làm kết quả cũ không còn hợp lệ. Đây không phải chữ ký chống giả mạo. Không sửa tay artifact để bật validity.

Không ghi đè file cũ. Chọn tên phiên bản mới cho mỗi lần chạy; thư mục output phải có sẵn. Report intrinsic có thể tồn tại dù fit thất bại, để xem ảnh nào bị loại. Không có calibration REAL tạo sẵn trong repository.

## 3. Chuẩn bị và đo checkerboard

1. Kích thước tổng thể dự kiến **100×75 mm chưa cho biết kích thước ô**. Kiểm tra phần lề và vùng ô thực, không chia 100/75 để đoán số ô.
2. Đếm số **góc trong** theo cột và hàng: nếu toàn vùng có `Nc` ô ngang và `Nr` ô dọc thì `cols=Nc−1`, `rows=Nr−1`. Tool yêu cầu ít nhất 3×3 góc trong. Ghi hướng bảng bằng ảnh/sơ đồ có một dấu ở lề, không che điểm giao.
3. In đúng tỉ lệ, tắt “fit to page”. Dán lên tấm phẳng cứng, bề mặt không bóng. Đo chiều dài qua nhiều ô ở nhiều hàng/cột: `s = chiều dài / số khoảng ô`. Ghi dụng cụ đo, độ chia/sai số, kết quả ngang/dọc. `--square-mm` chỉ cho hai bước bằng nhau; từ CAM-CAL-02 dùng `--cell-width-mm` và `--cell-height-mm` cho bảng chữ nhật đã đo. Cần bước đều trên từng trục; tool không tự sửa biến dạng cục bộ của giấy/in.
4. Bảng phải phẳng. Với ảnh `plane`, mặt bảng cùng cao độ mặt đặc trưng mà Vision sẽ định vị trên vỉ. Đặt trên mặt băng tải nhưng định vị đỉnh vỉ cao hơn sẽ gây sai số parallax; không thể sửa bằng một offset XY tùy ý. Độ dày/độ cong vỉ cần đo riêng.
5. Giữ camera, lens, focus, aperture, crop/ROI, binning, kích thước và hướng ảnh ổn định. Chụp/lưu **ảnh gốc**, không screenshot SCADA 960×720, ảnh display thu nhỏ, ảnh đã vẽ bbox hay tensor letterbox YOLO 640. Nếu dùng center YOLO sau này phải là pixel của original frame.
6. Người dùng tự thu ảnh khi máy ở điều kiện được phê duyệt. Bộ intrinsics nên có 15–25 ảnh đủ cả bảng, rõ nét, phủ trung tâm/rìa ảnh, nghiêng hai trục và thay đổi vị trí/khoảng cách; không chỉ lặp ảnh bảng nằm phẳng cùng một chỗ. Tool không mở camera.
7. Sau intrinsics, lưu một ảnh bảng tại mặt phẳng làm việc cố định. Đánh dấu vật lý vị trí gốc, +X/+Y của BOARD; review `plane-corners.png` (0, 1, cols) trước khi xác nhận. Không di chuyển bảng giữa ảnh plane và phép đo controls trừ khi có phương pháp đo chuyển hệ độc lập.
8. Thu một ảnh kiểm tra riêng tại cùng setup/mặt phẳng; đo ít nhất 6 điểm khác các góc dùng fit, trải đều tâm và biên vùng cần sử dụng. Có thể dùng dấu kiểm tra trên tấm chuẩn/thước đo độc lập. Ghi `(u,v)` gốc và `(x_mm,y_mm)` đo thật trong BOARD vào CSV. Không dùng H để tự tạo số đo kỳ vọng.

Tổng 100×75 mm có thể chỉ phủ một vùng nhỏ FOV; validity chỉ giới hạn vùng góc trong và hull các controls, không tự mở rộng ra toàn băng tải.

## 4. Công thức và hệ tọa độ

| Frame | Ý nghĩa |
| --- | --- |
| IMAGE_RAW | Pixel gốc `(u,v)`, u sang phải, v xuống dưới; có méo lens |
| IMAGE_UNDISTORTED | Pixel đã khử méo, dùng lại K (`P=K`), không phải normalized unitless |
| BOARD | mm: ID 0 làm gốc, ID 1 theo +X, ID cols theo +Y, mặt phẳng Z=0; đối chiếu dấu vật lý |
| CONVEYOR / MACHINE / TOOL | Chưa xác định phép chuyển hệ; do đo thực và thiết kế Auto PLC chốt sau |

Khử méo điểm trước, rồi biến đổi phẳng:

```text
(u',v') = undistortPoints((u,v), K, d, P=K)
[a,b,w]^T = H · [u',v',1]^T
x_BOARD = a/w ; y_BOARD = b/w
Điểm bảng i,j: (x,y) = (j·cell_width_mm, i·cell_height_mm)
Với --square-mm: cell_width_mm = cell_height_mm = square_mm
```

Intrinsics nhiều pose ước lượng K/d; ảnh plane duy nhất ước lượng H. Không thể suy ra lens distortion đáng tin chỉ từ một ảnh phẳng rồi coi fit error nhỏ là đủ. Cách dùng camera matrix và distortion theo [OpenCV calib3d](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html); cách thu nhiều góc nhìn theo [OpenCV Camera Calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html). Homography mô tả quan hệ trên một mặt phẳng, theo [OpenCV Homography](https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html).

Thiếu intrinsics vẫn được thử mapping thô để đánh giá phần mềm; `distortion_status=NOT_EVALUATED`, không cho calibration valid. Có intrinsics vẫn phải kiểm tra độc lập. Không dùng tiêu cự “8 mm” thay K; tool dùng pinhole 5 hệ số, chưa fisheye/telecentric model. Inverse lens có kiểm tra redistortion ≤0.01 pixel, chỉ là kiểm tra số học, không phải độ chính xác máy.

BOARD không phải tọa độ gantry sau HOME. Sau này phải đo phép đổi hệ `p_MACHINE=R_MB·p_BOARD+t_MB` và quan hệ TCP/đầu hút; chưa có R/t/Z hoặc offset nào trong tool. Camera cố định không cần tự gán động học eye-in-hand.

## 5. Sai số và validity

Với control đo độc lập `m_i` và dự đoán `p_i`:

```text
dx_i,dy_i = p_i - m_i
e_i = sqrt(dx_i² + dy_i²)
RMS_mm = sqrt(sum(e_i²)/N)
max_mm = max(e_i)
bias_xy = mean(p_i - m_i)
```

- `fit_error_mm` là sai số tại các góc dùng tìm H, không phải kiểm tra độc lập. `fit_rms_px` là reprojection RMS intrinsics, không đổi thành mm bằng một tỉ lệ toàn ảnh.
- Chọn `rms-limit-mm`, `max-error-mm`, `max-rms-px` theo yêu cầu gắp/độ lớn đầu hút và ngân sách sai số; **chưa có dung sai máy được xác nhận**. Không tự coi ví dụ/test là ngưỡng nghiệm thu.
- `validate`: >=6 controls khác grid fit, tọa độ/pixel hữu hạn không trùng, không thẳng hàng, nằm trong vùng fit, hull controls phủ >=50% hull fit. 50% chỉ là guard chống kiểm tra cụm điểm nhỏ, không là tiêu chuẩn đảm bảo độ chính xác. Cần thêm controls ở vùng gắp thực; tọa độ ngoài hull controls bị invalid.
- Cả RMS và max phải đạt. File validation lưu predicted/measured/residual từng điểm và note chứng cứ; tool không thể chứng minh thao tác đo độc lập chỉ từ CSV. SHA khác chỉ chống tái dùng đúng file ảnh, không chứng minh ảnh mới thực sự độc lập.
- `calibration_valid=true` chỉ khi source REAL, có lens correction, xác nhận frame và validation đạt. `validity=VALID_BOARD_ONLY` chỉ xác nhận mapping trong vùng kiểm tra/setup đó. Luôn `machine_ready=false`; không đồng nghĩa target_valid của PLC.
- SIMULATION đạt kiểm tra cho `SIMULATION_VALID` ở bước predict, `calibration_valid=false`. Chưa kiểm tra, vượt lỗi, sai size/setup, ngoài ROI hoặc geometry đã thay đổi đều không valid. Trong vùng fit nhưng chưa valid có thể vẫn trả `predicted_position_mm` phục vụ chẩn đoán; **không sử dụng số đó để điều khiển**.
- Exit code 0 của `plane`/`intrinsics` nghĩa tạo candidate thành công; `validate` 0 nghĩa metric đạt (có thể SIMULATION hoặc thiếu lens). Luôn đọc JSON/status. `predict` trả 2 nếu invalid; 0 nếu BOARD valid hoặc SIMULATION_VALID. Lỗi dữ liệu trả 2.

Đo thêm độ lặp lại bằng nhiều ảnh độc lập, biểu đồ residual theo vị trí, sai số thước/in và độ phẳng/độ cao. Calibration đúng cũng chưa chứng minh tâm bbox YOLO là điểm hút đúng: bbox axis-aligned/perspective có thể lệch tâm vật lý; cần riêng test điểm hút, pose/góc vỉ và khoảng hút cho phép. Không xuất theta hoặc Z từ homography 2D.

## 6. Chạy offline với ảnh thật đã lưu

Terminal **Windows PowerShell**, thư mục **D:\Blister_AI_System**. Không chạy worker/camera. Python Vision hiện có đã kiểm tra: Python 3.10, OpenCV **5.0.0**, NumPy **2.2.6**. Python backend 3.14 chưa có cv2; không cài/nâng cấp dependency trong phase này.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
& $calPython -X utf8 -B -m vision.calibration --help
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

Kết quả mong đợi: help liệt kê bốn lệnh; suite 24 tests PASS (không SKIP). Backend environment chỉ dùng để xem help, không dùng để xác nhận test OpenCV.

Sau khi đã đo bảng và chuẩn bị ảnh, đặt các biến bằng giá trị thực (không copy số từ test). Lệnh dưới yêu cầu nhập số đo, không tự khởi động phần cứng:

```powershell
[int]$calCols = Read-Host 'So cot goc TRONG da dem'
[int]$calRows = Read-Host 'So hang goc TRONG da dem'
[double]$calSquare = Read-Host 'Kich thuoc o mm da do (dung dau cham)'
[int]$calWidth = Read-Host 'Chieu rong anh goc px'
[int]$calHeight = Read-Host 'Chieu cao anh goc px'
[double]$calPxLimit = Read-Host 'Nguong RMS reprojection px da chon'
[double]$calRmsLimit = Read-Host 'Nguong RMS kiem tra mm da chon'
[double]$calMaxLimit = Read-Host 'Nguong max kiem tra mm da chon'
$calSetup = Read-Host 'Ma setup (serial/lens/focus/ROI/plane revision, luu chi tiet trong so do)'
$calFrameNote = Read-Host 'Mo ta goc 0, +X, +Y, cao do mat phang va dau vat ly'
$calDir = Read-Host 'Thu muc anh/output da tao, vi du D:\Blister_AI_System\.runtime\cam-cal-session-01'
```

Trong thư mục đó: `intrinsics-*.png` (ảnh nhiều pose), `plane.png` (mặt chuẩn), `validation.png` (ảnh kiểm tra riêng), `controls.csv` (đo độc lập). CSV header đúng `u,v,x_mm,y_mm`, các dòng số thực dùng dấu chấm; không có dữ liệu mẫu giả kèm theo.

```powershell
& $calPython -X utf8 -B -m vision.calibration intrinsics --images "$calDir\intrinsics-*.png" --cols $calCols --rows $calRows --square-mm $calSquare --image-size $calWidth $calHeight --source REAL --setup-id $calSetup --max-rms-px $calPxLimit --report "$calDir\intrinsics-report-v1.json" --output "$calDir\intrinsics-v1.json"
& $calPython -X utf8 -B -m vision.calibration plane --image "$calDir\plane.png" --intrinsics "$calDir\intrinsics-v1.json" --cols $calCols --rows $calRows --square-mm $calSquare --image-size $calWidth $calHeight --source REAL --setup-id $calSetup --frame-note $calFrameNote --overlay "$calDir\plane-corners-v1.png" --output "$calDir\plane-v1.json"
```

Dừng và mở PNG kiểm tra đúng góc 0/1/cols, thứ tự hàng/cột, mặt chuẩn, điểm vật lý và setup. Không xác nhận khi chưa kiểm tra. Chỉ tiếp tục `--frame-confirmed` sau bước đó:

```powershell
$calIndependentNote = Read-Host 'Ghi cach do doc lap, dung cu, sai so do va xac nhan cung frame/setup'
& $calPython -X utf8 -B -m vision.calibration validate --calibration "$calDir\plane-v1.json" --image "$calDir\validation.png" --points "$calDir\controls.csv" --rms-limit-mm $calRmsLimit --max-error-mm $calMaxLimit --independent-note $calIndependentNote --frame-confirmed --output "$calDir\validated-v1.json"
[double]$calU = Read-Host 'Pixel u tren anh GOC'
[double]$calV = Read-Host 'Pixel v tren anh GOC'
& $calPython -X utf8 -B -m vision.calibration predict --calibration "$calDir\validated-v1.json" --pixel $calU $calV --image-size $calWidth $calHeight --setup-id $calSetup
```

Mong đợi: tọa độ BOARD mm, validity và reasons rõ ràng. Sai kích thước không được tự resize. Đổi lens/focus/ROI/rotation/camera mounting/plane thì tạo setup revision mới và calibration/validation lại. Tool chỉ đối chiếu setup-id người dùng nhập, không tự phát hiện thiết bị đã đổi. Chưa chuyển kết quả sang PLC.

## 7. Tracking và logical handoff

Đọc `../VISION_PICK_HANDOFF.md`: tài liệu đề xuất, chưa runtime, không PLC addresses. Cần exposure timestamp/clock mapping, actual encoder và scaling, camera→PICK geometry, single-target correlation thật, measured slip và pick tolerance. Không dùng tốc độ đặt thay encoder; không tạo Product_ID cho frame YOLO. Thử đầu tiên sau này ưu tiên conveyor dừng và xác nhận settled trước pick; chưa flying pick.

## 8. Files, tests, phần chưa hoàn thành

Tệp mới: `vision/calibration/__init__.py`, `core.py`, `__main__.py`; `tests/test_camera_calibration.py`; tài liệu này; `VISION_PICK_HANDOFF.md`. Cập nhật riêng mục CAM-CAL trong `PROJECT_CONTEXT.md`, `Documentation/FIX_PROGRESS.md`; không thay các đoạn S-V0.3.

Đã chạy 24/24 tests offline bằng Vision Python: lưới/đơn vị; ảnh đủ góc/phối cảnh/che góc/trắng/sai count; ảnh sai size; K recovery từ nhiều pose; actual saved-image intrinsic CLI; lens distortion; H với control analytic độc lập; residual/max/RMS; validation thiếu/không độc lập/vùng quá nhỏ; ROI; source/setup; geometry sửa sau validation; CLI roundtrip và chống ghi đè.

Fixture tự sinh trong temporary directory dưới `.runtime` và tự dọn; không ảnh thật, YOLO inference, model/camera SDK import, network hoặc DB. Backend tests rộng không cần chạy lại vì không nối runtime và môi trường thiếu optional OpenCV; không dùng skip để báo PASS. Nhánh tương thích OpenCV 4.x có trong code nhưng chỉ OpenCV 5.0.0 đã được chạy ở máy này.

Kiểm tra bàn giao: AST 4 tệp Python mới PASS; whitespace cả 6 tệp mới và `git diff --check` PASS; index vẫn trống, HEAD giữ `af36758`. SHA-256 so với đầu task: 21 tệp S-V0.3 ngoài hai tài liệu context/progress và external worker/model (23 tệp tổng) giữ nguyên. Hai tài liệu chung chỉ cập nhật mục CAM-CAL/ngày bàn giao; không stage hoặc commit.

Chưa chứng minh: độ chính xác ảnh thật/lens, độ phẳng bảng, camera settings/serial, board→gantry, TCP/Z/rotation, đồng bộ encoder/timestamp, slip, tracking/correlation, PLC handshake hoặc độ chính xác gắp. Bước tiếp: review diff; chốt S-V0.3 riêng; đo bảng, cung cấp ảnh gốc và controls thật để chạy offline. Không commit calibration trước review.

**CAM-CAL-01 READY FOR REVIEW**
