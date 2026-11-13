# P4 — Offline multi-object tracking

Ngày 2026-10-16. **OFFLINE IMPLEMENTATION / SIMULATED VERIFICATION PASS. P4 REAL TRACKING PENDING DATA.**

**Kết quả mới nhất:** đã replay60BMP thật `capture-20261016T103044647005Z`: **P4 REAL TRACKING PASS cho một vỉ chuyển động trong FOV**, một ID ổn định, displacement410.738px/1.855941s. ROI PASS14/REJECT46, flagsfalse giữ nguyên.72testsPASS, source không sửa. Xem `Documentation/VISION_P4_REAL_VERIFICATION.md`; các trạng thái PENDING bên dưới là lịch sử trước khi operator cung cấp chuỗi này. Multi-object/lost/full-exit/expiry/encoder vẫn chưa kiểm chứng bằng ảnh thật.

**Cập nhật capture:** dùng lệnh `vision.capture_sequence` ở phần cuối tài liệu. Ví dụ SDK trong phần operator bên dưới được giữ làm lịch sử, đã được chuyển thành module có unit tests; không cần tự chép ví dụ thành script nữa.

## Evidence và phạm vi

- HEAD kiểm tra: `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`. Bảo toàn calibration/P1–P3 chưa commit; không sửa H/K/d, model, worker, Backend, SCADA, PLC hoặc GUI.
- Đã đọc AGENTS, context, P3 report, source calibration/predict, P2/P3 map_result, BaslerBridge, PLCInterface và đặc tả V3. Không tìm thấy file lộ trình `LO_TRINH_VISION_4_4_2_DEN_4_4_8_BLISTER_AI.md` trong repo; thực hiện scope P4 theo yêu cầu hiện tại, không tự tuyên bố đạt toàn bộ lộ trình.
- Trong repo và `.runtime` không tìm thấy video/manifest temporal thật; thư mục operator `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer` có một BMP vỉ đã xác nhận `Image__2026-10-16__15-25-22.bmp` cùng các ảnh bảng. Dataset checkerboard nhiều tư thế không phải chuỗi tracking vỉ. Không nhân bản BMP P2 để gọi là real tracking.
- `core/product_tracking.py` quản lý vòng đời nghiệp vụ theo Product_ID, không phải association thị giác. Không dùng nó để tạo Product_ID từ frame hoặc track.
- `BaslerBridge` có `captured_at=None`, `frame_id=None`, `observed_at` sau inference; không dùng observed_at làm capture timestamp. `gateway/plc/interface.py` chưa có encoder-at-capture; `CONVEYOR_POSITION` trong device map còn TBD. Chỉ đọc file source, không kết nối PLC/camera.

## Code và contract dùng lại

- Mới `vision/tracking.py`: `MultiObjectTracker.update(detections, frame_id=..., timestamp_s=..., time_source=..., clock_id=..., image_size_px=..., setup_id=..., calibration_id=...)`. Đầu vào detection đã chuẩn hóa bằng P3 `map_result`; một tracker cho một session/setup/calibration/clock, do một owner gọi tuần tự.
- Mới `vision/tracking_offline.py`: orchestration saved BMP hoặc fixture giả lập; một YOLO instance khi replay BMP. Dùng lại nguyên `map_result` → `BaslerBridge` → `calibration.predict`/ROI. Không camera owner thứ hai, không engine/model/ROI mới. Pixel lấy từ `result.boxes.xyxy` của ảnh gốc, không scale thêm lần hai; map_result xác minh `orig_shape` và đúng nội dung frame.
- Mới `tests/test_vision_tracking.py`: tests có nhãn SIMULATED; nhánh replay file được kiểm tra với BMP sinh trong thư mục tạm và mock YOLO, không được tính là thực nghiệm Basler.
- Snapshot `visual-tracking/v1` tách `detections`, `active_tracks`, `expired_tracks`. Track ID chỉ unique trong `session_id`. Trạng thái TENTATIVE/CONFIRMED/LOST/EXPIRED; detection mơ hồ có track_id=null. Export history JSON/CSV và PNG từng frame, không GUI/service/database.
- `confirmed_tracks_total` đếm mỗi track một lần sau đủ confirmation, kể cả track ROI REJECT; **không phải bộ đếm sản phẩm đạt, số lượng thực tế hoặc thông lượng conveyor**. Track ra khỏi FOV rồi quay lại sau expiry sẽ có ID mới. Product_ID luôn null.
- Track có BOARD chỉ khi đang được quan sát, center/full bbox đều trong calibration ROI và không chạm biên ảnh. P3 vẫn có thể giữ tọa độ tâm rejected để diagnostic trong raw detection; track ROI REJECT xuất BOARD=null. LOST/EXPIRED cũng null, không biến vị trí cũ/ngoại suy thành measured position.
- BOARD là phép chiếu tâm bbox lên reference plane, PROVISIONAL. Không PICK/TCP, không MACHINE. `calibration_valid=false`, `machine_ready=false`, `pick_position=null`, `quality_status=NOT_EVALUATED`; encoder và conveyor speed=null. P1 physical diagnostic RMS0.640585/max0.886487mm không phải tolerance đã duyệt.155mm là lens→mặt đo, không chứng minh calibration chính xác.

## Association và giới hạn

Mặc định chẩn đoán: gate100px, chênh ưu tiên8px, width/height ratio0.5..2, confirm2 detection liên tiếp, expiry khi thời gian từ quan sát cuối **>0.6s**. `--gate-px`/`--expiry-s` có thể đổi có chủ đích; toàn bộ config được lưu JSON. Đây không phải tốc độ/khoảng cách cơ khí thực đo.

1. Dự đoán tâm bằng vận tốc pixel từ hai observation cuối, chỉ dùng cho association; chưa có vận tốc thì dùng tâm cũ.
2. Gating theo khoảng cách tâm dự đoán và tỷ lệ kích thước bbox. Chỉ ghép nearest hai chiều, một detection↔một track; phải hơn candidate thứ hai ít nhất8px ở cả hai chiều.
3. Hai detection có tâm gần hơn8px được coi không đủ tách identity. Candidate mơ hồ giữ unassigned, track LOST; không ép ghép hoặc sinh thêm ID cạnh track còn candidate.
4. Mất detection ngắn giữ ID tới expiry; expiry chỉ được đánh giá khi update frame kế tiếp (kể cả frame không có detection). Không có timer/hardware task nền.

Không appearance/ReID, không vượt che khuất hoàn toàn/crossing không phân biệt được, không bảo đảm identity khi bước dịch vượt gate, bbox đổi lớn hoặc mất quá expiry. Với vỉ giống nhau, motion đột ngột/dừng/đảo chiều có thể tạo track mới hoặc ghép sai dù qua gate. Không bảo đảm chống đếm trùng vật thể sau re-entry. Cần chuỗi thật và gán ID tham chiếu bằng mắt để đo ID switch/fragmentation/count error, rồi chọn gate/expiry theo frame interval và chuyển động quan sát; không dùng tốc độ đặt làm feedback. Runner giữ history trong RAM cho clip ngắn; chưa nghiệm thu long-running memory/latency/throughput. FOV/ROI hiện tại và vỉ63×45mm có thể giới hạn số vỉ nằm toàn bộ trong ROI cùng lúc; bbox nhỏ trong demo không đại diện kích thước vỉ thật.

## Timestamp

- Chấp nhận `CAPTURE_TIME` (seconds trên clock camera đã khai báo) hoặc `SIMULATED_TIME`. Missing/NaN/Inf/negative/non-increasing timestamp, frame ID trùng hoặc đổi clock/setup/calibration/size giữa session đều bị từ chối trước mutation.
- Real manifest cần xác nhận cùng setup và đúng một chuỗi temporal; phải ghi nguồn/đơn vị clock. Không suy thời gian từ mtime, thời gian inference hoặc tên file. `timestamp_s` có thể tương đối từ frame đầu nếu cùng clock; không tự đồng nhất clock camera với PLC/UTC.
- Nếu chỉ có frame-index/FPS giả lập, ghi `SIMULATED_TIME`; capture_timestamp_s=null. Ảnh thật với thời gian giả lập chỉ kiểm tra association, không chứng minh temporal accuracy hoặc vận tốc băng tải thật.

## Lệnh đã chạy kiểm chứng

PowerShell; tự chuyển đúng thư mục, không phụ thuộc biến cũ. Chạy lại tạo thư mục mới, không đè P1–P3. **SIMULATED detections/time, không chạy YOLO hoặc camera trong chế độ này.**

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m vision.tracking_offline --simulate --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id P1-A-20261016-132546 --output-root 'D:\Blister_AI_System\.runtime\p4_tracking\demo'
}
```

Output đã kiểm tra: `.runtime/p4_tracking/demo/run-20261016T094741017617Z/`:

- `frame-0000.png` … `frame-0035.png`:36 overlay1280×960. Xem `frame-0011.png` sau mất detection hai frame.
- `track-history.json`: detection↔track, frame/time, states, input SHA256, output SHA256, guards/provenance/config.
- `track-history.csv`: từng track theo thời gian, state/ROI/pixel/BOARD provisional. Trống nghĩa unavailable, không điền0.
- Ba ID T00001…T00003, confirmed total3 (gồm một track ngoài ROI); T00001 LOST ởframe9/10, nối lại frame11 không đếm thêm; cuối clip cả ba EXPIRED đúng một lần.36frames có3 TENTATIVE,45 CONFIRMED,18 LOST,3 EXPIRED records. Đây là kết quả synthetic, không phải thông lượng/vận tốc/độ chính xác trên conveyor.

Tests:16 tracking +9 P2/ROI +39 calibration +8 bridge = **72 PASS /0 FAIL /0 SKIP**. Test đầu phát hiện fixture Ultralytics dùng numpy trong khi bridge yêu cầu tensor `.cpu()`; đã sửa fixture/nhánh simulate sang tensor giống output YOLO, không sửa bridge/P1–P3. Logs `.runtime/p4_tracking/*tests.txt`, giữ cả initial failure riêng. Test runner saved-BMP dùng mock ghi source nhánh REAL_SAVED_IMAGES trong temporary output đã xóa; provenance ghi SYNTHETIC TEST FIXTURE, không tính là dữ liệu thật.

Lệnh suite từ root: Python Vision `-X utf8 -B -m unittest discover -s tests -p 'test_vision_tracking.py' -v`; tương tự `test_offline_board_demo.py`, `test_camera_calibration*.py`. Bridge dùng `D:\Blister_AI_System\venv\Scripts\python.exe` với pattern `test_vision_bridge.py`. Không test database/hardware.

## Operator: thu20–60 frame thật, không chạy motor

Giữ camera/lens/focus/ROI1280×960 và cao độ reference setup. Chỉ một chương trình giữ camera; operator chủ động đóng/release camera ở Viewer/worker trước khi dùng cách SDK bên dưới. Trên bàn/băng tải đã dừng an toàn, di chuyển bằng tay một rồi hai vỉ qua FOV, có đoạn gần nhau, mất detection ngắn và ra biên. Không đưa tay vào cơ cấu đang hoạt động. Không thay camera/FOV để cố chứa nhiều vỉ rồi dùng lại H cũ.

Cách Viewer nếu chỉ cần ảnh: Window → Recording Settings → Sequence of still images/BMP, Record every1frame, Stop after40frames, thư mục mới; operator bấm Record. Kiểm tra recorded/dropped frames. Viewer có ghi chuỗi ảnh nhưng chưa có bằng chứng phiên cài đặt này xuất capture timestamp từng frame; **không coi giờ trong tên file là exposure time**. Nguồn: [Basler Recording](https://docs.baslerweb.com/recording).

Để lấy ảnh **kèm timestamp camera**, đoạn Python tham khảo dưới đây dành cho **operator tự chạy sau review**, chưa chạy trên camera trong task này. Dùng Python Vision đã nêu, lưu đoạn vào file tạm do operator chọn rồi RUN. Nó chỉ thu40frame, không import PLC/YOLO, không đặt tốc độ motor; đọc tick frequency thực, không hard-code. Nếu timeout/không hỗ trợ timestamp/kích thước sai thì dừng và giữ lỗi để xem, không tự đổi trigger hoặc bịa timestamp. Có thể thu lại folder mới sau khi operator xác minh cấu hình camera. Chưa được hardware-test trên acA1300-30gm này.

```python
from pathlib import Path
from datetime import datetime, timezone
import json
import cv2
from pypylon import pylon

root = Path(r'D:\Blister_AI_System')
cal = json.loads((root / '.runtime/camera_calibration/reprint/P1-A-20261016-132546/board-plane.json').read_text())
serial = input('Serial Basler tren nhan camera: ').strip()
if input('Da xac nhan cung setup P1,1280x960,focus/ROI/cao do? Nhap YES: ') != 'YES':
    raise SystemExit('Chua xac nhan setup')
factory = pylon.TlFactory.GetInstance()
devices = [d for d in factory.EnumerateDevices() if d.GetSerialNumber() == serial]
if len(devices) != 1:
    raise RuntimeError('Khong tim thay dung mot camera co serial da nhap')
out = root / '.runtime/p4_tracking/input' / datetime.now(timezone.utc).strftime('capture-%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True, exist_ok=False)
camera = pylon.InstantCamera(factory.CreateDevice(devices[0]))
rows, images = [], []
try:
    camera.Open()
    hz = int(camera.GevTimestampTickFrequency.GetValue())
    if hz <= 0 or camera.Width.GetValue() != 1280 or camera.Height.GetValue() != 960:
        raise RuntimeError('Tick frequency/size khong phu hop; khong tu sua camera')
    input('San sang di chuyen vi bang tay tren vung an toan; Enter de thu40frame: ')
    camera.StartGrabbingMax(40, pylon.GrabStrategy_OneByOne)
    previous = None
    while camera.IsGrabbing():
        grab = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
        try:
            if not grab.GrabSucceeded():
                raise RuntimeError(grab.ErrorDescription)
            ticks = int(grab.GetTimeStamp())
            if ticks <= 0 or (previous is not None and ticks <= previous):
                raise RuntimeError('Capture timestamp missing/nonmonotonic')
            image = grab.Array.copy()
            if image.shape != (960, 1280) or str(image.dtype) != 'uint8':
                raise RuntimeError('Can anh Mono8 goc1280x960; khong resize/chuyen bit ngam')
            i = len(rows)
            rows.append(dict(frame_id=str(i), path=f'{i:04d}.bmp', raw_camera_ticks=ticks,
                             camera_block_id=int(grab.GetBlockID())))
            images.append(image)
            previous = ticks
        finally:
            grab.Release()
finally:
    if camera.IsGrabbing():
        camera.StopGrabbing()
    camera.Close()
if len(rows) != 40:
    raise RuntimeError('Chua du40frame; khong tao manifest thanh cong')
for row, image in zip(rows, images):
    ok, encoded = cv2.imencode('.bmp', image)
    if not ok:
        raise RuntimeError('Loi luu BMP')
    (out / row['path']).write_bytes(encoded.tobytes())
    row['timestamp_s'] = (row['raw_camera_ticks'] - rows[0]['raw_camera_ticks']) / hz
manifest = dict(setup_id=cal['setup_id'], calibration_id=cal['calibration_id'], image_size_px=[1280,960],
                setup_operator_confirmed=True, sequence_operator_confirmed=True, timestamp_unit='seconds',
                time_source='CAPTURE_TIME', clock_id=f'Basler-{serial}-{out.name}', tick_frequency_hz=hz,
                time_description='GetTimeStamp exposure-start ticks, relative to first frame; not PLC/UTC', frames=rows)
with (out / 'sequence.json').open('x', encoding='utf-8') as stream:
    json.dump(manifest, stream, indent=2)
print(out)
```

API tham khảo: [Basler grab timestamp](https://docs.baslerweb.com/pylonapi/cpp/class_pylon_1_1_c_basler_universal_grab_result_data) mô tả tick tại exposure start,0 khi không hỗ trợ; [Basler timestamp](https://docs.baslerweb.com/timestamp) yêu cầu xác định tick frequency theo camera; [pypylon acquisition sample](https://github.com/basler/pypylon/blob/master/samples/pylon/grab/grab.py). Không lấy timestamp latch đọc sau ảnh làm timestamp của ảnh.

Gửi nguyên folder gồm BMP và `sequence.json`; bổ sung ghi chú đoạn nào1/2vỉ, đoạn che khuất, các frame có drop và serial/exposure/ROI offsets. BlockID giúp rà soát drop/rollover, không phải Product_ID. Nếu chỉ có Viewer BMP không metadata, giữ capture timestamp UNKNOWN và chỉ replay bằng SIMULATED_TIME sau khi khai báo FPS giả lập rõ ràng.

Nhánh replay đã có: thay `--simulate` bằng `--manifest '<duong dan sequence.json that>' --model 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\best.pt'` trong lệnh trên. Giữ các tham số H/setup/output-root. Chưa có lệnh replay dataset Basler thực nào được chạy trong P4; không gọi mock replay là real PASS. Hai frame là minimum kiểm tra parser,20–60frame mới là dữ liệu operator cần cung cấp cho đánh giá thực tế.

## Encoder Axis4 và điều kiện tích hợp sau

Còn thiếu: nguồn position thực (motor encoder/belt encoder), địa chỉ/kiểu/word order đã duyệt, signed width/rollover/reset semantics, xung/mm và tỷ số truyền đo thực, chiều tăng so BOARD, gốc/reset, timestamp/sample interval/latency/jitter, đồng bộ clock capture↔PLC, encoder position tại exposure, trượt băng tải, reverse/stop behavior, camera→PICK/BOARD→MACHINE/TCP/limits và tolerance. Chưa có encoder trace thật, không tạo trace giả hoặc dùng speed setpoint như position. Read-only hardware integration cần duyệt riêng; P4 này chưa đọc/ghi PLC.

## Standalone / Web SCADA sau này

Một owner Vision sẽ đưa kết quả P3 vào cùng `MultiObjectTracker.update` và publish snapshot `visual-tracking/v1` cho cả SIMPLE/FULL và Web; launcher `.py` chỉ gọi module, không load model/camera thứ hai. Chưa tích hợp publisher/schema Backend ở lượt này. Trước GUI cần duyệt contract/transport/owner, xác minh tracking clip thật và clock, quyết định dữ liệu UNKNOWN/NOT_EVALUATED hiển thị thế nào, chính sách lỗi/restart/lost tracks và kiểm tra vận hành dài hạn. PLC LIVE/machine coordinates/quality4class vẫn là các gate riêng, không tự mở bằng ROI hoặc tracking PASS.

**P4 REAL TRACKING PENDING DATA. STOP BEFORE COMMIT.**

## P4 REAL — công cụ RECORD đã chuẩn bị, chờ operator (2026-10-16)

Audit thực tế: `D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\capture_basler_dataset.py` chỉ lưu PNG khi SPACE, LatestImageOnly, không timestamp từng ảnh. Worker `basler_yolo.py` cũng không ghi chuỗi BMP/timestamp. Giữ nguyên cả hai; không import/chạy chúng để kiểm tra. Chưa có `sequence.json` thật trong `.runtime` và thư mục Pylon_Viewer vẫn chỉ có một BMP vỉ P2 đã xác nhận.

Phần bổ sung tối thiểu: `vision/capture_sequence.py` chuyển ví dụ capture P4 thành CLI hữu hạn40–60frame. Không GUI/model/PLC/service; recorder chỉ sở hữu camera trong lần operator chủ động chạy, không chạy đồng thời worker/Viewer. Module import/--help không import SDK hoặc enumerate camera. Kiểm tra serial chính xác và `IsDeviceAccessible(...Control)` trước khi tạo/mở; không force-open/retry nếu camera bận. Nếu có race giữa check và Open, SDK Open phải thành công mới được thu. API ownership tham khảo [Basler IDeviceFactory](https://docs.baslerweb.com/pylonapi/cpp/struct_pylon_1_1_i_device_factory).

Recorder gỡ default acquisition configurator trước Open để không tự đổi trigger/cấu hình đã lưu. Chỉ đọc và lưu Width/Height/OffsetX/Y/PixelFormat/AcquisitionMode/TriggerSelector/TriggerMode/exposure/gain; feature không đọc được=null. Yêu cầu Mono8,1280×960,Continuous; không resize/chuyển bit hoặc tự sửa setup. Nếu trigger đang bật mà không có trigger thì timeout, đóng camera và báo lỗi; operator kiểm tra cấu hình, không tự phát trigger/khởi động conveyor. Focus/cao độ/offset đúng setup vẫn cần xác nhận vật lý của operator.

### Một lệnh PowerShell để operator RECORD

Đã chạy `--help` và unit tests, **chưa chạy lệnh RECORD dưới đây với hardware**. Không tuyên bố60BMP đã tồn tại.

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m vision.capture_sequence --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id P1-A-20261016-132546 --count 60 --output-root 'D:\Blister_AI_System\.runtime\p4_tracking\input'
}
```

1. Operator đóng/release camera ở Pylon Viewer và dừng worker/capture khác đang giữ camera. Không cần sửa hoặc khởi động Backend/PLC.
2. Giữ camera/focus/lens/ROI/cao độ như P1; chuẩn bị vỉ và vùng thao tác khi cơ cấu đã dừng an toàn. Không di chuyển camera để chứa thêm vỉ rồi dùng H cũ.
3. Chạy lệnh, nhập serial thật trên nhãn camera. Nhập `YES` khi đã release camera và xác nhận setup; đây là thao tác phần cứng do operator chủ động thực hiện.
4. Chương trình mở camera và chờ **Enter** để thu60frame. Di chuyển vỉ bằng tay qua FOV trên mặt phẳng chuẩn, có đoạn rời FOV; thử hai vỉ nếu diện tích quan sát cho phép. Chuỗi ngắn ở camera FPS hiện tại, không tự giảm FPS/exposure. Có thể chạy lại lệnh để thu chuỗi mới.
5. Tự dừng sau60frame, release grab, StopGrabbing nếu cần, Close camera rồi mới ghi BMP. **Ctrl+C một lần** hủy sớm và đi qua cleanup; chờ chương trình ghi phần đã thu/hiển thị kết quả, không đóng cưỡng bức cửa sổ. Nút này không phải lệnh dừng motor (recorder không điều khiển motor).

Mỗi lần thư mục mới `.runtime/p4_tracking/input/capture-<UTC>/`, không overwrite:

- `0000.bmp`…`0059.bmp`, nguyên Mono8 1280×960; sau ghi đọc lại so pixel với frame, lưu SHA256.
- `sequence.json` chỉ khi thu đủ, timestamp hợp lệ và không có lỗi. Có setup/calibration ID+hash, camera serial/settings, filename/frame_index, camera raw ticks, tick frequency, capture timestamp seconds từ camera, clock ID, host arrival monotonic_ns sau RetrieveResult, BlockID/hash từng ảnh.
- `timestamps.csv` là bảng timestamps/frame/path/hash. Nguồn/đơn vị clock và setup được ghi ở manifest cùng thư mục.
- Nếu Ctrl+C/timeout/timestamp sai/BlockID gap/reset/rollover: giữ phần đã thu và `capture-incomplete.json`, **không tạo sequence.json thành công**. Báo lỗi riêng; không tự bỏ frame, sửa timestamp hoặc ép đủ count.
- Timestamp dùng `(camera_ticks-first_camera_ticks)/tick_frequency_thực_đọc`; không dùng index/FPS/inference time. Host timestamp là thời điểm nhận frame, không phải exposure; lưu bổ sung nhưng **không tự fallback** nếu timestamp phần cứng không hỗ trợ. BlockID không khả dụng=null/continuity UNKNOWN; chưa chứng minh không drop. Chuỗi COMPLETE chỉ nghĩa thu xong, không phải tracking/calibration PASS.

Gửi đường dẫn folder `capture-...` được in cuối lệnh cùng ghi chú một/hai vỉ, hướng dịch chuyển nhìn thấy và đoạn rời FOV. Khi có dữ liệu thật sẽ kiểm tra ảnh/timestamps/hash/continuity trước khi chạy runner P4 hiện hữu. Chưa có overlay/JSON/CSV **tracking thật** mới; chưa đo ID switch, multi-object, expiry, ROI reject hoặc letterbox trên temporal data thật. P4 REAL TRACKING **PENDING DATA**.

Kiểm thử lượt này:8 capture mocks +16 tracking regression = **24 PASS /0 FAIL /0 SKIP**, CLI --help PASS. Tất cả capture tests dùng camera mock và file temporary, không phải chuỗi Basler thật; không chạy lại demo simulation. Các nhánh Ctrl+C/timeout của mock đã sửa mô hình IsGrabbing để phản ánh acquisition còn chạy khi exception xảy ra. 72/72 là checkpoint P4 trước, không tính thành số tests chạy mới. Logs `.runtime/p4_capture_review/`; source tracker/runner/P1–P3 giữ nguyên. Không mở camera/PLC, không GUI/encoder/model/Backend/SCADA changes, không commit/tag/push.
