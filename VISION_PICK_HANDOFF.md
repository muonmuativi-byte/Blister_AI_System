# VISION PICK HANDOFF — chuyển sang chat Thiết kế Auto PLC

> **Gate P1 cập nhật 2026-10-15:** READY FOR PHYSICAL VALIDATION, **NOT ACCEPTED; chưa P2 theo gate**. DirectH/BOARD prediction cũ giữ nguyên, controls còn6dòngtrống, chưa BMPvalidation/tolerance/physicalerror. Đã bổ sung `collect-controls` offline (pixelclick + measured X/Y nhập tay, hồ sơ đo/hash), status/ROI loadguard và metrics theo vùng;39testsPASS. Xem `Documentation/VISION_GATE_P1.md` để giữ/đăng ký lại BOARD nếu bảngA đã di chuyển. Không bắt gắn K unstable vào DirectH. Calibration_valid/machine_ready vẫnfalse, không gửi target/lệnh PLC.

> **PIXEL TO BOARD MM 2026-10-15:** DirectH raw trênNEW A12-20-34 đã tính theo yêu cầu thử:pixel(640,480)→BOARD(43,25982345;27,68551317)mm, gốc trongdưới-phải/+Xtrái/+Ylên. PROVISIONAL;hold-out67gócRMS0,091467/max0,315889mm KHÔNGlàvalidationvậtlý. Modelk3=0 giảmđộnhạycorrection nhưngK vẫnunstable. Chưađộc lập6controls/tolerance, chưaBOARD→gantry/TCP/Z; calibration_valid=false,machine_ready=false,PLC/PICK INVALID. Xem `Documentation/CAM_CAL_PIXEL_TO_BOARD.md`; khôngcấp lệnh/địa chỉPLC.

> **2026-10-15 REPRINT cập nhật:** Operator đã in lại và xác nhận ô chữ nhật6×7mm, Aspan84×56/B48×28; các tranh chấp kích thước bên dưới thuộc bản cũ. NEW B16 candidate RMS0,674548px nhưng K/d subset unstable (cùnggócA khửméo chênh tối đa17,734px so main). Operator xác nhận A đúngcaođộ; chưaH, chưaindependentcontrols/tolerance. Mapping INVALID, calibration_valid=false/machine_ready=false; không cấp gantry/PLC. Xem `Documentation/CAM_CAL_REPRINT_20261015.md` và artifacts `reprint/output-20261015-01/`. Cần thêm ảnhB nét nghiênghai trục/biên, xác nhận settingsB/A và>=6controls đođộc lập.

> **CAM-CAL-04 cập nhật 2026-10-14:** Geometry chưa xác minh: outerA≈92×67/B≈58×40mm không gồm viền, nhưng ô mới báo≈6×6,5mm đòi outer96×65/60×39mm. Không làm tròn thành6×7, không dùng giá trị thiết kế/candidate cũ cho PLC. Chưa refit; `calibration_valid=false`, `machine_ready=false`, mapping INVALID. Cần đo lại span nhiều ô, độ đồng đều/uncertainty trên đúng bản đã chụp. Xem `Documentation/CAM_CAL_04.md`; các kết quả phía dưới là lịch sử, chưa đủ cho PICK.

Ngày 2026-10-14 — **CAM-CAL-01 READY FOR REVIEW**. Tài liệu thiết kế; không phải lệnh triển khai Ladder, gán Device Map hoặc chạy máy.

**Mới nhất — CAM-CAL RECAPTURE: PROVISIONAL, KHÔNG ĐƯỢC DÙNG CHO PLC.** B9×5/A15×9 bản in riêng, operator xác nhận inner spans48×28/84×56mm vàcamera/lens/focus/ROI giữ nguyên.24 ảnhB có22detect,21 được giữ sauqualityreview;4 Ađủ135góc. ExistingCLI tạoKfx2376,014/fy2373,261/cx713,827/cy549,493,RMS1,800200px nhưng K/d chưa ổn định: khử méo cùngA corners chênh tới31,651px giữa subsets. Chưa tínhH/BOARD prediction do không đạt điều kiệnstable optics; chưacontrols/tolerance/registrationgantry. Không PLCaddresses hay runtimehandoff. Báo cáo `Documentation/CAM_CAL_RECAPTURE.md`, artifacts ignored `output-recapture-01/intrinsics-reviewed.json`. Các fit/checkpoint cũ giữ nguyên, gồm numericalprint10 trong `CAM_CAL_03_NUMERICAL_FIT.md`;28/28 focusedtestsPASS, source/tests không đổi.

CAM-CAL-03 lịch sử trước fit: **NEEDS MORE EVIDENCE**.21 BMP gốc gồm10 bảng in6×7mm và11 mẫu màn hình4×4mm đã được phân nhóm; không fit chunggeometry. Các ghi chú chưaK/d và quota15–25 của checkpoint này đã được quyết định compute hiện tại thay thế. Artifacts `output-cam-cal-03-followup-01/` và nhóm màn hình`intrinsics/screen_4mm/` vẫn giữ nguyên để review; không phải candidate hiện hành.

CAM-CAL-02 cập nhật: S-V0.3 đã commit riêng tại `705ecff`. Đã xử lý BMP gốc 1280×960, 135 góc (15×9), pitch người dùng xác nhận ngang 6/dọc 7 mm, expected span 84×56. CLI hiện hỗ trợ rectangular cells. Homography thô PROVISIONAL: fit RMS 0,111725 mm / max 0,822872 mm; chưa K/distortion và controls độc lập, calibration/prediction vẫn INVALID. Không dùng cho PICK. Góc 0 ở dưới-phải ảnh, +X trái/+Y lên; chưa đăng ký frame vật lý/gantry. Chi tiết/artifacts: `Documentation/CAM_CAL_02.md`. Các trạng thái CAM-CAL-01 bên dưới là lịch sử.

## Hiện trạng và ranh giới

- Camera Basler acA1300-30gm, lens 8 mm, 1280×960 theo người dùng; **camera cố định đầu băng tải**, không gắn trên gantry XYZ. Vỉ được nhìn ở camera rồi conveyor đưa tới PICK.
- Gantry XYZ servo/QD75MH4, CPU Q04UDEHCPU. Device Map **FROZEN** trong lúc viết lại Ladder. Product Sensor **DEFERRED**. Không giả định cảm biến này đã có tín hiệu sử dụng được.
- YOLO26n chỉ phát hiện lớp Blister. S-V0.3 REAL hoạt động theo người dùng; tối ưu preview tạm hoãn. HEAD `af36758` là S-V0.2; S-V0.3 vẫn 15 modified + 8 untracked lúc mở CAM-CAL-01. Chưa commit phase này.
- Công cụ mới `python -B -m vision.calibration` chỉ đọc ảnh đã lưu: intrinsics → plane → validate → predict. Kết quả **BOARD mm**, chưa MACHINE/GANTRY mm. 24 tests tổng hợp PASS, chưa có calibration thật hoặc dung sai gắp đã xác minh. Hướng dẫn: `Documentation/CAM_CAL_01.md`.
- `basler_yolo.py`, `best.pt`, SCADA và DB giữ nguyên. Không PLC read/write, HOME/JOG/GO ABS, conveyor, servo, vacuum hoặc flying pick. Python không có đường gửi lệnh máy mới.

## Các frame và phép chuyển cần đo

1. IMAGE_RAW `(u,v)` → khử méo K/d → IMAGE_UNDISTORTED → homography H → `p_B=(x_B,y_B)` trên BOARD ở vùng camera.
2. Chọn CONVEYOR frame C cố định trên máy, trục dọc băng tải và trục ngang được **đo và chốt hướng dấu**. Đo `R_CB,t_CB` để `p_C(t0)=R_CB·p_B+t_CB`. Board frame có thể xoay/đảo hướng so với chiều băng; không mặc định board +X là conveyor.
3. Đo điểm/vùng PICK trong C và biến đổi sang MACHINE sau HOME `R_MC,t_MC`. Offset camera→PICK nằm trong các phép đo này; không cộng khoảng cách camera→PICK thêm lần nữa sau khi đã chuyển về cùng frame.
4. TOOL/TCP: xác định dấu của `o_TCP` từ điểm tham chiếu trục tới đầu hút. Ví dụ khi định nghĩa `p_TCP=p_axis+o_TCP` thì `p_axis_target=p_pick−o_TCP`. Đây là định nghĩa toán học, **chưa có offset số hoặc hướng trục thật**. Z pick/approach, độ cao vỉ và hướng xoay chưa có trong kết quả calibration 2D.

Cần >=3 điểm không thẳng hàng cho phép đăng ký phẳng nhiều điểm có kiểm tra sai số, cộng controls độc lập. Mặt phẳng camera và PICK phải có quan hệ cao độ được đo; không coi HOME đã tự cung cấp quan hệ camera/gantry. Nếu vật thể lật/xoay/trượt ngang sau camera thì mô hình chỉ tịnh tiến conveyor không còn đủ.

## Observation timestamp và độ trễ Vision

Source `vision/basler_bridge.py` hiện đặt `observed_at` khi gọi bridge **sau inference/annotation**. `captured_at`, camera `frame_id`, `inference_ms` đang null; producer sequence/session chỉ nhận diện gói transport. Preview còn được resize/throttle. Không dùng thời điểm browser hiển thị hoặc `observed_at` hiện tại thay thời điểm phơi sáng.

Thiết kế sau này cần một quan sát bất biến gồm: pixel của original image, camera frame identity thật (nếu có), thời điểm ảnh thể hiện vị trí vật `t0`, nguồn clock/độ không chắc chắn, và encoder liên kết tại chính `t0`. Nên đo capture/exposure, inference complete, publication, receive, PLC accept riêng; không suy ra latency từ FPS. Khi mất frame không tái sử dụng kết quả cũ như quan sát mới.

Tài liệu [Basler Data Chunks](https://docs.baslerweb.com/data-chunks) phân biệt FrameStart/ExposureStart/ExposureEnd và khả năng theo dòng camera. [Basler Timestamp](https://docs.baslerweb.com/timestamp) mô tả clock/latch camera. Đây là hướng nghiên cứu: chưa xác nhận acA1300-30gm cụ thể có node nào, tick frequency, timestamp event nào hay hỗ trợ đồng bộ nào; không cấu hình SDK trong CAM-CAL-01. Latch clock hiện tại không tự là timestamp của frame trước.

Nếu dùng clock camera/PLC/PC khác nhau: cần đo ánh xạ offset/drift, clock epoch và uncertainty; timestamp wall-clock UTC chỉ để trao đổi/audit, monotonic dùng đo duration trong cùng process. Hardware latch/trigger liên kết frame–encoder là ưu tiên khi phần cứng hỗ trợ được xác minh. Phương án khác là encoder samples có timestamp và clock đồng bộ, nội suy quanh t0 trong khoảng dữ liệu đủ gần. Mất đồng bộ, encoder cũ hoặc không có bracket samples → target invalid; không điền encoder bằng 0.

Với samples `(t_a,s_a),(t_b,s_b)` và `t_a≤t0≤t_b`, nội suy có điều kiện:

```text
s0 ≈ s_a + (s_b−s_a)·(t0−t_a)/(t_b−t_a)
```

Chỉ dùng khi timestamp cùng miền, không reset/rollover chưa xử lý, sample gap và sai số gia tốc nằm trong budget. Đây là đề xuất, chưa có buffer/read encoder hoặc thuật toán nội suy chạy thật.

## Dịch chuyển từ camera tới PICK

Gọi `N(t)` là actual encoder count đã xử lý dấu/rollover; `k` là mm/count đã đo trên băng; `e_C` là vector đơn vị theo chiều chuyển động dương trong C:

```text
Δs = k · (N(t) − N(t0))
p_C(t) = R_CB · p_B(t0) + t_CB + e_C · Δs
p_M(t) = R_MC · p_C(t) + t_MC
```

Nếu nguồn đã trả mm actual, dùng `Δs=s(t)−s(t0)`, không scale thêm. Nguồn encoder motor/servo có thể chỉ biểu diễn quay motor; hộp số, đường kính puly, compliance và slip motor→belt→vỉ phải được đo. Actual feedback tốt hơn setpoint nhưng chưa tự chứng minh vị trí vỉ. Không lấy set speed, commanded position hoặc pulse command làm actual feedback. Nguyên lý sử dụng encoder cho conveyor được nêu trong [Cognex General 3D Sensor Acquisition](https://docs.cognex.com/vpro_0x091700/web/EN/help/html/1ae429e2-2cba-4874-9be7-90afb6eefbb4.htm); các thông số của sản phẩm đó không áp vào máy này.

Tại lúc kết quả Vision tới `t_receive`, displacement đã là `s(t_receive)−s(t0)`: phải bù toàn bộ quãng đi trong thời gian xử lý. Nếu đã dùng hiệu actual position này thì **không cộng thêm speed×latency**, tránh bù hai lần. Tốc độ thực ước lượng từ encoder có thể phục vụ dự báo thời gian đến, nhưng prediction tương lai cần motion profile/uncertainty; không dùng tốc độ đặt làm bằng chứng.

Nếu chọn `q=e_C·p_C` và PICK nằm ở `q_pick`, khoảng còn lại `d=q_pick−q(t)`. Khoảng camera→PICK không chỉ là khoảng cách từ tâm ảnh: phải tính vị trí vỉ thật trong camera. Pick window là vùng 2D kèm giới hạn thời gian/Z do PLC kiểm tra, không chỉ một số d. Không có khoảng cách hoặc window mặc định trong phase này.

Đợt thử đầu tiên đề xuất **một vỉ, conveyor dừng trước pick**, sau đó lấy actual position mới khi đã xác nhận đứng yên/settled và kiểm tra lại sai số. Không chỉ thấy lệnh STOP thì coi vỉ đã dừng. Thiết kế stopping distance, motion/vacuum/interlock thuộc PLC; đây chưa là quyền chạy thử máy. Flying pick chưa thiết kế hay triển khai.

## Sai số và giới hạn sử dụng

Ngân sách sai số dọc băng nên xét ít nhất:

```text
E_total_bound ≤ E_calibration + E_pick_feature + E_frame_registration
                + E_encoder_scale/quantization + |v_actual|·E_time
                + E_sampling/acceleration + E_slip + E_mechanics/TCP
```

Đây là tổng biên bảo thủ; chỉ dùng RSS khi có cơ sở các nguồn sai số độc lập và phân bố phù hợp. Không có số tolerance xác nhận. Đo tại nhiều vị trí, nhiều quãng chuyển và điều kiện tải; so sánh vị trí vỉ đo độc lập với encoder dự đoán để tách bias/scale/slip. Slip có thể tăng theo quãng đi; không thể suy ra từ motor feedback một mình.

Vô hiệu mục tiêu nếu mất ảnh/encoder/clock sync, sai setup/calibration/frame, quá tuổi, ra khỏi pick window, vượt uncertainty budget, có thêm vỉ/correlation mơ hồ, encoder reset hoặc thay đổi phiên máy. Đảo chiều cần policy rõ; thử ban đầu có thể invalidate để đánh giá lại. `target_expired` là do quá hạn/qua cửa sổ, không thay thế mọi lỗi invalid khác.

## Correlation một vỉ — chưa triển khai

Không tạo Product_ID cho mỗi frame YOLO. `producer_session_id+sequence` chỉ chống replay transport; không chứng minh cùng vỉ. Pipeline Product_ID ở Gateway simulation cũng không tự liên kết được với ảnh REAL.

Đề xuất sau này: một phiên thử do người vận hành/PLC xác nhận băng trống, đưa **đúng một vỉ**, tạo sự kiện chấp nhận một mục tiêu, rồi theo dõi cùng vỉ bằng vị trí dự đoán + vùng quan sát + tính liên tục. Nhiều frame chỉ cập nhật cùng track khi association đạt; detection thứ hai hoặc mất tính duy nhất → INVALID, không chọn “latest” hay tự tạo mục tiêu mới.

Chỉ khi cơ chế đó có bằng chứng thực và quy tắc lifecycle/reset/consumed rõ, phía sở hữu correlation mới cấp `pick_target_id` một lần. Không dùng nhận định “đang thử một vỉ” để mặc nhiên bật correlation. Trước khi có cơ chế thật: `pick_target_id=null`, `target_valid=false`, chỉ phân tích offline. Product Sensor vẫn DEFERRED; không vẽ handshake phụ thuộc cảm biến này như đã tồn tại.

## Logical handoff đề xuất cho AUTO PLC

Chưa API/schema runtime, không địa chỉ Mitsubishi. Dữ liệu có unit/frame/source/quality/version; server adapter tương lai chịu trách nhiệm encoding/scaling, không đặt device address trong frontend.

| Field | Nghĩa và điều kiện |
| --- | --- |
| `target_valid` | Boolean, mặc định false. Chỉ true khi REAL, calibration/frame registration, actual feedback/timing, correlation, uncertainty và freshness đều đủ; không phải quyền motion |
| `target_position_mm` | Nullable `{x,y,frame_id,position_timestamp}` trong frame đã thống nhất; không gửi BOARD mm như MACHINE mm. Z riêng/TBD, không điền 0 |
| `target_confidence` | Nullable 0..1; nếu lấy YOLO thì ghi meaning=`DETECTION_CONFIDENCE`; không coi là xác suất gắp thành công hay độ chính xác mm |
| `observation_timestamp` | Nullable thời điểm đo hình học t0, kèm timebase/event/uncertainty; hiện chưa có capture timestamp đã xác minh |
| `conveyor_position_at_observation` | Nullable actual mm hoặc count cùng unit/scale revision, direction, epoch/quality/timestamp; thiếu là null |
| `calibration_valid` | Validity calibration trong đúng vùng/plane/setup; cần thêm frame-registration validity trước AUTO |
| `pick_target_id` | Nullable; chỉ có khi correlation vật lý được triển khai/xác nhận, không Product_ID giả từ frame |
| `target_expired` | Boolean khi tuổi vượt deadline hoặc đã qua vùng cho phép; recompute tại bên nhận, replay không gia hạn |

Các metadata hỗ trợ cần chốt: contract version, calibration/setup/frame-registration revision, source REAL/SIMULATION/UNKNOWN, quality và invalid reasons, encoder epoch, target revision, generated_at, valid_until, uncertainty_mm, confidence_meaning. Chưa biết dùng null/UNKNOWN; không biến unknown thành 0/false và claim đo thực. `target_valid=false` là quyết định không cho dùng mục tiêu, không phải một giá trị cảm biến giả.

Ví dụ trạng thái hiện tại (không phải gói gửi PLC):

```json
{
  "target_valid": false,
  "target_position_mm": null,
  "target_confidence": null,
  "observation_timestamp": null,
  "conveyor_position_at_observation": null,
  "calibration_valid": false,
  "pick_target_id": null,
  "target_expired": false,
  "source": "UNKNOWN",
  "quality": "NOT_AVAILABLE",
  "invalid_reasons": ["NO_REAL_CALIBRATION", "NO_CORRELATED_TARGET", "NO_VERIFIED_ENCODER_CAPTURE_PAIR"]
}
```

`target_expired=false` ở trạng thái chưa có target không làm target hợp lệ. Khi đã có target, expiry và invalid có thể đồng thời true.

Handshake tương lai: publish target revision bất biến → PLC ACK accepted/rejected gắn đúng ID/revision → reserve/consume duy nhất → PLC feedback outcome/vacuum → đóng lifecycle. Re-send cùng ID/revision phải idempotent; target mới không ghi đè target PLC đã chấp nhận; restart không tự resume một vỉ cũ. TTL của gói preview không phải TTL target gắp. Chưa chọn transport, register, pulse/bit hoặc implements handshake.

PLC giữ toàn quyền kiểm tra HOME/ready, giới hạn hành trình/vùng PICK, trạng thái băng, interlock/safety, motion, vacuum và kết quả gắp. Vision valid hoặc Vision Done không có nghĩa pick complete. AI chỉ hỗ trợ phân tích; Python calibration không gửi lệnh PLC.

## Đầu vào còn thiếu và bước tiếp theo

1. Checkerboard: cols/rows góc trong, square-mm đo thật, độ phẳng/độ không chắc chắn; ảnh gốc đa pose/plane/controls và tolerance mm được chọn.
2. Camera: serial, readback kích thước/ROI/rotation/binning, focus/aperture, exposure và timestamp/frame identity/capability thực tế; không giả định node từ dòng camera khác.
3. Cơ khí: cao độ bảng/vỉ, orientation và gốc C/M sau HOME, camera→PICK transform/vùng, TCP/đầu hút, Z và yêu cầu góc vỉ.
4. Conveyor: actual encoder nguồn nào, units/direction/scaling, rollover/reset/epoch, sampling/timebase, measured slip và distance/stopping behavior. Không mở Device Map ở task này.
5. Correlation: quy trình xác nhận chỉ một vỉ, event nhận target, lifecycle/mất vỉ/thêm vỉ/restart, chủ sở hữu ID; sensor vẫn deferred.
6. Auto PLC: chốt logical contract và reject/expiry/ACK trước; chỉ gán địa chỉ và triển khai khi người dùng mở lại phạm vi đó. Không chạy máy từ handoff này.

Review calibration code/tài liệu trước commit. Sau đó người dùng thu ảnh và số đo để chạy **offline** theo CAM_CAL_01; calibration đạt chỉ mở bước thiết kế đo frame registration/tracking, chưa cho phép motion.

**CAM-CAL-01 READY FOR REVIEW**
