# Standalone V1.2 — audit LIVE, Reset ID và handoff

2026-10-17. RESET ID RUNNABLE; V1.2 hardware/static-60s **PENDING OPERATOR TEST**. HEAD kiểm tra 705ecff, không commit. Source calibration/YOLO/Backend/Web/device map và artifact P1–P4 giữ nguyên; tracker chỉ thêm diagnostics, không thay gate/expiry.

## Bằng chứng LIVE

Operator xác nhận **đưa vỉ ra/vào nhiều lần**, không phải một vỉ đứng yên liên tục trong phiên New=54. Các thống kê dưới đây tính từ JSONL thật; replay detection đã lưu bằng tracker cho cùng active/expired/detections/count trước và sau thay đổi, không inference hay mở camera mới.

| Session (trong `.runtime/vision_standalone/sessions/`) | Kết quả |
|---|---|
| run-20261017T045619939364Z | 1790 frames /147.814657 s; New54/Lost77/Expired53. 282 frame không detection, 51 frame có2 và2 frame có3 detection. 77 lần chuyển sang LOST:60 không qua distance/size gate,13 không detection,4 association ambiguous. Đây là nguyên nhân **thuật toán** từ log, không chứng minh nguyên nhân quang học hay lỗi ID. |
| run-20261017T045850695436Z |108 frames /9.499899 s;1 detection/frame,1track,0lost/expired. Center range X0.740845/Y0.255280px; confidence0.928335–0.929526. Bằng chứng ổn định ngắn, chưa đủ60s. |
| run-20261017T051701430448Z | Snapshot riêng7532frames,676.726266s,37new/36expired,6749frame không detection. Chưa summary lúc audit; không tuyên bố clean Stop/Exit của phiên này. Không can thiệp phiên đang chạy. |

Timestamp camera/rawticks đơn điệu. Phiên54track: dt median94.37ms/max2.454s, processed update12.10FPS; camera31.79FPS và screenshot inference17.81FPS đo khác công đoạn. 2910 skipped BlockIDs phù hợp cơ chế LatestImageOnly/không xử lý mọi frame; **không đủ chứng minh mất gói mạng**. Gap>expiry có thể hết track dù trung bình FPS tốt; chưa có evidence để tăng timeout/gate. Không có raw BMP của mọi LIVE frame để kết luận detection nào đúng/sai bằng mắt.

Giữ distance gate100px, size ratio2, ambiguity margin8px, expiry0.6s, confirm_hits2. ROI REJECT vẫn associate bằng pixel; track BOARD=null. GUI có một latest packet, worker độc lập, không backlog vô hạn; SIMPLE/FULL không tạo/reset worker. Confidence/missing/movement/partial bbox có thể ảnh hưởng association, nhưng chưa xác minh nguyên nhân vật lý của từng lần mất.

## Thay đổi tối thiểu

- `vision/tracking.py`: chỉ thêm association_diagnostics (no detection, gate/ambiguity, expired, predicted distance/ratio/age); không sửa matching.
- `vision/standalone_session.py`: lifecycle lock Start/Stop/Reset, UUID vision_session_id/tracking_generation, reset event lưu trước khi xóa trạng thái; host acquisition age và processing UTC cho audit. Không quy đổi camera clock sang UTC.
- `vision/standalone.py`: nút RESET TRACK ID chung SIMPLE/FULL; chỉ cho phép IDLE/STOPPED/COMPLETED và worker đã kết thúc; lỗi cleanup/ERROR phải xử lý trước. Xóa packet/table/counters/preview; Setup/files giữ nguyên.
- Hai file test hiện có thêm5tests: reset nhiều track/stopped/restart/generation/history/guard, active-reset rejection/write failure, view switching và diagnostics.

Stop hoàn tất thì worker-local tracker không còn chạy. Reset xóa output hiện tại trong bộ nhớ, tạo pending generation; Start tạo tracker rỗng thật, không chỉ đổi chữ. Nếu vỉ cũ còn trong FOV, nó được nhận lại thành T00001; đây không phải sản phẩm mới đã xác minh. Định danh ngoài phiên phải kèm generation/vision_session_id. Events lưu `.runtime/vision_standalone/resets/reset-<UUID>.json`, histories cũ giữ nguyên trong sessions; không reset hardware/camera bởi nút Reset.

## Kiểm chứng và ảnh GUI

**101 PASS /0 FAIL /0 SKIP**: Standalone20, tracker17, P2/ROI9, calibration39, capture8, bridge8. Hardware mocks; không mở Basler/PLC trong task. Replay1790+108+7532logged frames khớp các field lịch sử sau thêm diagnostics.

Evidence folder: `.runtime/vision_standalone/v12-review-20261017T092310905932Z/`.

- `focused-tests.txt`, `bridge-tests.txt`, `live-analysis.json`, `live-analysis-after.json`.
- `reset-gui-verification.json`: nút trên Tk thật, dùng **SYNTHETIC fixtures / MOCK inference**, pypylon/network bị chặn. Không coi screenshot là LIVE hay quality evidence.
- `reset-before-full.png`:3track/New0003; `reset-after-full.png`:table rỗng/New0000; `reset-after-simple.png`:cùng trạng thái; `reset-restart-full.png`:T00001–3 với generation mới. Hash history trước reset không đổi.
- `before-sha256.json`/`verification.json`: backup, protected hashes, incremental changes, Git checks. Snapshot session đang chạy giữ riêng, không ghi lại original.

## Một lệnh PowerShell và thử operator

Mở **Windows PowerShell**, lệnh tự đổi về project root. Nếu cửa sổ cũ còn mở, operator Stop → chờ STOPPED → Exit trước để nạp code mới và không tạo camera owner thứ hai.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

Launcher/import và GUI đã được kiểm tra bằng tests/demo trên; không chạy thêm launcher production tranh owner với phiên operator. Lệnh này mở IDLE, không tự mở camera. Hardware cần operator bấm:

1. Máy/cơ cấu ở trạng thái an toàn, camera không bị Pylon Viewer/worker khác giữ. Chọn BASLER LIVE; xác nhận cùng setup/focus/plane/ROI trong Setup/files rồi Start. Không tự chạy motor, không đưa tay vào cơ cấu đang chuyển động.
2. Để một vỉ tĩnh trong FOV **60 giây liên tục**, không đưa ra/vào/che. Chụp màn hình counters; đổi SIMPLE/FULL kiểm tra ID không đổi. Ghi rõ nếu đã di chuyển/che.
3. Stop, chờ STOPPED và nút Reset sáng. Bấm RESET TRACK ID: counters0000, không track cũ; Start lại phải T00001/generation khác. Nếu camera lỗi/cleanup ERROR, không reset để che lỗi; giữ log và dừng xử lý lỗi nguồn.
4. Stop → Exit. Gửi hai session `frames.jsonl` + `summary.json`, event reset và screenshot. Cần kiểm chứng static60s, Start/Stop/reopen/Exit thực; không tự báo V1.2 hardware PASS từ mocks.

LIVE streaming đã có evidence operator/log; dòng GUI `LIVE HARDWARE NOT VERIFIED`/summary live_hardware_verified=false vẫn là guard chưa nghiệm thu phiên/bản phần mềm này, không tự nâng thành true. Calibration PROVISIONAL, quality NOT_EVALUATED, calibration_valid=false, machine_ready=false, PLC LIVE LOCKED.

Handoff thiết kế: `VISION_PLC_ENCODER_HANDOFF_DRAFT.md`. Chưa Web transport, encoder/PLC connection, flying pick, machine transform hay quality classifier. Dừng trước mọi kết nối PLC/motion/commit.
