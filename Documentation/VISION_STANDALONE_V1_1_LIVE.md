# Vision Standalone V1.1 — Basler LIVE AI TEST

2026-10-17. **PENDING OPERATOR TEST**. Không mở camera hoặc PLC trong đợt audit/test này.

## Audit và sửa tối thiểu

HEAD kiểm tra thực tế vẫn `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, index trống; giữ toàn bộ thay đổi chưa commit. Đã đọc AGENTS/context/V1, launcher, GUI, live adapter, BaslerBridge, tracker và tests. Không cần service, camera owner hoặc tracker mới.

LIVE hiện có: explicit Start + xác nhận setup, serial22452240, từ chối camera bị chiếm qua `select_camera`; không force-open. Frame gốc Mono8 1280×960 chuyển BGR không resize, YOLO V0→P3 ROI→MultiObjectTracker như replay. Overlay bbox/confidence/ID/ROI/BOARD có guard, capture timestamp camera ticks, capture FPS tách inference FPS. Một worker/model/camera mỗi phiên, LatestImageOnly và một latest UI packet, GUI không chạy inference. Stop/Exit chờ inference và giải phóng source; Start lại chỉ khi thread cũ kết thúc. SIMPLE/FULL chỉ đổi view.

Phát hiện lỗi bằng regression test: Stop trong lúc `RetrieveResult` chờ frame có thể kết thúc bằng SDK timeout, bị báo ERROR dù operator đang hủy. Sửa trong `vision/standalone_session.py`:

- Chỉ SDK TimeoutException khi đã có Stop/Exit mới được coi là hủy chờ bình thường; finally vẫn StopGrabbing/Close.
- Timeout500ms khi không có Stop vẫn ERROR với thông báo kiểm tra camera/network/trigger. Disconnect/inference/cleanup errors vẫn giữ ERROR; không tự reconnect hoặc báo PASS.
- LIVE giữ STARTING đến khi frame đầu đã qua inference/ROI/tracker; sau đó mới RUNNING/STREAMING. Không dùng RUNNING để xác nhận camera khi mới đang mở nguồn.

Thêm5tests trong `tests/test_vision_standalone.py`: stop khi chờ timeout, timeout không Stop, stop giữa inference rồi restart hai phiên, disconnect/inference error qua toàn session, cleanup failure. Không sửa GUI/launcher/BaslerBridge/P1–P4/model/Backend/SCADA/calibration guards.

## Kết quả kiểm thử và evidence hiện có

- Baseline11Standalone tests PASS trước sửa. Regression mới tái hiện1error do Stop+timeout; log được giữ. Sau sửa **96 PASS / 0 FAIL / 0 SKIP**:16Standalone +16tracking +9P2/ROI +39calibration +8capture(mock) +8bridge.
- Stop/cleanup/restart PASS ở mức mocked SDK/session; Exit dùng cùng `session.stop()` và chờ thread. GUI replay Start/Stop/Exit đã kiểm chứng ở V1; **Stop/Exit/reacquisition trên camera thật vẫn chưa được nghiệm thu**. Không coi mocked frames là LIVE evidence.
- Log operator hiện có `sessions/run-20261017T043325454107Z/summary.json` ghi BASLER LIVE/STOPPED/**0frames**, frames.jsonl rỗng. Các phiên có frame đã tìm thấy đều REPLAY REAL. Không đủ bằng chứng camera thật streaming; không suy diễn nguyên nhân tại sao operator dừng phiên0frame.
- Không có screenshot LIVE mới. Ảnh GUI V1 là replay, không dùng để kết luận LIVE PASS.
- Backup source trước sửa, SHA ledger, before-fix/focused/bridge logs và verification nằm ở `.runtime/vision_standalone/v11-review-20261017T044029222097Z/`. Không ghi đè sessions hay artifact cũ.

## Một lệnh PowerShell mở ứng dụng

Đóng cửa sổ Standalone cũ bằng Exit để nạp source mới. Chạy nguyên khối dưới đây trong **Windows PowerShell**; khối tự chuyển tới project root, không phụ thuộc biến phiên trước:

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
}
```

Launcher không thay đổi so với V1 đã chạy kiểm chứng; mở IDLE, mặc định REPLAY REAL, không tự mở camera. Lượt V1.1 không tự bấm Start LIVE.

## Operator kiểm chứng LIVE

1. Giữ conveyor dừng; gantry XYZ/đầu hút ở trạng thái an toàn theo quy trình máy. Đặt vỉ tĩnh trên mặt đo trước khi thử; không đưa tay vào vùng cơ cấu đang chuyển động. Không cần chạy motor để kiểm tra LIVE.
2. Release/đóng kết nối camera trong Pylon Viewer và worker Basler khác. Không chạy hai ứng dụng muốn sở hữu camera cùng lúc. Không thay lens/focus/ROI/cao độ/setup P1 để làm test này.
3. Mở launcher; **đổi dropdown từ REPLAY REAL sang BASLER LIVE**. Vào **Setup / files**, kiểm tra serial22452240, setup `P1-A-20261016-132546`, model/H/manifest mặc định. Tích xác nhận LIVE: camera đã release và setup giữ nguyên. Manifest hiện là bản tham chiếu setup; LIVE vẫn cần bộ60BMP/CSV cũ còn nguyên để kiểm tra provenance.
4. Bấm **Start** một lần. Chờ load model và frame đầu; STARTING chưa phải STREAMING. Nếu ERROR, giữ nguyên log và dừng kiểm tra nguyên nhân; không tắt guard hoặc đổi setup để ép chạy. Khi có frame thật, nhãn nguồn phải **BASLER LIVE**, timestamp/frame index tăng; capture FPS có thể N/A ở frame đầu, sau đó mới đo được. Capture FPS không phải inference FPS hoặc tốc độ conveyor.
5. Quan sát vỉ tĩnh khoảng10–20giây: bbox/confidence/ID, ROI và BOARD chỉ khi được phép. Chuyển SIMPLE/FULL rồi kiểm tra track không reset vì đổi view. Vỉ ngoài ROI vẫn có thể được nhận diện nhưng BOARD trên track bị khóa; quality luôn NOT_EVALUATED, calibration PROVISIONAL, validity flags false, PLC LIVE khóa.
6. Bấm **Stop**, đợi STOPPED rồi **Start** lại. Mỗi Start là session mới nên ID có thể bắt đầu lại T00001; đó không phải lỗi hay Product_ID. Tiếp theo **Exit khi đang LIVE**, đợi cửa sổ đóng. Có thể mở Pylon Viewer chỉ để xác nhận camera đã được nhả, rồi release Viewer trước lần Start tiếp theo. Nếu thiếu frame/ngắt camera tự nhiên, kỳ vọng ERROR/cleanup, không tự reconnect; chưa cần chủ động rút dây để nghiệm thu lần đầu.
7. Chụp screenshot nguồn BASLER LIVE với timestamp/ROI/track/status. Sau Stop/Exit, cung cấp thư mục mới nhất `.runtime/vision_standalone/sessions/run-.../` gồm `frames.jsonl` và `summary.json`, kèm ghi nhận Start/Stop/Exit/reopen Viewer. Không sửa `live_hardware_verified=false` trong JSON bằng tay: đây là cờ chưa được nghiệm thu; dữ liệu và thao tác thật phải được review trước.

Không yêu cầu chuyển động ở bài test đầu tiên. Chỉ thử vỉ chuyển động sau khi operator xác nhận điều kiện an toàn; không đưa tay vào máy đang chuyển động. Static LIVE không chứng minh moving conveyor/flying pick.

## Giới hạn còn lại

Chưa nghiệm thu phần cứng/throughput/reconnect/long-duration. LatestImageOnly có thể bỏ frame giữa hai lần inference; `skipped_blocks` trong JSON ghi nhận khoảng cách BlockID, không tự coi là network packet loss. Tracker giữ frame IDs theo session và history tăng trên disk; không cam kết tổng RAM/disk không tăng vô hạn. Stop chờ inference đang chạy, không có hard real-time deadline. Camera thay cấu hình so reference bị từ chối, tool không tự sửa node. BOARD không phải MACHINE/TCP; ROI PASS không phải quality OK. Không Web transport, encoder Axis4, PLC LIVE, motion, commit/tag/push.

**VISION STANDALONE V1.1 BASLER LIVE — PENDING OPERATOR TEST.**
