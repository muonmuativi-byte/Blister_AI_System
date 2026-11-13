# Vision Gate P1 — sẵn sàng physical validation

**Cập nhật 2026-10-16:** Operator đóng P1 ở mức **PHYSICAL DIAGNOSTIC COMPLETE**, không nghiệm thu calibration/máy; đóng băng phát triển checkerboard và cho phép P2 OFFLINE DEMO. Setup mới `P1-A-20261016-132546`, sáu điểm thực: RMS 0,6405849804 mm, max 0,8864869098 mm; VALIDATION_FAILED với ngưỡng diagnostic cố ý 0,000001 mm. Direct H PROVISIONAL, các cờ vẫn false. 155 mm được operator đính chính là khoảng cách lens→mặt đo vỉ, không phải chênh cao. Xem `VISION_P2_OFFLINE_DEMO.md` cho hồ sơ/hash/backup và demo. Phần ngày 2026-10-15 dưới đây là checkpoint lịch sử, không còn phản ánh việc chưa có sáu số đo.

Ngày 2026-10-15. **VISION P1 — READY FOR PHYSICAL VALIDATION. P1 NOT ACCEPTED; chưa chuyển P2 theo điều kiện nghiệm thu P1.**

## Hiện trạng và audit

HEAD `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`; S-V0.3 đã commit riêng. Bảo toàn các thay đổi calibration chưa commit và toàn bộ ảnh/artifact cũ. Không thấy `LO_TRINH_VISION_4_4_2_DEN_4_4_8_BLISTER_AI.md` trong repository sau tìm theo tên; đối chiếu Gate P1 theo yêu cầu hiện tại, không tự suy nội dung P2 hoặc đánh dấu lộ trình đã nghiệm thu.

Calibration chuẩn cho đợt này:

```text
D:\Blister_AI_System\.runtime\camera_calibration\reprint\output-pixel-mm-01\planes\12-20-34-board-frame-plane.json
setup_id = REPRINT-A-RAW-12-20-34
image_size = 1280×960
frame = BOARD, units = mm, lens = null
```

Direct H giữ nguyên byte; `(640,480)` vẫn cho BOARD `(43.25982345,27.68551317)` mm. Gốc ở góc trong dưới-phải của ảnh A, +X sang trái, +Y lên trên; ô chữ nhật 6×7 mm, span84×56 mm. H final dùng135 góc. Thử hold-out trước đây dùng68fit/67test, mean0,070566/RMS0,091467/max0,315889 mm, lớn nhất góc75. **Các số này không phải independent physical error.**

| Hạng mục audit | Kết quả |
|---|---|
| Tải JSON homography, schema, BOARD/mm | Đã có, kiểm tra lại PASS |
| Ảnh gốc1280×960 và setup-id | Đã có; sai size/setup trả INVALID, không tọa độ |
| H hữu hạn, đủ hạng, không singular | Đã có; bổ sung kiểm tra horizon qua ROI khi tải file |
| Calibration status và cờ validity | Trước chưa kiểm tra đầy đủ; nay từ chối status lạ/thiếu hoặc cờ mâu thuẫn |
| Pixel trong ảnh và vùng calibration | Đã có; ngoài vùng không trả tọa độ |
| Pixel→BOARD và tái tải | PASS, không đổi kết quả H hiện tại |
| Dữ liệu physical controls, tolerance | Chưa có: sáu dòng CSV trống, không BMP validation trong thư mục validation |

CLI vẫn xuất `INVALID`, `calibration_valid=false`, `machine_ready=false`; số BOARD chỉ để review PROVISIONAL. Việc chọn pixel không xác minh camera, mặt phẳng hoặc đăng ký frame; operator phải cung cấp bằng chứng này.

## Phần bổ sung tối thiểu

Giữ công cụ `vision.calibration`, thêm subcommand `collect-controls`; không framework, server hoặc camera SDK. Tkinter đọc ảnh đã lưu, zoom50/100/200/400% và cuộn; click lấy pixel gốc, sáu dòng X/Y thực đo luôn nhập riêng. Viền xanh là vùng calibration cũ để tham khảo, **không phải detector tự đăng ký lại bảng**. Không hiện tọa độ H để điền vào cột measured.

Tool từ chối ảnh fit dùng lại làm validation, sai size/setup, điểm trùng, ngoài ROI, thiếu số đo, controls quá tụ (<50% diện tích hull calibration), dữ liệu không hữu hạn. CSV template hiện hữu đúng header và sáu dòng trống, không cần sửa. Chọn điểm không tự chạy `validate`.

Khi lưu, yêu cầu dụng cụ, độ chia, độ không chắc chắn đo (mm), ghi chú frame/setup và xác nhận cùng frame/mặt phẳng/settings. Hai tolerance có thể để trống để ghi số đo trước; nếu nhập thì phải nhập đủ và xác nhận. Thiếu tolerance vẫn NOT ACCEPTED. Output vào **thư mục mới** gồm `physical-controls.csv` và `measurement-record.json`, gắn hash ảnh/geometry/CSV; từ chối ghi đè hoặc input đổi trong khi cửa sổ đang mở. Không coi lưu thành công là nghiệm thu.

`validate` hiện hữu tính residualX/Y, Euclidean từng điểm, mean/RMS/max/bias. Bổ sung RMS_X/Y, max|X|/|Y| và bảng sai số bốn vùng BOARD (chia tại trung điểm phạm vi góc chuẩn); vùng không có điểm trả count0/error=null, không giả error0. `evidence_kind` phân biệt controls nhập vào với hold-out, nhưng phần mềm không thể chứng minh cách đo thực tế chỉ từ CSV/checkbox.

## Đo điểm P1 đầu tiên

Ở đây **điểm P1** là dấu vật lý thứ nhất trong sáu dấu, khác tên Gate P1.

1. Xác minh/khôi phục gốc O và hai trục của ảnh A12-20-34 theo quy trình dưới. Chưa xác định frame thì chưa điền measured X/Y.
2. Tạo một dấu nhỏ, rõ tâm ở gần vùng biên dưới-phải nhưng bên trong ROI; tránh trùng góc checkerboard dùng fit. Không ấn định tọa độ mẫu. Dấu phải cùng cao độ mặt đặc trưng đang cần đo trên vỉ.
3. Đo khoảng cách theo hai phương vuông góc từ O: X dương sang trái, Y dương lên trên như ảnh chuẩn. Đây là thành phần X/Y, không phải khoảng cách xiên từ O. Ghi số đọc thật, dụng cụ/mã dụng cụ, độ chia và độ không chắc chắn của phép đo (gồm việc đặt mốc/đọc dấu). Không làm tròn thành bước ô, không lấy số từ H.
4. Đặt thêm P2/P3/P4 gần ba vùng biên còn lại và P5/P6 ở giữa. Giữ các điểm không thẳng hàng, phủ rộng vùng dùng; phải đạt hull controls≥50% hull calibration. Sáu điểm là tối thiểu, không chứng minh mọi vùng chưa đo đều đạt.
5. Operator lưu một BMP validation riêng nguyên1280×960, giữ camera/lens/focus/ROI và mặt phẳng. Trong point picker, chọn dòng P1, zoom100% hoặc lớn hơn, click đúng tâm dấu. Tool ghi u/v gốc. Nhập X/Y đo thật vào cùng dòng, không nhầm dấu giữa ảnh và sổ đo. Làm tương tự P2…P6.
6. Ghi tiêu chí RMS/maxmm do operator xác nhận, phù hợp yêu cầu thật. Chưa có tolerance thì để trống; không lấy maxholdout0,315889mm làm tolerance.

## Nếu bảng A đã di chuyển

- **O, hướng trục và mốc cố định đã được chuyển/ghi từ lúc calibration:** dùng các mốc/gá đó để tái lập cùng BOARD; kiểm tra chúng chưa dịch và ghi cách kiểm tra. Việc tháo tờ bảng không tự thay hệ gốc nếu mốc vật lý được giữ.
- **Có các fiducial cố định với tọa độ đã đo trong BOARD cũ:** dùng ít nhất3 mốc không thẳng hàng để đo/đăng ký frame hiện tại về BOARD cũ bằng phương pháp độc lập. Ghi các cặp tọa độ, biến đổi2D, residual và uncertainty của registration. Sáu controls kiểm tra phải khác các mốc dùng giải registration. Nhập CSV theo BOARD cũ sau phép chuyển đã kiểm tra; point picker không tự tính registration. Không suy tọa độ mốc cũ từ chính H đang kiểm chứng.
- **Không giữ được mốc/quan hệ với BOARD cũ:** không thể coi góc dưới-phải của bảng ở vị trí mới là gốc cũ. Giữ nguyên H cũ như lịch sử, cố định lại bảng trên mặt chuẩn, đánh dấu gốc/trục/mốc cố định, lưu một ảnh A reference mới và tạo **calibration revision mới** bằng tool hiện hữu; kiểm tra overlay/index0/1/15 trước đo controls. Lưới đối xứng có thể đảo180° nên không tự giả định ordering. Việc này không yêu cầu chụp lại toàn bộ B/intrinsics. Chưa thực hiện revision mới trong đợt này vì chưa có ảnh/mốc mới.

Camera, mặt phẳng hoặc focus/ROI đổi thì không dùng H cũ như còn đúng. Không cộng offset XY tùy ý để sửa lệch cao độ. BOARD vẫn chưa phải MACHINE/gantry/TCP.

## File và lệnh operator

Terminal **Windows PowerShell**, thư mục `D:\Blister_AI_System`. Python Vision sẵn có:

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calRoot = 'D:\Blister_AI_System\.runtime\camera_calibration\reprint'
$calModel = "$calRoot\output-pixel-mm-01\planes\12-20-34-board-frame-plane.json"
& $calPython -X utf8 -B -m vision.calibration predict --calibration $calModel --pixel 640 480 --image-size 1280 960 --setup-id REPRINT-A-RAW-12-20-34
```

Mong đợi `(43.25982345,27.68551317)`mm và **INVALID/exit2** vì chưa physical validation/méo chưa được đánh giá. Đây là trạng thái dự kiến, không sửa JSON để hết cảnh báo.

Sau khi operator thực sự lưu BMP mới tại đường dẫn dưới (hiện chưa có file này):

```powershell
& $calPython -X utf8 -B -m vision.calibration collect-controls --calibration $calModel --image "$calRoot\validation\validation.bmp" --image-size 1280 960 --setup-id REPRINT-A-RAW-12-20-34 --points "$calRoot\output-pixel-mm-01\physical-controls.csv" --output "$calRoot\validation\session-01"
```

Kết quả mong đợi: cửa sổ offline để chọn sáu dấu và nhập số đo; chỉ khi bấm lưu và đủ dữ liệu mới tạo `session-01/physical-controls.csv` cùng `measurement-record.json`. Output đã tồn tại thì chọn session khác. Không lấy ảnh checkerboard reference thay ảnh validation để mở cho đủ lệnh. Có thể đóng cửa sổ để hủy mà không ghi dữ liệu.

Khi đã đo thật và có tolerance được xác nhận, review record/hashes/frame trước chạy (lệnh sau **chưa chạy trên dữ liệu thật**):

```powershell
$calSession = "$calRoot\validation\session-01"
$calRecord = Get-Content -LiteralPath "$calSession\measurement-record.json" -Raw | ConvertFrom-Json
if (-not $calRecord.tolerances_confirmed -or $null -eq $calRecord.rms_limit_mm -or $null -eq $calRecord.max_error_mm) { throw 'Chua co tolerance duoc xac nhan' }
if ((Get-FileHash -LiteralPath $calRecord.calibration_path -Algorithm SHA256).Hash.ToLower() -ne $calRecord.calibration_sha256) { throw 'Calibration da thay doi; review lai' }
if ((Get-FileHash -LiteralPath $calRecord.image_path -Algorithm SHA256).Hash.ToLower() -ne $calRecord.image_sha256) { throw 'Anh da thay doi; review lai' }
if ((Get-FileHash -LiteralPath "$calSession\physical-controls.csv" -Algorithm SHA256).Hash.ToLower() -ne $calRecord.points_sha256) { throw 'CSV da thay doi; review lai ho so' }
$calNote = "Instrument: $($calRecord.instrument); resolution_mm: $($calRecord.resolution_mm); uncertainty_mm: $($calRecord.uncertainty_mm); frame: $($calRecord.frame_note); setup: $($calRecord.setup_note)"
& $calPython -X utf8 -B -m vision.calibration validate --calibration $calRecord.calibration_path --image $calRecord.image_path --points "$calSession\physical-controls.csv" --rms-limit-mm $calRecord.rms_limit_mm --max-error-mm $calRecord.max_error_mm --independent-note $calNote --frame-confirmed --output "$calSession\physical-validation-v1.json"
```

So sánh cả RMS và max với tolerance, xem bias, residual từng điểm và vùng. Xem uncertainty dụng cụ/registration so với ngân sách sai số; không chỉ nhìn exitcode0. Direct H không bắt buộc dùng K đang bất ổn để đo residual. Guard cũ của CLI vẫn giữ `calibration_valid=false` cho raw H ngay cả khi metric đạt; **Gate P1 là quyết định review bằng chứng physical theo phạm vi ROI/setup**, không phải tự bật flag bằng cách gắn một K chưa ổn định. Đợt này chưa có metric/control/tolerance nên chưa có quyết định ACCEPTED hoặc thay policy validity.

## Bằng chứng, tests và phần dừng

- JSON H và overlay trục đã có: `output-pixel-mm-01/planes/12-20-34-board-frame-plane.json`, `output-pixel-mm-01/pixel-to-board-review.png` và `planes/12-20-34-board-frame-corners.png`; giữ nguyên.
- CSV mẫu sáu dòng trống và hướng dẫn cũ giữ nguyên. Hướng dẫn ở báo cáo này bổ sung rõ cách tái lập frame và công cụ nhập điểm.
- Evidence mới: `output-p1-01/gate-p1-audit.json`, `focused-tests.txt`, `gui-smoke.json`, `verification.json`. Physical error/tolerance để null; không báo sai số hold-out thành sai số vật lý.
- **39/39 focused tests PASS, 0skip/0fail** (28 cũ +11 mới). Test GUI Tk dùng cửa sổ ẩn: click100%/200%, scroll→pixel gốc, measured fields giữ trống, không xuất số đo. Đây là smoke bằng ảnh lưu, chưa operator thử trên BMP controls thật. Chạy lại: `& $calPython -X utf8 -B -m unittest discover -s tests -p 'test_camera_calibration*.py' -v`.
- Sửa `core.py`, `__main__.py`, thêm `controls.py` và testP1; không viết lại tool hoặc thay H. Cập nhật context/FIX_PROGRESS/handoff. Không reset/revert/clean, stage/commit/tag/push; không camera/PLC/motion/YOLO/Baslerworker/Backend/SCADA/V3/tracking/routing/DigitalTwin.

**Thiếu để nghiệm thu:** BMP validation riêng; ≥6 measured controls cùng frame/plane; hồ sơ uncertainty/setup/registration; tolerance xác nhận; kết quả independent physical error đạt tiêu chí và review vùng sử dụng. Vì vậy **chưa chuyển P2 bằng một P1 đã nghiệm thu**. Dừng chờ operator cung cấp bằng chứng vật lý.

**VISION P1 — READY FOR PHYSICAL VALIDATION**
