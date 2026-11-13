# PIXEL TO BOARD MM — REAL data review

2026-10-15. **PIXEL TO BOARD MM — READY FOR REVIEW. PROVISIONAL BOARD mm; INVALID cho PLC/PICK.**

## Kết quả chính

Ảnh chọn: **Image__2026-10-15__12-20-34.bmp**, NEW A15×9,1280×960, ô6×7mm. Operator đã xác nhận đúng cao độ mặt phẳng. Chọn ảnh theo độ nhạy subpix thấp nhất đã ghi từ lượt trước, **trước khi biết hold-out error**, không chọn chỉ vì fit đẹp.

**Pixel(640,480) → BOARD(43.25982345,27.68551317)mm** bằng directH fit toàn135 góc, không khử méo. Gốc là góc trong dưới-phải của bảng trong ảnh; +X đi về góc1 bên trái, +Y đi về góc15 phía trên. Đây không phải gantryABS/HOME/TCP. Chỉ dùng trong mặt phẳng/ROI/setup của ảnh này, không ngoại suy toànFOV.

CLI `predict` trả exit2/INVALID có số dự đoán, với reasons INDEPENDENT_VALIDATION_MISSING_OR_FAILED và DISTORTION_NOT_EVALUATED; interpretationPROVISIONAL được lưu riêng, không sửa guard hoặc bậtVALID.

## Intrinsics: so sánh đúng16 ảnhB

Giữ manifest16 ảnh đã duyệt và toàn bộ pixelcorner; không dùng B cũ hoặc ảnhA đểfitK. CheckSHA và phát hiện lại khớp các góc (cho phép đảo thứ tự180° trênA). Source `vision.calibration` không sửa. Diagnostic helper dùng objectgrid/core hiện hữu và `cv2.calibrateCameraExtended` với flags công khai, lưu đầy đủmodel/flags/K/d/residual/imagehash/LOO/splits.

Ba model lồng nhau:5coeff hiện tại; fixk3=0; fixk2=k3=0 (giữk1,p1,p2). Modelthứba kiểm tra liệu cảradialbậc4/6 có đang thiếu ràng buộc; không giả định lens hoàn toàn không méo hoặc tangential=0. Theo [OpenCV Camera Calibration](https://docs.opencv.org/5.0/main_modules/calib.html), FIX_Kn giữ coefficient0 khi không dùng intrinsicguess; đã assert các hệ số fixed đúng0.

| Model | RMS fit px | fx LOO range px | Maxdelta A LOO px | Maxdelta A split px |
|---|---:|---:|---:|---:|
|5coeff|0.674548|2032.19–2218.02|4.632|17.734|
|k3=0|0.675858|2029.59–2213.68|4.013|6.196|
|k2=k3=0|0.675963|2028.40–2213.44|4.688|7.633|

Delta đo trên cùng540 gócA, từng subset so modeltoàn16 của chínhfamily.16LOO (15ảnh/lần), nhómchẵn/lẻ8/8 và đầu/cuối8/8; không chọnsubset làm modelchính. K/distortion đầy đủ:

| Model | fx / fy / cx / cy (px) | d=[k1;k2;p1;p2;k3] |
|---|---|---|
|five_coeff|2168.543596 / 2154.702783 / 585.835779 / 478.787219|-0.151943898; 2.635501172; 0.003451679; -0.011402681; -27.518738098|
|fix_k3|2167.796838 / 2153.745624 / 582.790945 / 479.034119|-0.074272969; -0.180128016; 0.003429771; -0.011750518; 0.000000000|
|fix_k2_k3|2168.905318 / 2154.693058 / 580.572051 / 478.831561|-0.085526711; 0.000000000; 0.003401587; -0.012025229; 0.000000000|

RMS từng ảnh (pixel, training residual):

| Giờ ảnhB |5coeff|k3=0|k2=k3=0|
|---|---:|---:|---:|
|12-21-22|0.399030|0.402051|0.398213|
|12-21-49|0.586004|0.583950|0.584959|
|12-22-03|0.457941|0.447211|0.447144|
|12-22-14|0.397643|0.396015|0.392013|
|12-22-39|0.443718|0.437703|0.437950|
|12-23-02|0.978594|0.969544|0.973260|
|12-23-35|0.623529|0.631350|0.631843|
|12-23-57|0.804991|0.803062|0.805325|
|12-24-05|0.965125|0.963266|0.967002|
|12-24-17|0.578616|0.584819|0.580394|
|12-24-35|0.381876|0.380289|0.379707|
|12-24-45|0.376214|0.381583|0.380280|
|12-24-48|0.574776|0.579876|0.576948|
|12-24-53|0.812104|0.815169|0.810991|
|12-24-58|1.133650|1.146459|1.149415|
|12-25-32|0.624318|0.631446|0.630215|

Kết luận model: **k3=0 phù hợp hơn làm candidate để review tiếp**, vì RMS chỉ tăng0,00131px nhưng giảm nhạy khử méo ngoài vùngB; không chọn theo RMS thấp nhất. Modelk2=k3=0 còn đơn giản hơn nhưng maxdeltaA7,63px cao hơn6,20px của k3=0, nên chưa có lợi thế rõ cho vùngA. Tại720gócB, maxdelta giữa các nhóm là6,645/6,201/5,168px; trade-off không có một model thắng mọi metric.

**K chưa ổn định hơn đáng kể**: k3=0 nhómđầu/cuối vẫnfx1927,82/2283,73px (5coeff1927,02/2281,78). LOO held-out-view reprojection pooledRMS0,76425/0,74397/0,74091px; mỗi viewheld-out phải solvePnP pose từ chínhview, nên đây chỉ kiểm tra khả năng dự đoán nội bộ, không measurementđộc lập. Tại cùng gócA, full5coeff so fullk3=0 chênh tối đa8,445px; hai model đơn giản khác nhau tối đa0,450px. Điều này cho thấy độ tự do radialbậc6 ảnh hưởng mạnh vùngA dù trainRMS gần bằng nhau.

Nguyên nhân kỹ thuật đã có bằng chứng: coefficient bậc cao nhạy với lựa chọnview, vùngA rộng hơn phân bốB; bỏk3 giảm phần nhạy này nhưng không chữa đượcfocal sensitivity. Không kết luận mọi bất ổn do thiếuảnh, focus hoặc bản in cong: chưa có phép đo chứng minh nguyên nhân vật lý duy nhất. Trước đó tăngiterations cũng không thaynghiệm đáng kể. Không tự thay số đo6/7 hay chỉnhcorner để épRMS.

## DirectH và ordering

Đã chạy CLI `plane` không truyềnintrinsics trên cả4A. Với bảng đối xứng, detector có thể trả đúng cùngtập pixel nhưng đảo thứ tự180°; thực tế12-20-25 đã xảy ra khi chạy lại. Phân biệt **reindex toàn bộlưới** với sửa vị trí góc. Dùng `core.fit_plane` hiện hữu để lưu model cógốc thống nhất dưới-phải; chiều15góc vẫnX6mm,9góc vẫnY7mm. Metadata `ordering` ghi có/khôngreverse và ảnhnguồn. Không swapwidth/height. Hai output root-level từ lầnassertordering dừng được giữ nhưartifact superseded; dùng file canonical trong`planes/*-board-frame-plane.json`.

Model chính `planes/12-20-34-board-frame-plane.json`:

```text
H raw pixel -> BOARD mm =
[[-0.07913776407,  0.001612263692, 92.62402471476],
 [-0.00152134595, -0.077317356755, 65.44506299886],
 [-0.000033063898, 0.000019520393, 1.0]]
[a,b,w] = H*[u,v,1]; BOARD=(a/w,b/w) mm
```

Schema field vẫn tên `homography_undistorted_px_to_board_mm` do tool hiện hữu; **lens=None nên input ởđây chínhlà rawpixel**, không có K/d tham gia. Fullfit135 RMS0,092179mm là trainingerror, không hold-out. RawH không mô tả đầy đủ méo lens; nó chỉ là xấp xỉ cục bộ trên mặt chuẩn.

## Hold-out phân bố rộng

Chốt split trước tính: giữ các góc có `(row+column)%2=1` làm67test,68góc còn lại fitH; đảo split thêm lần nữa để mỗi135góc có một dự đoán ngoài fit. Không dùng model135góc để tính metric hold-out. Tọa độ tham chiếu là `(6*c,7*r)` từ geometry operator xác nhận, **chưa phải từngcontrol đođộc lập**. Không gọi CLIvalidate hoặc bậtcalibration_valid.

| A | Mean67 mm | RMS67 mm | Max67 mm |
|---|---:|---:|---:|
|12-19-38|0.080003|0.102869|0.324853|
|12-20-25|0.074168|0.094683|0.305759|
|**12-20-34**|**0.070566**|**0.091467**|**0.315889**|
|12-20-43|0.080812|0.102852|0.306350|

Ảnh chọn: RMS_X=0,083710mm;RMS_Y=0,036864mm;biasX/Y=(+0,007197;−0,000528)mm;max|X|=0,304357/max|Y|=0,087039mm. Gộp dự đoán ngoàifit hai split135góc:mean0,071032/RMS0,092755/max0,315889mm.

Lớn nhất index75, (row5,col0), pixel≈(1174,67;385,88), BOARDnominal(0;35)mm:dx=+0,304357,dy=−0,084577mm. Tiếp theo91/77 gần bênphải ảnh; một số điểm hàngtrên như123 cũng cao. 13testpixels vớiu>1000 cóRMS0,15609mm,54điểm còn lại0,06719mm; chia vùng này đểmô tả residual, không loại điểm. CSV lưu từngindex/pixel/nominal/prediction/dx/dy/error/fold.

Có4/67 điểm sátbiên ngoài convexhull pixeltrain (đườnggrid méo nhẹ), vẫn giữ và ghi rõ để thấy sai sốbiên; splitđảo có10/68. Không giấu điểm hoặc lấy split tốt nhất. CácmodelA có frame gắn vịtrí bảng riêng; không dùng khácbiệt prediction giữa4ảnh làm sai số đo vì bảng đã đổi vịtrí.

So sánh chẩn đoán trên67góc ảnhchọn khi khửméo bằng modelB:5coeff RMS0,158739mm;k3=0 0,129195mm;k2=k3=0 0,126273mm, đều cao hơn direct0,091467mm. Chỉ là hold-out theo grid; chưa chứng minh rawH đúng thực hơn hoặc lenskhôngméo. B/Asetup chưa được xácnhận tườngminh giốngnhau nên lens transfer là giảđịnh chẩnđoán, không triển khai.

## Đo vật lý tiếp theo, có cần ảnh mới không?

**Chưa cần chụp thêm bộintrinsics để tiếp tục bước pixel→BOARD thửnghiệm.** Ưu tiên đo6dấu độc lập, trải4vùngbiên+2giữa, trongROI, khácgócfit. Ghi x/y thật từframe đã đánhdấu, pixel từmột ảnhvalidation riêng, dụngcụ/uncertainty vàtoleranceRMS/maxmm. File `physical-controls.csv` cóheader và6dòngtrống; hướngdẫn `MEASURE_SIX_POINTS.md`. Không điền0 hoặc tạo groundtruth từH.

Nếu validation cho thấy sai số vượt yêu cầu, hãy dùng phân bốresidual để quyếtđịnh kiểmtra phẳng/bảnin/caođộ/setting hay cần thêm poseintrinsics. Khi cần modelquanghọc ổnđịnh trênvùngrộng, thêmpose/coverage có mụcđích cóthể cần, nhưng không coi đó là bước bắtbuộc trước phépđo6điểm hiệnnay. Cầnxác nhận settingscamera/lens/focus/ROI giữnguyên để áp dụngmapping vàoảnhkhác.

RawH được guard hiệnhữu giữINVALID dù sau nàycontrolerror cóthểđạt vì distortionchưađánhgiá. Không thayguard; independentvalidation vàtoleranceđượcduyệt vẫn là điều kiện cần, chưa đủ để coiBOARD=gantry. PhépđổiBOARD→MACHINE/TCP/Z chưađo.

## Artifact, commands và kiểm thử

Folder ignored: `D:\Blister_AI_System\.runtime\camera_calibration\reprint\output-pixel-mm-01\`. ModelcomparisonJSON và63JSONfit (3family×21fit); môhìnhfixed vẫn5coeff với hệsốfixed0. `planes/plane-cli-commands.json` lưuargv/cwd/exit thật; CLIplane exit0, predict exit2doINVALID. H/holdout/residualCSV/PNG riêng; không đèartifactcũ.

PowerShell tại `D:\Blister_AI_System`, lệnh đọc prediction đã chạy:

```powershell
$calPython = 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe'
$calOut = 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\output-pixel-mm-01'
& $calPython -X utf8 -B -m vision.calibration predict --calibration "$calOut\planes\12-20-34-board-frame-plane.json" --pixel 640 480 --image-size 1280 960 --setup-id REPRINT-A-RAW-12-20-34
& $calPython -X utf8 -B -m unittest discover -s tests -p test_camera_calibration.py -v
```

Mongđợi prediction43,259823/27,685513mm kèmINVALID, khônglỗi cần nới guard. Helper`compare_models.py`/`direct_plane.py`/`render_board_review.py` lưu đầy đủ cách tính; táihiện fit phải dùng thưmụcoutput mới với đườngdẫninput tươngứng vì exclusivewrite. Không cóCLIflagmodelmới được giảvờ đã triểnkhai; modelablation chỉ làdiagnosticOpenCV trongartifact.

**28/28 focusedtests PASS,0skip/0fail**, chạy tronglượt này. KiểmtraSHAdataset/re-detection/rectangularspacing/fixedcoeff/reload/prediction/splitdisjoint vàgitdiff. HEAD705ecff/indextrống; source/tests khôngđổi. Tạo báo cáo này, cậpnhật context/FIX_PROGRESS/handoff; bảo toàn mọiartifactcũ. Không camera/PLC/XYZ/conveyor/vacuum/YOLO/Baslerworker/Backend/SCADA/VisionStandaloneV3, khôngstage/commit/tag/push.

**PIXEL TO BOARD MM — READY FOR REVIEW**
