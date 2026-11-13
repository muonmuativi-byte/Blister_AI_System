# Camera calibration — Reprint verified boards, 2026-10-15

**PROVISIONAL intrinsics; mapping INVALID cho PLC/PICK. STOP BEFORE COMMIT.** Fit thành công nhưng K/distortion chưa ổn định theo subset. Không phải FIT_FAILED, không phải VALID. Không tạo homography/prediction hoặc sai số độc lập giả.

## Git, dữ liệu và geometry

HEAD `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, index trống. Giữ source/tests/tài liệu và artifact các lượt trước, kể cả đề xuất Vision Standalone V3 chưa commit; không triển khai V3. Đọc AGENTS/context, các báo cáo calibration và source thực tế. Chỉ cập nhật tài liệu/handoff và tạo artifact ignored, không sửa công cụ.

Operator đã **in lại**, xác nhận vạch50mm và kích thước ngang/dọc đúng. Dùng bằng chứng mới cho hai bản NEW; mâu thuẫn số đo CAM-CAL-04 thuộc các bản cũ, không áp lên bản mới. Không yêu cầu ô vuông: cả A/B cố ý dùng **width6mm, height7mm**. A15×9 corners/16×10cells/outer96×70/span84×56; B9×5/10×6/outer60×42/span48×28mm. Chưa có hồ sơ dụng cụ/uncertainty; xác nhận operator không phải phép đo do Codex thực hiện.

Nguồn: `D:\Blister_AI_System\.runtime\camera_calibration\intrinsics_board_B_9x5(NEW)\` (22BMP) và `plane_board_A_15x9(NEW)\` (4BMP). Tất cả đọc được nguyên1280×960. Copy nguyên byte vào **reprint/intrinsics_B/** và **reprint/plane_A/**; **reprint/validation/** chỉ có hướng dẫn/header, chưa có ảnh hoặc control thật. Manifest ghi nguồn/đích/SHA. Không đưa ảnh cũ thu nhỏ, màn hình4mm hoặc A vào fitB. Ảnh contact sheet/preview được resize chỉ để review; fit đọc BMP gốc.

`grid()` hiện tạo `(6*c,7*r)`mm. B index0→1 tăngX6,0→9 tăngY7, last=(48,28); A0→15 tăngY7, last=(84,56). Grid các ảnh đầy đủ có topology nhất quán; cột9/15 theo chiều vật lý dài, không đổi6/7 theo trục màn hình. Audit xoay90° một ảnh B **trong RAM, không dùng fit** vẫn nhận9×5, lệch RMS0,0213px so góc gốc đã xoay (cho phép đảo180°), metric giữ6×7. Board đối xứng có thể đảo gốc180°; không suy gốc máy từ index0. Hai ảnhB12-22-39/12-24-10 có thứ tự đảo180° so phần lớn ảnh khác, không hoán đổi X/Y metric.

## Chất lượng và dataset dùng fit

- 21/22 B đủ45 góc;12-24-40 không đủ grid theo pipeline hiện hữu, không ghép/sửa điểm để cứu ảnh.
- Đã lưu nghiệm all21 để giữ mọi full detection. Sau review crop nguyên pixel, loại5 ảnh khỏi candidate chất lượng:12-23-15,12-23-27,12-23-45,12-24-10,12-24-13. Biên/góc nhòe và subpix11 dịch tối đa lần lượt2,211/3,946/8,530/4,786/4,530px. Đây là sensitivity, không ground truth; detectorSB thay cờ vẫn khá gần trên nhiều ảnh nên không kết luận toàn bộ gócSB sai bằng số dịch này. Không chốt nguyên nhân rung, focus hay phẳng nếu chưa đo. Không sử dụng điểm subpix thay thế.
- Candidate chính **16 B/720 corners**, chọn theo review độ nét trước so sánh subset; không chọn ảnh theo RMS hoặc giảm RMS bằng sửa điểm. Ảnh12-24-58 RMS cao nhất vẫn giữ. Bộ all21 RMS0,9239776843px, bộ16 RMS0,6745475547px; không coi chênh này là accuracy thật.
- Cả4 A đủ135 góc, có overlay. Operator xác nhận ảnh A đúng cao độ mặt phẳng. Câu hỏi camera/lens/focus/ROI giữa hai bộ NEW chưa được trả lời tường minh; cần ghi lại trước dùng lensB choA. Ảnh BMP không tự chứng minh settings giống nhau.
- Có biến đổi phối cảnh, không chỉ dịch/chỉ xoay trong ảnh. Tuy nhiên tilt suy từ candidate chỉ2,15…19,00°, góc normals lớn nhất34,50°; chưa đo độc lập. Normal tilt theo cameraX khoảng−6,84…+11,23°, theoY−15,79…+17,35°. Cần tăng nghiêng rõ hai chiều, đặc biệt hướng ít nghiêng, đồng thời giữ nét.
- Hull gộp góc16B phủ50,99% ảnh; rangeu106,85…1085,58/v130,47…850,11px, thiếu ràng buộc ở nhiều vùng rìa mà A phủ rộng hơn. Nearest pair khác23,03px RMS vị trí góc: không có lặp nguyên góc, nhưng số ảnh nhiều không đồng nghĩa pose đủ độc lập. Laplacian/clip lưu trong preflight, không dùng ngưỡng tùy ý để tuyên bố mọi ảnh sắc nét/không bão hòa.

## K/distortion và RMS từng ảnh

Candidate `reprint/output-20261015-01/intrinsics-reviewed.json` (16ảnh):

```text
K (pixel) = [[2168.543600, 0,           585.835767],
             [0,           2154.702786,478.787218],
             [0,           0,           1]]
d [k1,k2,p1,p2,k3] = [-0.1519438940, 2.6355008688,
                       0.0034516794, -0.0114026824, -27.5187336988]
RMS = 0.6745475547 px
```

Tên đầy đủ `Image__2026-10-15__<giờ>.bmp`. RMS là residual reprojection trên điểm fit, **không phải mm hoặc validation độc lập**. Cột all21 dùng model khác, chỉ đối chiếu chẩn đoán.

| Giờ ảnh | RMS fit16 px | RMS all21 px | Quyết định |
|---|---:|---:|---|
|12-21-22|0.399027|0.379721|Dùng fit16|
|12-21-49|0.586003|0.580792|Dùng fit16|
|12-22-03|0.457942|0.430508|Dùng fit16|
|12-22-14|0.397642|0.408449|Dùng fit16|
|12-22-39|0.443718|0.402621|Dùng fit16|
|12-23-02|0.978594|1.008895|Dùng fit16|
|12-23-15|—|0.943800|Loại fit16: nhòe/nhạy góc|
|12-23-27|—|1.321875|Loại fit16: nhòe/nhạy góc|
|12-23-35|0.623529|0.595673|Dùng fit16|
|12-23-45|—|1.499895|Loại fit16: nhòe/nhạy góc|
|12-23-57|0.804989|0.840620|Dùng fit16|
|12-24-05|0.965125|1.008409|Dùng fit16|
|12-24-10|—|1.817942|Loại fit16: nhòe/nhạy góc|
|12-24-13|—|1.456118|Loại fit16: nhòe/nhạy góc|
|12-24-17|0.578616|0.537792|Dùng fit16|
|12-24-35|0.381877|0.412875|Dùng fit16|
|12-24-40|—|—|Loại: thiếu grid|
|12-24-45|0.376214|0.354770|Dùng fit16|
|12-24-48|0.574777|0.577952|Dùng fit16|
|12-24-53|0.812101|0.767047|Dùng fit16|
|12-24-58|1.133649|1.283083|Dùng fit16|
|12-25-32|0.624316|0.607605|Dùng fit16|

All21 Kfx2143,435526/fy2126,593371/cx544,996626/cy451,370226;d=[−0,2078316644,2,9278096058,0,0002284354,−0,0147312743,−20,3717400889]. Baseline cũ21 ảnh dùng geometry đã tranh chấp RMS1,8002px được giữ riêng. Không suy cải thiện accuracy hoặc nguyên nhân lỗi chỉ từ RMS của các dataset khác nhau.

## Stability và quyết định homography

16 leave-one-out (15 ảnh/lần), chẵn/lẻ8/8 và đầu/cuối8/8, cùng object6×7 và pixel corners, không đổi mô hình5coeff:

| Tập | RMS px | fx px | fy px |
|---|---:|---:|---:|
| Main16 |0.674548|2168.544|2154.703|
| Leave-one-out range |0.615894–0.689724|2032.189–2218.024|2018.298–2201.202|
| Chẵn8 |0.663997|2233.142|2218.498|
| Lẻ8 |0.640447|1996.427|1981.803|
| Đầu8 |0.569815|1927.017|1915.412|
| Cuối8 |0.702727|2281.779|2264.285|

LOO cx561,405…607,914/cy460,017…491,518px; k3−116,381…−10,415. Nhóm đầu/cuối k3+18,064/−65,965 so main−27,519. Không chỉ so hệ số: tại **cùng pixel quan sát**, độ lệch khử méo so main16 lớn nhất:

| Điểm kiểm tra số học | Leave-one-out | Các nhóm8 |
|---|---:|---:|
| 945 gócB thuộc21 full views |3.992px|6.645px|
| 540 gócA |4.632px|17.734px|

Đây là disagreement model, không sai số độc lập. Solver300 iterations/epsilon1e−10 gần như không đổi nghiệm (maxprobe≈0,00000236px); tăng iterations không khắc phục instability tậpcon. σfx≈17,43px/σfy≈17,20px là covariance nội bộ, không uncertainty thực đã nghiệm thu. Chi tiết K/d/residual/pose từng subset nằm trongJSON.

**Intrinsics chưa phù hợp để chốt plane** dù A đã xác nhận cao độ. Chưa chạy plane/validate/predict, H và sai sốmm độc lập NOT_AVAILABLE. Có preview A khử méo bằng candidate để xem (`A-undistorted-PROVISIONAL.png`), không biến preview thành chứng cứ chính xác. `calibration_valid=false`, `machine_ready=false`; không đường cấp tọa độ cho PLC.

## Operator cần làm tiếp

1. Giữ nguyên camera/lens/focus/ROI cho toàn bộ capture mới; ghi lại setting và xác nhận giữaB/A. Không tự chỉnh focus giữa ảnh để chữa nhòe rồi gộp chung calibration.
2. Chụp bổ sung B rõ nét tại các hướng nghiêng **hai trục, cả hai dấu**, ví dụ khoảng20–30° nếu vẫn đọc rõ toàn bảng; đây là hướng dẫn tư thế, không số đo đã xác nhận hay quota đảm bảoVALID. Phân bố tâm và rìa, nhất là vùng sát biên đang thiếu; có vài khoảng cách khác nhau trong vùng vẫn nét. Dừng giữ bảng chắc trước lưu ảnh, kiểm tra crop100% các góc, chừa đủ viền. Có thể giữ16 ảnh hiện tại và bổ sung, không dùng ảnh bản in cũ.
3. Sau khi K/d ổn định, chọn một ảnhA đúng mặt chuẩn và chốt dấu vật lý gốc0/+X1/+Y15; ghi cao độ mặt đặc trưng trên vỉ. Tạo H trên điểm đã khử méo, xem fit error riêng.
4. Đo ít nhất6 control **khác các góc fit**, trải biên/tâm trongROI; ghi x/y trong cùng BOARD bằng dụng cụ độc lập, uncertainty và ảnh validation riêng nguyên1280×960. `reprint/validation/controls-template.csv` chỉ cóheader, không ground truth giả. Hull controls phải phủ>=50% hullfit theo guardtool. Chốt RMS/maxmm theo yêu cầu gắp; không tự đặt tolerance.
5. Sau validate báo dx/dy, Euclidean,mean/RMS/max/bias. BOARD mm vẫn chưa phải gantry ABS: cần đo BOARD→MACHINE sauHOME, TCP/offset và cao độ riêng trong scope được phép sau này.

## Tái hiện và kiểm thử

PowerShell, thư mục `D:\Blister_AI_System`. Exactargv/cwd/exit lưu `cli-all.json` và `cli-reviewed.json`. Lệnh tái hiện candidate16 (output mới, không overwrite):

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calData = 'D:\Blister_AI_System\.runtime\camera_calibration\reprint'
$calFiles = @((Get-Content -LiteralPath "$calData\output-20261015-01\reviewed-selection.json" -Raw | ConvertFrom-Json).accepted)
$calOut = "$calData\output-reproduce-01"
if (Test-Path -LiteralPath $calOut) { throw 'Chon output moi' }
New-Item -ItemType Directory -Path $calOut | Out-Null
& $calPython -X utf8 -B -m vision.calibration intrinsics --images @calFiles --cols 9 --rows 5 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id REPRINT-20261015-B --max-rms-px 5 --report "$calOut\image-report.json" --output "$calOut\intrinsics.json"
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

Gate5px là mức lưu candidate chẩn đoán như lượt trước, **không phải tolerance nghiệm thu**. CLI exit0 không nângVALID. Diagnostics dùng helper lượt trước được copy/adapt trong thư mụcignored; không viết lại công cụ. Các script preflight/diagnostics tạo output mới bằng exclusive writes; không chạy lại vào cùng output hiện có.

**Đã chạy lại28/28 focused tests PASS, 0skip/0fail** trong lượt2026-10-15; log `focused-tests.txt`. Thêm kiểm tra rotation/spacing/SHA/JSONpersistence/flags và preservation. Source/test không sửa. Toàn bộ artifacts mới ở `reprint/output-20261015-01/`: manifest, metadata, preflight, overlays, quality crops, models16/21, selection, per-view/subset/residuals, pose, preview và chart. Report mới này cùng cập nhật PROJECT_CONTEXT/FIX_PROGRESS/VISION_PICK_HANDOFF; giữ nguyên báo cáo cũ.

Không camera/PLC/servo/vacuum/conveyor/tracking, không YOLO/best.pt/Backend/SCADA/DigitalTwin/VisionStandaloneV3; khôngstage/commit/tag/push.

**REPRINT CALIBRATION: PROVISIONAL — NEEDS MORE EVIDENCE. STOP BEFORE COMMIT.**
