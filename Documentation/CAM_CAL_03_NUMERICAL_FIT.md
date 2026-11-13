# CAM-CAL-03 — Numerical fit trên 10 ảnh bảng in thật

Ngày2026-10-14. **CAM-CAL-03 NUMERICAL FIT COMPLETED**. Trạng thái optical **PROVISIONAL — K/distortion không ổn định theo subset**. Đây là nghiệm số, chưa được validation độc lập, không dùng cho PLC motion/gantry/PICK.

Quyết định mới của người dùng thay điều kiện chờ15–25 ảnh: tính ngay trên10 ảnh sẵn có, không trộn mẫu màn hình. Không thay source/tests hay nới VALIDITY. CLI có guard tối thiểu8 ảnh (quy tắc của tool, không phải ngưỡng toán học của OpenCV);10 ảnh và subsets8/9 đi qua guard nên không cần sửa code. Không có hard minimum15 trong source.

## 1. Chính xác10 ảnh đã dùng và reprojection

Thư mục thật: `D:\Blister_AI_System\.runtime\camera_calibration\intrinsics\`. Mỗi tên dưới là BMP gốc1280×960, SHA-256 đã đối chiếu; tất cả nhận đủ15×9=135 góc. Model chính dùng đủ10 ảnh và1350 điểm, **không bỏ ảnh hoặc sửa điểm**. Mẫu màn hình4mm được giữ nguyên, không tham gia bất kỳ fit nào của báo cáo này.

| File | RMS reprojection px | Max điểm px | Index tại max |
|---|---:|---:|---:|
| Image__2026-10-14__14-42-02.bmp | 0,976203 | 3,996237 | 67 |
| Image__2026-10-14__14-42-16.bmp | 1,018165 | 3,552094 | 67 |
| Image__2026-10-14__14-42-23.bmp | 1,021248 | 4,165261 | 67 |
| Image__2026-10-14__14-42-30.bmp | 1,017479 | 3,789941 | 67 |
| Image__2026-10-14__14-42-50.bmp | 1,047377 | 4,151250 | 67 |
| Image__2026-10-14__14-42-55.bmp | **3,888965** | **9,196064** | 10 |
| Image__2026-10-14__14-43-03.bmp | 1,218943 | 3,153161 | 124 |
| Image__2026-10-14__14-43-08.bmp | 1,176229 | 2,987802 | 90 |
| Image__2026-10-14__14-43-13.bmp | 1,093028 | 2,854444 | 67 |
| Image__2026-10-14__14-43-18.bmp | 1,301616 | 3,714254 | 67 |

RMS tổng **1,6139121836px** = căn trung bình bình phương khoảng cách2D trên toàn bộ điểm, không phải trung bình10 RMS. Đơn vịpixel, không phải sai sốmm. Ảnh14-42-55 là ảnh residual cao rõ nhất, dùng fallback classical+subpixel5 khi SB không nhận được grid; các ảnh còn lại dùng SB theo pipeline hiện hữu. Điều này là liên hệ quan sát, chưa chứng minh detector fallback là nguyên nhân duy nhất. Không tự loại ảnh này khỏi nghiệm chính. Index67 thường lớn trên nhóm còn lại, cần kiểm tra cùng với góc35 cũ.

## 2. Geometry, ordering và đa dạng pose

Object points giữ nguyên `(6*c,7*r,0)`mm, `index=15*r+c`, c=0…14/r=0…8. Span84×56mm; index0=(0,0),1=(6,0),15=(0,7),134=(84,56). Không xoay/resize ảnh, không tráo6/7. Cả10 grid có topology cùng dấu, không thấy hàng/cột gấp hoặc đổi trục; ảnh/overlay phù hợp cột theo chiều15 góc của bảng. Đây là dùng số đo operator, chưa đo lại bảng. Gốc trên bảng đối xứng có thể đảo180°; chưa đăng ký gốc vật lý với máy.

- Grid hull phủ65,71–66,99% ảnh. Centroid thay đổi x574,56…670,48 và y421,27…556,29px: có dịch chuyển, phủ vùng trung tâm lớn nhưng các pose rất gần nhau.
- Theo nghiệm10 ảnh, normal bảng lệch camera Z khoảng1,20–2,02°; góc giữa hai normal lớn nhất **1,639°**. Đây là pose **ước lượng phụ thuộc candidate K**, không phải góc nghiêng đo thật. Kết hợp chỉ báo phối cảnh2D trước đó, chúng hỗ trợ nhận định thiếu đa dạng nghiêng thực, không chứng minh mọi ảnh trùng nhau.
- K có finite positive focal lengths và model khử méo vượt kiểm tra inverse→redistortion của source trên63 điểm trong ROI phân tích và99 điểm lưới toàn ảnh (ngưỡng số học0,01px). Điều này không kiểm chứng distortion vật lý giữa các điểm hoặc ngoài vùng quan sát. Hiệu chỉnh lớn nhất tại các probe lần lượt12,22 và17,64px.

## 3. K và distortion đã tính bằng CLI hiện hữu

```text
K (pixel) =
[ 1446.9908708415       0              576.7023870216 ]
[       0        1492.7120264282       467.7691761730 ]
[       0              0                     1     ]

fx =1446.9908708415   fy =1492.7120264282
cx = 576.7023870216   cy = 467.7691761730

d = [k1, k2, p1, p2, k3]
  = [-0.0734760377, -0.0615766182,
      0.00400861495, 0.000569012653, 0.3736559389]
```

CLI ghi `INTRINSICS_CANDIDATE`, calibration_valid=false, machine_ready=false; báo cáo phân loại **PROVISIONAL** theo yêu cầu mới. Không sửa enum hoặc JSON CLI để giả VALID. K không suy từ lens8mm, mà là fit trên ảnh thật bằng model pinhole5 hệ số sẵn có.

CLI bắt buộc `--max-rms-px`: lần này chọn **5px trước khi fit**, chỉ làm ngưỡng sàng lọc để lưu candidate chẩn đoán. Đây không phải tolerance được operator duyệt, không phải independent error hoặc tiêu chí gắp. Không nâng ngưỡng sau kết quả, không vô hiệu guard validity. Exit0 chỉ chứng minh tool hoàn thành fit và qua gate số này.

## 4. Stability: thay đổi lớn dù RMS tương tự

Chạy10 lần leave-one-out (mỗi lần9 ảnh), hai nhóm8 ảnh đầu/cuối, cùng135 điểm/ảnh và cùng model/default solver. Không thay corner hay chọn nghiệm tốt nhất làm kết quả chính. Bảng dùng phần giờ trong filename để rút gọn:

| Ảnh bị bỏ / subset | RMS px | fx px | fy px |
|---|---:|---:|---:|
| Không bỏ —10 ảnh | 1,613912 | 1446,991 | 1492,712 |
| Bỏ14-42-02 | 1,669470 | 1524,767 | 1572,920 |
| Bỏ14-42-16 | 1,665422 | 1404,809 | 1447,408 |
| Bỏ14-42-23 | 1,666242 | 1526,618 | 1574,176 |
| Bỏ14-42-30 | 1,666363 | 1338,998 | 1381,712 |
| Bỏ14-42-50 | 1,664656 | 1468,565 | 1514,881 |
| Bỏ14-42-55 | **1,095902** | **1963,573** | **2022,646** |
| Bỏ14-43-03 | 1,647866 | 332,392 | 343,715 |
| Bỏ14-43-08 | 1,652951 | 351,266 | 363,058 |
| Bỏ14-43-13 | 1,657771 | 324,785 | 335,868 |
| Bỏ14-43-18 | 1,643916 | 1672,831 | 1726,008 |
| 8 ảnh đầu | 1,697983 | 350,972 | 362,779 |
| 8 ảnh cuối | 1,731262 | 1854,476 | 1909,900 |

Trong leave-one-out: fx324,785…1963,573; fy335,868…2022,646; cx550,892…619,688; cy421,757…570,680px. Bỏ14-42-55 giảmRMS nhưng tăngfocal khoảng35,7%/35,5%; không thể dùng việc giảmRMS này làm bằng chứng hiệu chuẩn tốt hơn. Distortion cũng đổi mạnh; ví dụk3 từ0,373656 ở model chính tới4,76265 khi bỏ14-42-55, hoặc gần−0,00004 khi bỏ14-43-13.

So phép khử méo tại **cùng63 pixel** (u120…1160,v120…840): chênh max giữa nghiệm chính và leave-one-out tới1,479px; tính cả hai nhóm8 ảnh tới1,911px. K có thể đổi rất lớn trong khi hiệu chỉnh ảnh trong vùng quan sát đổi ít hơn; cả hai cần được báo, không suy ra accuracy mm từ biến độngK.

`calibrateCameraExtended` cho độ lệch chuẩn nội bộ của model chính khoảngσfx623px, σfy643px (khoảng43% focal), σk3≈1,019. Subset bỏ14-43-08 trả covariance/std không hữu hạn ởfx/fy/k1/k2/k3; lưu **null kèm chỉ số và cờ lỗi**, không thay bằng0. Đây là cảnh báo conditioning, không phải uncertainty metrology độc lập. Thứ tự/thông số trả về đối chiếu [OpenCV calibrateCamera](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html); phiên chạy thực dùngOpenCV5.0.0.

Kiểm tra số vòng lặp: full10 và subset bỏ14-42-55 được chạy thêm criteria300/epsilon1e−10. Full10 vẫn RMS1,613912, K sai khác dưới0,00001px so default; subset9 vẫn RMS1,095902 vàfocal≈1963,573/2022,645. Kết quả không được giải thích đơn giản bằng default30 iterations. Nghiệm số tồn tại nhưng dữ liệu không ràng buộc optical parameters đủ ổn định; chưa khẳng định suy biến toán học tuyệt đối/rank bằng0.

## 5. Điều tra góc35 trên ảnh13-05-01

Ảnh cũ này **không thuộc10 ảnh fit K**. Dùng riêng để chẩn đoán, không coi là validation controls độc lập:

- Production detector lặp lại index35(row2,col5) tại(806,28656;673,60156)px. Index và nominal(30,14)mm đúng quy ước grid; không có bằng chứng đổi6/7 hay swap hàng/cột.
- Cửa sổsubpixel11/15 dịch9,76089/10,16841px, giữ nguyên như evidence trước.
- Thử cô lập cờ SB, đều giữNORMALIZE và cùng ảnh: EXHAUSTIVE đơn lẻ hoặc ACCURACY đơn lẻ cho góc gần(797,17…797,18;668,67)px; **kết hợp EXHAUSTIVE+ACCURACY** như source cho(806,29;673,60). Các cấu hình vẫn đủ135 góc, đã align thứ tự180° trước so. Chênh≈10,35–10,37px: **đã tái hiện độ nhạy theo tổ hợp detector flags trên đúng ảnh này**.
- Giao đường hàng/cột từ các góc lân cận, bỏ góc35, ở≈(797,37;668,10). Đây là ước lượng nội tại, chưa phải ground truth đo thực.
- Giữ candidateK cố định, fit pose của ảnh cũ bằngsolvePnP: RMS1,61746px, max9,22018px tại35. Pose refit vẫn dùng các góc detector nên không phải independent validation và không tạo reference-plane mapping.

Bằng chứng nghiêng về vấn đề localization cục bộ theo cấu hình detector, không phải lỗi indexing toàn grid. Chưa chứng minh nguyên nhân sâu là print/blur/flatness/lighting hoặc vị trí nào đúng tuyệt đối. **Không thay detector/điểm/model chính để hạ lỗi**. Không suy từ việc đổi cờ có RMS thấp hơn rằng nó luôn tốt trên ảnh khác.

## 6. Mapping pixel→BOARD và trạng thái

| Mức | Quyết định lần này |
|---|---|
| FIT_FAILED | Không áp cho nghiệm chính: OpenCV trảK/d hữu hạn, CLI hoàn thành, inverse kiểm tra số học đạt |
| PROVISIONAL | **Áp dụng**: có nghiệm số nhưng K/d không ổn định, thiếu independent validation/tolerance |
| VALID | **Chưa đạt**; không suy từ reprojection RMS, không cho PLC motion/PICK |

Thư mục `plane/` và `validation/` vẫn trống. Có ảnh cũ13-05-01 nhưng `board-plane.json` CAM-CAL-02 ghi rõ: `Physical origin, plane height and camera setup not independently verified.` Chưa có hồ sơ đặt bảng đúng mặt phẳng phù hợp. Theo yêu cầu lần này, **dừng substep corrected homography**, không mặc định lấy ảnh fit intrinsics làm reference plane.

Pixel(640,480) → **BOARD mm mới: NOT_AVAILABLE**. Không phát hành corrected H hoặc đoán tọa độ máy. Ví dụ raw cũ(42,107188;28,068199)mm thuộc CAM-CAL-02, vẫn INVALID và **không phải kết quả K/d lần này**. Không chạy plane/validate/predict mới. Đã có undistorted preview để review optical candidate, không phải chứng nhận plane.

## 7. Outputs và minh họa

Toàn bộ artifacts mới nằm ngoài Git source: `D:\Blister_AI_System\.runtime\camera_calibration\output-cam-cal-03-numerical-01\`.

- `intrinsics.json`: output trực tiếp từ CLI, đủ metadata/K/d/10 nguồn ảnh/hash/6×7mm/span84×56.
- `intrinsics-image-report.json`, `selected-images.json`, `detections.json`: input và135 góc từng ảnh, không có ảnh màn hình.
- `all10-default.json`, `leave-out-00…09.json`, `first8-default.json`, `last8-default.json`, hai file`*-tight.json`, `stability-summary.json`: pose, residual từng điểm/từng ảnh, K/d/std/probes và subset diagnostics.
- `corner35-revisit.json`, `corner35-flag-isolation.json`, `corner35-diagnostic.png`: thí nghiệm định vị, không dùng để thay điểm fit.
- `numerical-review.png`: ảnh raw với góc/trục BOARD theo ordering/pixel thử, preview khử méo, per-image RMS và biểu đồsubset. NhãnPROVISIONAL; BOARD mm tại pixel thử ghiNOT_AVAILABLE. `undistorted-first-view.png` nguyên1280×960 và `first-view-numbered-corners.png` để xem riêng.
- `cli-command.json`: exact argv/stdout/stderr/exit/cwd và ý nghĩa gate5px; `focused-tests.txt`, baseline/preservation/status records. Helper`diagnose_print10.py`/`render_review.py` là audit một lần trên input cố định, không thay tool calibration hiện hữu.

## 8. Lệnh thực tế và tái hiện

Terminal **Windows PowerShell**, chạy từ`D:\Blister_AI_System`. Lần thực tế dùngsubprocess với10 đường dẫn tường minh trong`cli-command.json`; đoạn dưới dựng lại đúng danh sách. Output hiện đã tồn tại, chọn tên thư mục mới khi chạy lại; tool không overwrite.

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calData = 'D:\Blister_AI_System\.runtime\camera_calibration\intrinsics'
$calTimes = @('14-42-02','14-42-16','14-42-23','14-42-30','14-42-50','14-42-55','14-43-03','14-43-08','14-43-13','14-43-18')
$calFiles = @($calTimes | ForEach-Object { Join-Path $calData "Image__2026-10-14__$_.bmp" })
$calOut = 'D:\Blister_AI_System\.runtime\camera_calibration\output-cam-cal-03-numerical-01'
# Khi tai hien: doi calOut sang ten moi, sau do tao thu muc neu chua co.
& $calPython -X utf8 -B -m vision.calibration intrinsics --images @calFiles --cols 15 --rows 9 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id CAM-CAL-03-PRINT10-OPTICAL-PROVISIONAL --max-rms-px 5 --report "$calOut\intrinsics-image-report.json" --output "$calOut\intrinsics.json"
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

CLI fit thực tế exit0. Full CLI và extended diagnostic RMS khớp trong2e−15px; K có sai khác số học nhỏ<8e−6px giữa hai đường gọi, không yêu cầu bit-identical. Helper ban đầu dừng do assertion1e−8 quá chặt, được sửa thành1e−4 cho phép đối chiếu số học; không sửa source hoặc dữ liệu. Một lần ghi diagnostics gặpstdNaN; helper giữNaN dưới dạngnull+cờ nonfinite và tiếp tục các subsets. Các điều chỉnh này chỉ sửa ghi/đối chiếu diagnostics, không ép solver thành công hoặc thay corner.

## 9. Giới hạn và bước đo vật lý nhỏ nhất tiếp theo

1. **Để thử BOARD mm:** cung cấp hồ sơ xác nhận ảnh plane cũ phù hợp hoặc1 ảnh reference mới tại đúng mặt phẳng/cao độ feature vỉ, gốc/+X/+Y được đánh dấu, bảng phẳng. Điều này giải quyết blocker plane riêng, không tự chữa K thiếu ổn định.
2. **Để kiểm tra accuracy:** >=6 controls đo độc lập phủ tâm/biên vùng dùng, ảnh riêng cùngsetup/plane, đo(x_mm,y_mm) vàuncertainty; chốt RMS/max mm được chấp nhận. Không lấy các góc fit hoặc H để tạo đáp án kỳ vọng.
3. **Để giải quyết bất ổn đã đo:** bổ sung một nhóm nhỏ có chủ đích, ví dụ4 view bảng in6×7 nghiêng trái/phải và trước/sau rõ, giữ camera/focus/ROI, full135 góc. Fit lại cùng10 ảnh và xem K/d/subset có ổn định hơn không. Đây là bước sửa thiếu pose cụ thể sau phân tích, **không quay lại điều kiện cứng15–25 ảnh trước mọi fit**, cũng không bảo đảm4 ảnh là đủ.
4. Kiểm tra khu vực vật lý tương ứng35/67 và ảnh14-42-55: độ phẳng, print spacing/edges, focus/glare, đối chiếu góc có đánh dấu. Các yếu tố chưa đo không được ghi là nguyên nhân đã chốt.
5. BOARD→gantry sauHOME/TCP/Z/offset và independent checks là giai đoạn sau; không có tọa độmáy hay lệnhPLC trong tác vụ này.

## 10. Git, tests và phạm vi

HEAD `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, index trống; không stage/commit/tag/push. Calibration source/tests, worker/model/backend/WebSocket/SCADA giữ nguyên. Thay đổi tracked/untracked tài liệu chỉ gồm báo cáo này và cập nhật CAM_CAL_03/context/FIX_PROGRESS/handoff; artifacts mới Git-ignored.

Focused calibration regression **28/28 PASS lần này**, gồm geometry rectangular, intrinsic recovery, CLI/report/persistence, distortion, independent validation/validity guards; dùng fixture offline trong tests, không giả là số đo thật. Không thêm test vì không đổi code. Syntax/AST/diff/hash và bảo toàn ảnh/source được ghi tại`preservation-check.json`. Không chạy backend/database/service regression không liên quan tới source không đổi, không mởcamera/PLC/motion/tracking/Product Sensor/Digital Twin.

**CAM-CAL-03 NUMERICAL FIT COMPLETED — PROVISIONAL, NOT STABLE, NOT MACHINE READY. STOP.**
