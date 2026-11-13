# CAM-CAL — Recapture optical calibration

2026-10-14. **PROVISIONAL — numerical fit hoàn tất, K/distortion chưa ổn định, chưa Homography/PLC-ready.** HEAD705ecff; giữ mọi source/tests/docs/artifacts cũ, không commit. Lượt recapture tiếp tục từ kết quả10 ảnh trong `CAM_CAL_03_NUMERICAL_FIT.md`, không ghi đè kết quả đó.

## Input, geometry và chất lượng

- Operator xác nhận span góc trong **B48×28mm, A84×56mm**, camera/lens/focus/ROI giữ nguyên. Suy ra bước cột6mm/hàng7mm đúng cấu hình cung cấp. A15×9 góc/16×10cells/outer96×70mm; B9×5 góc/10×6cells/outer60×42mm. Chưa có dụng cụ/uncertainty đo, hoặc biên bản cao độ/gốc vật lý của từng ảnhA. Không coi in100% tự là phép đo.
- 24 BMP B ở `D:\Blister_AI_System\.runtime\camera_calibration\intrinsics_board_B_9x5\`;4 BMP A ở `plane_board_A_15x9\`. Tất cả nguyên1280×960. Không dùng mẫu màn hình4mm hoặc bộA15×9 cho fit intrinsicsB.
- CLI/core hỗ trợ sẵn `--cols 9 --rows 5 --cell-width-mm 6 --cell-height-mm 7`:45 điểm `(6*c,7*r,0)`mm, index0→1 tăngX6,0→9 tăngY7, last=(48,28). Ordering topology nhất quán; rotation ảnh không đổi pitch6/7. Không cần sửa source/tests hay guardVALIDITY. Gốc detector đối xứng không tự đồng nhất gốc máy.
- **22/24 B đủ45 góc**. Hai ảnh `18-25-39`, `18-26-00` không có grid đầy đủ, ảnh gốc cho thấy biên nhòe; không sửa/ghép góc. Ảnh `18-26-33` tuy đủ45 nhưng nhòe rõ, alternateSB lệch tối đa20,785px và subpixel11 lệch11,692px → loại vì localization không đáng tin, không phải vì muốn RMS thấp. Giữ nguyên file và nghiệm22 ảnh để đối chiếu. Bộ review còn **21 ảnh**.
- Các ảnh khác residual cao vẫn giữ để điều tra. `18-19-52` và `18-20-44` không có độ lệch detector lớn như ảnh33 (alternateSB max0,123/0,065px), nên chưa thể quy lỗi của chúng cho cùng nguyên nhân góc35 cũ. `18-24-26` có maxshift2,151px, được gắn cờ cần kiểm tra; không tự sửa điểm. Cần đối chiếu phẳng/print/ánh sáng/optical model; chưa kết luận nguyên nhân vật lý.
- Grid B từng ảnh detection phủ14,35–28,67% diện tích ảnh; centroid x484,8…890,0/y262,2…687,9px. Có dịch chuyển và tilt thực thể hiện phối cảnh, tốt hơn bộ cũ. Candidate21 ước lượng tilt1,65–32,28°, góc giữa normals tối đa55,30°; đây là pose suy từK, không phải đo độc lập. Vùng trắng trong hull bão hòa43,1–48,5%; Laplacian các ảnh detect khoảng53,3–363,6, chỉ là chỉ báo tương đối phụ thuộc scale, không dùng ngưỡng tùy ý để loại hàng loạt.

## K, distortion và RMS từng ảnh

Candidate được bàn giao là **`intrinsics-reviewed.json`,21 ảnh**, không phải candidate22 ảnh đầu tiên. Không thay điểm hoặc đảo pitch. Nghiệm22 ảnh ban đầu RMS1,862866px được giữ tại`intrinsics.json`.

```text
K (pixel) = [2376.013636   0             713.826653]
            [0           2373.261317    549.493128]
            [0           0             1         ]

d = [k1, k2, p1, p2, k3]
  = [-0.0979148005, 2.3007099287, 0.0143317539,
      0.0210902687, -17.1613645683]

Overall reprojection RMS =1.8002004538px (945 training corners).
```

Tên đầy đủ mỗi ảnh là `Image__2026-10-14__<giờ>.bmp` trong folder B ở trên:

| Giờ ảnh | RMS px | Giờ ảnh | RMS px |
|---|---:|---|---:|
|18-18-17|0,674535|18-20-51|0,847666|
|18-18-25|0,777123|18-21-14|1,047124|
|18-18-32|0,780360|18-21-40|1,090335|
|18-18-37|1,203489|18-22-20|0,961079|
|18-18-43|0,643087|18-23-40|1,225962|
|18-19-24|1,648367|18-24-10|1,622551|
|18-19-34|0,837354|18-24-26|2,368417|
|18-19-52|**3,734155**|18-24-43|1,700403|
|18-20-09|2,422089|18-25-05|2,008356|
|18-20-31|2,521114|18-26-19|1,802087|
|18-20-44|**3,331011**| | |

Đây là fit error trên điểm detector, không phải độc lập, không phảimm. CLI gate5px được chọn cho lưu candidate chẩn đoán, **không phải tolerance quang học/vật lý được duyệt**. CLI vẫn xuấtINTRINSICS_CANDIDATE/calibration_valid=false/machine_ready=false; phân loại reviewPROVISIONAL ở file riêng, không sửa enum hay nâng thànhVALID.

## Stability và quyết định plane

Chạy21 leave-one-out (20 ảnh/lần), nhóm chỉ số chẵn/lẻ11/10 ảnh, nhóm đầu11/cuối10; cùng model5 hệ số, cùng corner không sửa:

| Tập | RMS px | fx px | fy px |
|---|---:|---:|---:|
| Toàn21 |1,800200|2376,014|2373,261|
| Leave-one-out — range |1,637…1,839|2270,226…2424,853|2266,485…2421,560|
| Chẵn11 |1,623809|2447,276|2440,107|
| Lẻ10 |1,936765|2335,553|2328,784|
| Đầu11 |1,917479|2831,375|2820,542|
| Cuối10 |1,494242|2284,729|2273,261|

Principal point leave-one-out:cx667,995…738,241,cy526,163…575,061px. Distortion đổi mạnh theo nhóm; k3 ở nhómđầu≈+56,29,nhómcuối≈+45,44 so với−17,16 ở toàn21. Không so hệ số đơn lẻ để tự kết luận: đã kiểm tra **cùngpixel** khử méo:

- Tại945 góc B đã quan sát: chênh tối đa3,906px ở leave-one-out,9,535px ở nhóm chia.
- Tại540 góc của4 ảnh A: chênh tối đa15,116px ở leave-one-out,**31,651px** ở nhóm chia. Đây là disagreement giữa các model, **không phải sai số so ground truth**.
- Trên lưới probe rộng100…1180/100…860: max32,891px leave-one-out và59,341px nhóm chia. Một số probe ngoài phân bố góc B, thể hiện nhạy ngoại suy; không dùng các số này thay accuracy trong vùng đã validation.
- Tăng solver từ default30 lên300 iterations/epsilon1e−10 giữ RMS/K gần như nguyên; probe change max≈0,000003px. Bất ổn subset không được giải quyết chỉ bằng thêm iterations.
- std nội bộ:σfx≈25,69px,σfy≈25,17px,σk3≈61,44; đây là covariance ước lượng của model, không phải uncertainty đo thực. RMS thấp hơn ở một subset không đủ chọn nó làm calibration chính.

**Điều kiện “K/d ổn định rồi mới dùng A” chưa đạt.** Cả4 A đủ135 góc và đã có overlay nhưng **không chạy plane/H/predict**. Không chọn mộtK/H đẹp để bỏ qua sự khác nhau31,65px trênA. H mới và pixel→BOARD mm:NOT_AVAILABLE. Không dùng K10 ảnh cũ hoặc rawH cũ thay kết quả recapture.

FIT_FAILED không áp cho nghiệm chính vì đã cóK/d hữu hạn và fit thành công; **PROVISIONAL** áp dụng do stability/independent validation thiếu. **VALID chưa đạt**, không xuất tọa độ choPLC. Ghi chú cao độ/mặt chuẩn/gốc vật lýA vẫn cần hoàn thiện trước bước plane, dù operator đã xác nhận kích thước và optical setup giữ nguyên.

## Đo controls độc lập — không có dữ liệu giả

1. Chốt gốcBOARD trên **ảnhA được chọn**, +X theo index1, +Y theoindex15; đối chiếu dấu vật lý. Ghi cao độ feature vỉ/mặt chuẩn, độ phẳng, setup revision và thời gian. Không mặc định gốc này làHOME hoặc gantry.
2. Đánh dấu >=6 điểm **khác các góc fit**, phân bố gần bốn vùng biên và thêm điểm ở giữa; không thẳng hàng, trongROI dùng. Tool yêu cầu hull controls>=50% hullfit; đây là guard độ phủ, không phải bảo đảm accuracy.
3. Đo x/y thực bằng dụng cụ độc lập trong frame vừa chốt, ghi độ phân giải/uncertainty. Không tính ngược từH hoặc lấy nominals của chính grid làm đáp án.
4. Lưu ảnh validation riêng nguyên1280×960, không dùng ảnh fit; ghi pixelu/v của đúng các dấu trên ảnh đó, không từpreview. Giữ mốc/plane, hoặc đo phép đổi frame nếu đã di chuyển.
5. CSV đúngheader`u,v,x_mm,y_mm`; số thập phân dùng dấu chấm. File`controls-template.csv` chỉ cóheader, **0 điểm đo**. Không gọivalidate cho tới có dữ liệu thật và RMS/maxmm được duyệt.
6. Sau đó tínhresidualX/Y, Euclidean,mean/RMS/max/bias, kiểm tra toànROI. Chỉ khi bằng chứng/tolerance đạt mới cân nhắcVALID_BOARD_ONLY; gantry/TCP/Z/registration cần đo riêng.

Bước khắc phục trước mắt: chụp lại3 ảnh bị loại, kiểm tra cao độ/độ phẳng và vùng các ảnh18-19-52,18-20-44,18-24-26; kiểm tra span ở nhiều hàng/cột, ghi uncertainty. Bổ sung vị tríbiên với ảnh sắc nét nếu cần ràng buộc distortion; không đặt lại quota15–25 như điều kiện trước mọi fit. Chưa có chứng cứ để tự đổi model/lens hoặc hiệu chỉnh số đo.

## Artifact, lệnh và kiểm thử

Output ignored: `D:\Blister_AI_System\.runtime\camera_calibration\output-recapture-01\`. `intrinsics-reviewed.json` là candidate21 ảnh; `intrinsics.json` giữ candidate22 ảnh. `preflight.json`, `reviewed-selection.json`, `operator-evidence.json`, hai CLI command JSON, `reviewed-stability-summary.json`, `reviewed-observed-point-stability.json`, `detector-sensitivity.json`, các fit`reviewed-*.json`, `contact-sheet.png`,26 overlays, `verification.json`, `calibration-status.json` và preservation records là bằng chứng. Không trộn file cũ/screen/A vào modelB.

Windows PowerShell tại`D:\Blister_AI_System`; lệnh thực tế fit dùng danh sách tường minh từmanifest, có exactargv/cwd/exit trongCLI JSON. Lệnh tái hiện (chọnoutput mới vì tool khôngoverwrite):

```powershell
Set-Location 'D:\Blister_AI_System'
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calEvidence = 'D:\Blister_AI_System\.runtime\camera_calibration\output-recapture-01'
$calFiles = @((Get-Content -LiteralPath "$calEvidence\reviewed-selection.json" -Raw | ConvertFrom-Json).accepted)
$calOut = 'D:\Blister_AI_System\.runtime\camera_calibration\output-recapture-reproduce-01'
if (Test-Path -LiteralPath $calOut) { throw 'Chon output moi' }
New-Item -ItemType Directory -Path $calOut | Out-Null
& $calPython -X utf8 -B -m vision.calibration intrinsics --images @calFiles --cols 9 --rows 5 --cell-width-mm 6 --cell-height-mm 7 --image-size 1280 960 --source REAL --setup-id CAM-CAL-RECAPTURE-AB-20261014 --max-rms-px 5 --report "$calOut\image-report.json" --output "$calOut\intrinsics.json"
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

**28/28 focused tests PASS trong lượt làm việc liên tục này**; source/tests không đổi sau lần chạy, không chạy lặp để báo count mới. Log thật ở`output-cam-cal-03-numerical-01/focused-tests.txt`. Bổ sung kiểm tra thực tế9×5/span48×28/metadata/persistence/validity flags và AST:PASS. Không thêm tests/source khi không cần sửa. Git diff/ignore/hash preservation kiểm tra cuối. Backend/SCADA/YOLO/model giữ nguyên; không camera/PLC/servo/vacuum/conveyor, không commit/tag/push.

**CAM-CAL RECAPTURE: PROVISIONAL — STOP BEFORE COMMIT.**
