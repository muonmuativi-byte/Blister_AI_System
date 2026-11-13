# P2 offline — YOLO bbox → pixel → BOARD mm

Ngày 2026-10-16. **P2 OFFLINE YOLO TO BOARD MM — RUNNABLE DEMO.** Không phải nghiệm thu máy.

## P1 đã đóng ở mức diagnostic

Operator quyết định PHYSICAL DIAGNOSTIC COMPLETE, đóng băng phát triển checkerboard. Đã kiểm tra hồ sơ thực `P1-A-20261016-132546/controls-20261016-134217`, sáu điểm đo bằng thước thép chia 1 mm, uncertainty khai báo 0,5 mm:

- RMS 0,6405849804 mm; max 0,8864869098 mm; mean 0,6129189801 mm.
- Coverage 0,7135872881; bias X −0,2555608929 mm, Y −0,2962205277 mm.
- `VALIDATION_FAILED` vì cả hai ngưỡng diagnostic là 0,000001 mm. Đây không phải tolerance nghiệm thu và không phải kết luận rằng đã đạt yêu cầu PICK.
- H gốc vẫn `UNVALIDATED`, Direct H PROVISIONAL; file diagnostic là bản riêng. Không sửa H hoặc gắn kết quả diagnostic vào H để đổi cờ.
- Operator đính chính: 155 mm là khoảng cách lens → mặt đo vỉ, KHÔNG phải chênh cao checkerboard–vỉ. Ghi chú cũ trong measurement-record giữ nguyên để truy vết; đính chính nằm ở báo cáo này và `operator-clarification.json`.

## Thay đổi tối thiểu và tái sử dụng

- Thêm `vision/offline_board_demo.py`: một lần đọc BMP, một lần gọi YOLO V0, nối kết quả qua `BaslerBridge.completed` tới `calibration.core.predict`; overlay/JSON trên đĩa. Bridge dùng nơi nhận trong RAM, không tạo publisher/thread/network. JPEG preview nội bộ bị bỏ, không lấy tọa độ từ preview.
- Giữ nguyên `vision/calibration/*.py`, `vision/basler_bridge.py`, worker bên ngoài, best.pt, Backend/Web SCADA. Không import hoặc chạy worker vì worker mở pylon/camera.
- Worker hiện tại dùng `imgsz=640, conf=0.40`; demo giữ hai giá trị này, dùng CPU. Weights V0 đúng hash `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`, names chính xác `{0: Blister}`.
- Kiểm tra source Ultralytics đang cài: `DetectionPredictor.construct_result` gọi `ops.scale_boxes` từ tensor inference về ảnh gốc trước khi trả `Results`. Demo dùng `boxes.xyxy` trực tiếp, không nhân scale lần hai; kiểm tra `orig_shape` và toàn bộ `orig_img` khớp BMP đã đọc.
- Setup/size phải khớp H. Ngoài ROI trả null/REJECTED. Trạng thái P2 luôn PROVISIONAL, quality NOT_EVALUATED, calibration_valid=false, machine_ready=false; không tạo Product_ID, điểm PICK hoặc TCP.

## Input và kết quả thật

- BMP operator chỉ định: `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Image__2026-10-16__15-25-22.bmp`, 1280×960; vỉ 63×45 mm theo operator, không dùng kích thước này để sửa bbox hoặc fit H.
- Operator xác nhận ảnh giữ setup P1. Khoảng cách/cao độ tương đối mặt checkerboard–đặc trưng vỉ chưa được đo độc lập; JSON phân biệt xác nhận setup với xác minh mặt phẳng.
- H: `D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json`.
- Calibration ID `9b9d6c46-b2a3-426b-b618-c633b9e94244`.
- Một Blister; confidence 0,6721848249; bbox `[196.2637939,185.1170044,1032.6458740,782.8469849]` pixel gốc.
- Center `[614.454833984375,483.98199462890625]` px → BOARD `[44.561504213376075,26.438452907483253]` mm; trong ROI. Đây là chiếu tâm bbox lên mặt chuẩn, không phải tâm hút hay vị trí vật lý đã nghiệm thu.
- Kết quả đã chạy: `.runtime/p2_offline/demo/run-20261016T083149130060Z/result.json` và `overlay.png` (1280×960). JSON lưu hash ảnh/model/H, calibration ID/status, bbox/pixel/mm, flags và phiên bản Ultralytics. Ảnh overlay đã xem kiểm tra.

## Một lệnh chạy độc lập đã kiểm chứng

Windows PowerShell, có thể bắt đầu từ thư mục bất kỳ; khối lệnh tự chuyển về repository, không dùng biến từ terminal trước. Mỗi lần tạo một thư mục run mới, không ghi đè kết quả cũ. Exit 0 nghĩa là demo đã chạy, KHÔNG nghĩa calibration valid.

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m vision.offline_board_demo --image 'D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Image__2026-10-16__15-25-22.bmp' --model 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\best.pt' --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id P1-A-20261016-132546 --setup-confirmed --output-root 'D:\Blister_AI_System\.runtime\p2_offline\demo'
}
```

## Backup và kiểm chứng

Đã tạo `.runtime/p2_offline/p1-backup-20261016/`: 7 file bao gồm H, overlay reference, CSV, measurement-record, diagnostic JSON và hai BMP reference/validation. `manifest.json` lưu nguồn, đường dẫn bản sao, kích thước và SHA-256 từng file; tất cả khớp. Các hash gắn trong measurement-record cũng đã đối chiếu với H/ảnh/CSV và geometry.

Operator nên sao chép nguyên thư mục backup này cùng manifest, `operator-clarification.json`, BMP demo và thư mục kết quả demo sang ổ backup riêng. Dùng `Get-FileHash -Algorithm SHA256` trên từng file ở ổ đích, so với manifest; không chỉnh JSON gốc để thay đường dẫn. Backup hiện tại cùng ổ D chỉ chống sửa nhầm, không chống hỏng ổ. Chưa thực hiện copy sang ổ khác. `.runtime` bị Git ignore nên commit source không lưu các ảnh/kết quả này.

Đã chạy từ `D:\Blister_AI_System`, với Python Vision ở lệnh trên:

- `-X utf8 -B -m unittest discover -s tests -p 'test_offline_board_demo.py' -v`: **5/5 PASS**. Kiểm tra center gốc/không scale hai lần, sai frame cùng size, sai size/setup/class, ngoài ROI, không detection, flags và inverse letterbox có/không padding bằng thư viện cài thực tế; không network trong test nối bridge.
- `-X utf8 -B -m unittest discover -s tests -p 'test_camera_calibration*.py' -v`: **39/39 PASS**.
- Demo thật chạy exit 0; kết quả hai lần nhất quán. `git diff --check` PASS. Hash calibration source/bridge/worker/model và backup P1 không đổi.

Chưa kiểm chứng: độ đúng của bbox center so với tâm hút, sai số trên mặt vỉ thực ở các tư thế, tolerance được duyệt, BOARD→MACHINE/TCP và điều kiện vận hành. P1 chỉ diagnostic complete, không ACCEPTED cho máy; không dùng BOARD mm này gửi servo/PLC. Không camera, PLC, motion, tracking, Product Sensor, V3, train, commit/tag/push. HEAD 705ecff, calibration vẫn chưa commit. Dừng sau demo.
