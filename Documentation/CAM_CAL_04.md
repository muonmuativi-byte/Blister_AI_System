# CAM-CAL-04 — BOARD GEOMETRY VERIFICATION

2026-10-14. **GEOMETRY_CONFLICT: đã xác nhận đo ngoài vùng ô, nhưng kích thước ô và đường bao chưa thống nhất; chưa refit. Mapping INVALID cho PLC/PICK.** Các số đo mới thay thế giả định6×7mm cho việc sử dụng tiếp theo, nhưng chưa được coi là geometry đã nghiệm thu. Giữ nguyên source/tests/ảnh và mọi candidate/artifact cũ để so sánh.

## 1. Kích thước đang xét

Operator đã xác nhận A khoảng92×67mm, B khoảng58×40mm là **hai mép ngoài vùng ô đen trắng, không gồm viền trắng**. Sau đó báo ô6×6mm, rồi sửa thành khoảng6×6,5mm (“xấp xỉ7mm”). Chưa có phép đo qua nhiều ô, dụng cụ/độ chia hoặc độ đồng đều. Không nhầm với span góc trong, cũng không nối hai ô đen ngoài cùng bất kỳ vì màu ô biên luân phiên.

| Bảng | Inner corners | Cells toàn pattern | Outer thiết kế | Outer mới báo cáo | Pitch ước lượng có điều kiện | Inner span suy ra có điều kiện |
|---|---|---|---|---|---|---|
| A |15×9|16×10|96×70mm|≈92×67mm|5,75×6,70mm|80,50×53,60mm|
| B |9×5|10×6|60×42mm|≈58×40mm|5,80×(40/6)mm ≈5,80×6,6667mm|46,40×(80/3)mm ≈46,40×26,6667mm|

Đây là **PROVISIONAL arithmetic**, chỉ đúng khi đo đúng vùng và grid đủ đều. Chữ số thập phân từ phép chia không làm số đo “khoảng” trở nên chính xác hơn. Không dùng cùng một pitch cho cảA/B. Kích thước6×7mm trong kết quả cũ là baseline lịch sử, không được tự tiếp tục mặc định là kích thước thực.

### Cập nhật operator: hình học vẫn mâu thuẫn

| Bảng | Outer báo cáo | Outer nếu ô6×6mm (đã sửa lại) | Outer nếu ô6×6,5mm (mới nhất) |
|---|---|---|---|
| A,16×10 ô |≈92×67mm|96×60mm|96×65mm|
| B,10×6 ô |≈58×40mm|60×36mm|60×39mm|

Không chọn một bộ số làm sự thật, không lấy trung bình các báo cáo và không làm tròn6,5 thành7mm: mức thay đổi pitchY là khoảng7,69%. Chưa kết luận bản in co không đều; nguyên nhân chênh có thể nằm ở phép đo hoặc hình học, cần bằng chứng. Các pitch5,75×6,70 và5,80×6,6667 phía trên vẫn chỉ là phép chia có điều kiện. **GEOMETRY_CONFLICT / NEEDS_REMEASUREMENT**, không phải FIT_FAILED vì chưa chạy refit. `calibration_valid=false`, `machine_ready=false`.

Bước đo ngắn nhất: trên chính bản đã chụp, đo span góc trong A qua14 khoảngX và8 khoảngY; B qua8 khoảngX và4 khoảngY. Ghi chiều dài đọc trực tiếp, số khoảng, dụng cụ và độ chia nhỏ nhất; đo thêm nhiều hàng/cột để kiểm tra đồng đều. Không cần cố đạt các kích thước thiết kế.

## 2. Source và khả năng nhập

Đã kiểm tra `vision/calibration/core.py` và `__main__.py`: `cell_size()` yêu cầu cả hai pitch hữu hạn,dương; không trộn với`square-mm`. `grid(cols,rows,...)` tạo:

```text
index = r*cols+c
point_BOARD = (c*cell_width_mm, r*cell_height_mm, 0)
inner span = ((cols−1)*cell_width_mm, (rows−1)*cell_height_mm)
```

CLI đã có hai tham số riêng, metadata lưu hai pitch/span. Không cần sửa code, không thay detector/corners hoặc guardVALIDITY. Kiểm tra parser và grid với các giá trị phân số mới đã PASS; đây là kiểm tra software/hình học khai báo, **không phải đo thực hoặc refit**. Xoay bảng trong ảnh không tự đổi width/height vật lý.

Các tham số chuẩn bị, **chưa chạy calibration**:

```text
A plane:      --cols 15 --rows 9 --cell-width-mm 5.75 --cell-height-mm 6.70
B intrinsics: --cols 9  --rows 5 --cell-width-mm 5.80 --cell-height-mm 6.666666666666667
```

## 3. Tái sử dụng ảnh

- Kiểm traSHA: **21 ảnhB đã chọn và4 ảnhA khớp bản lưu**, kích thước1280×960/metadata giữ nguyên. Source images còn đủ; không cần chạy camera để sửa tọa độ object points.
- Có thể tái dùng nếu số đo mới thuộc **đúng hai bản trong ảnh**, lúc chụp và lúc đo không co/giãn/cong lại, grid đồng đều/ổn định và chất lượng ảnh vẫn phù hợp. Đổi tọa độmm không đổi pixel corner. Không cần chụp lại chỉ vì cấu hình trước dùng6×7 sai.
- Ba ảnhB đã loại ở recapture vẫn giữ loại:18-25-39,18-26-00 không đủ detection;18-26-33 blur/localization không ổn định. Sửa pitch không chữa ảnh nhòe hoặc detector ambiguity. Không thêm ảnh màn hình4mm, không trộn patternA vào fitB.
- Nếu đo một bản in mới khác bản trong ảnh, hoặc bản đã biến dạng từ lúc chụp, không gán số đo mới cho ảnh cũ. Nếu in lại phải chụp bản mới; ảnh cũ giữ làm lịch sử.

## 4. So sánh trước/sau và stability

**Chưa refit**: vùng đo đã xác nhận, nhưng pitch báo6×6,5mm không thống nhất với kích thước ngoài; thiếu số đo lặp/đồng đều vàuncertainty. Không điềnK/d/RMS “sau” bằng phép suy đoán.

Baseline21 B trong `output-recapture-01/intrinsics-reviewed.json` dùng6×7mm: RMS1,800200px; fx2376,013636/fy2373,261317/cx713,826653/cy549,493128;d=[−0,0979148005,2,3007099287,0,0143317539,0,0210902687,−17,1613645683]. LOO fx2270,226…2424,853; các nhóm11/10 cófx2831,375/2284,729; cùnggócA khử méo chênh tới31,651px. Những số này mô tả **model với geometry cũ đang bị nghi ngờ**, không phải calibration thực đã xác minh hoặc nguyên nhân instability đã chốt.

Vì sao đổi thang đo không tự chữa intrinsics:

- Với phép co đồng đều`s`, thay`P→sP` và`t→st` thì tỷ số tọa độ camera`X/Z,Y/Z` giữ nguyên; K(pixel), distortion và reprojection có thể giữ nguyên. Đây là suy luận từ [mô hình chiếu OpenCV](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html), không phải một refit đã chạy.
- Hai chiều co khác nhau làm đổi **tỷ lệ hình dạng**, có thể làmK/d/pose/RMS thay đổi. Từ số đo tạm: A width/height scale≈0,958333/0,957143, aspect đổi≈+0,124%; B≈0,966667/0,952381, aspect đổi≈+1,5%. Do số đo còn “khoảng”, chưa biết phần chênh này là biến dạng thật hay sai số đo.
- Hai pitch trung bình không mô tả được co không đều theo hàng/cột, ô méo, shear hoặc bảng không phẳng. Fit có thể hấp thụ lỗi bảng vào distortion mà RMS vẫn thấp. Không sửa tọa độ từng góc hoặc chọnpitch để tối thiểu hóaRMS thay phép đo vật lý.

Sau khi xác minh geometry: giữ nguyên21 ảnh/detector/model/tiêu chí và subset IDs để so trước/sau; chạy CLI với pitchB mới, lưu thư mục phiên mới và evidence số đo. So K/d, RMS từngảnh, leave-one-out và các nhómcũ, chênh tọa độ khử méo tại cùng pixelB/A. Chỉ sau optics ổn định và có xác nhậnmặtchuẩnA mới xem xét plane; >=6 controls độc lập và approved tolerance vẫn bắt buộc trướcVALID_BOARD_ONLY. Không chọn nghiệm chỉ vìRMS thấp hơn.

## 5. Operator cần đo/xác nhận

1. Phạm vi không viền đã được operator xác nhận. Đo lại để giải quyết mâu thuẫn outer/pitch6×6,5mm; xác nhận đúng bảnA/B được chụp. Ghi nhận diện bản in, phương pháp/dụng cụ và độ chia nhỏ nhất.
2. Mỗi bảng đo outerwidth ởtrên/giữa/dưới và outerheight ởtrái/giữa/phải; lặp lại cùngđoạn để biết độ lặp. Ghi số đọc gốc, không làm tròn thành92/58 để khớp dự kiến.
3. Đo thêm **inner span** giữa góc đầu/cuối trên một số hàng/cột: A14 khoảngX/8 khoảngY; B8 khoảngX/4 khoảngY. Đo các cụm sốô bằng nhau ởđầu/giữa/cuối để kiểm tra đồng đều bêntrong; outerrectangle đều một mình chưa chứng minh mọi ô đều. Suy pitch=`chiều dài đo/số khoảng thực`, không nhầm sốgóc với sốkhoảng.
4. Kiểm tra các đường hàng/cột thẳng, hai trục vuông, hai đườngchéo và độ phẳng khi gắn nền; ghi vị trí nhăn/hở/bong nếu có. Không suy nguyên nhân phẳng chỉ từ residual ảnh. Không dùng chính camera chưa hiệu chuẩn làm thước độc lập.
5. Khi các phép đo không thống nhất vượt độ không chắc chắn của dụng cụ hoặc không đáp ứng ngân sách accuracy đã thống nhất, xem xét in/đo lại bằng phương pháp phù hợp. Chưa có tolerance nên không đặt ngưỡngmm tùy ý. Mẫu nhập số đo nằm ở`output-cam-cal-04-geometry-01/operator-measurements.md`, đểtrống dữ liệu chưa có.

## 6. Có cần in lại không?

**Chưa thể quyết định.** Co đồng đều và ổn định không buộc in lại: có thể hiệu chuẩn với pitch thực đã đo. Nếu grid biến dạng không đều, không vuông/phẳng, hoặc phép đo không đủ chính xác cho mục tiêu, nên in/gắn/đo lại thay vì ép nghiệm. In100%/Actual Size, tắtFit/Shrink là thao tác chuẩn bị; vẫn phải đo bản mới, không coi tùy chọndriver là bằng chứng kích thước. Nếu dụng cụ là giới hạn, cải thiện đo trước; in lại đơn thuần không làm giảmuncertainty của dụng cụ.

## 7. Lệnh dự kiến sau xác minh — KHÔNG CHẠY LÚC NÀY

WindowsPowerShell tại`D:\Blister_AI_System`; giữ đúngmanifest21B. Nếu số đo cuối thay đổi, thay các giá trị bên dưới bằng kết quảđã xácminh, không lấy bảngước lượng làm dữ liệu chínhthức.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calFiles = @((Get-Content -LiteralPath '.runtime\camera_calibration\output-recapture-01\reviewed-selection.json' -Raw | ConvertFrom-Json).accepted)
$calCellX = $null  # Dien pitch X cua B sau khi do/xac minh
$calCellY = $null  # Dien pitch Y cua B sau khi do/xac minh
if ($null -eq $calCellX -or $null -eq $calCellY) { throw 'Chua xac minh geometry; dung refit' }
$calOut = 'D:\Blister_AI_System\.runtime\camera_calibration\output-cam-cal-04-refit-01'
if (Test-Path -LiteralPath $calOut) { throw 'Chon output moi' }
New-Item -ItemType Directory -Path $calOut | Out-Null
& $calPython -X utf8 -B -m vision.calibration intrinsics --images @calFiles --cols 9 --rows 5 --cell-width-mm $calCellX --cell-height-mm $calCellY --image-size 1280 960 --source REAL --setup-id CAM-CAL-RECAPTURE-AB-20261014 --max-rms-px 5 --report "$calOut\image-report.json" --output "$calOut\intrinsics.json"
```

Gate5px chỉ giữ giống baseline cho chẩn đoán, không tolerance nghiệm thu. Không chạy script này trước xácminh và không coi exit0 làVALID. Setup-id giữ cho cùngoptics đã được xácnhận; nếu camera/lens/focus/ROI đổi thì táchsetup/capture thíchhợp. PlaneA sau này phải dùngpitchA riêng5,75/6,70 nếuđượcxácnhận, không kế thừa5,80/(40/6) củaB. CLI cho phép lensB/patternA khác nhau khi optics/setup/image size đúng.

## 8. Git, kiểm chứng và bàn giao

HEAD705ecff/indextrống; source/tests/metadata/ảnh cũ giữ nguyên. Thêm báo cáoCAM_CAL_04 và updatecontext/FIX_PROGRESS/handoff; evidence/phép tínhđiều kiện/form/hash trong ignored`output-cam-cal-04-geometry-01/`. Không cóintrinsic mới/H/finalprediction hoặc controls giả. Không sửa source nên không cần chạy lạifocused suite sau sourcechange;28/28 là checkpoint trước, không tuyênbốrerun. Đợt này kiểm tra parser/gridfractional/inputSHA/diff/preservation, kết quả trongJSON.

Không camera/PLC/motion/servo/vacuum/conveyor/YOLO/Backend/SCADA/DigitalTwin; khôngstage/commit/tag/push. **CAM-CAL-04 — BOARD GEOMETRY VERIFICATION.**
