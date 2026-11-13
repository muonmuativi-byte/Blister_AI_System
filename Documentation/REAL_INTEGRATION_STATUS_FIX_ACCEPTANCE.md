# REAL INTEGRATION STATUS FIX ACCEPTANCE

Ngày chuẩn bị: 2026-10-30. Trạng thái: **OPERATOR_ACCEPTANCE_PENDING**.

## Kết luận và root cause

Runtime `9b408636-8009-4d95-86d6-b42b9b86f057` chứng minh Camera REAL_LIVE, PLC REAL MC READ và Gateway cùng hoạt động. `active_status.json`, `latest_status.json` và `status_history.jsonl` lưu đúng lỗi:

`PermissionError [WinError 5]: active_status.json.tmp -> active_status.json`.

Publisher cũ dùng đúng một tên tạm cố định. Trên Windows, reader đang mở destination hoặc một publisher khác dùng cùng temp/destination có thể làm `os.replace` trả WinError 5. Test concurrent reader đã tái hiện đúng WinError 5. Không có bằng chứng lỗi đến từ YOLO, camera hoặc MC reader. Không xác định được process bên ngoài cụ thể đã giữ handle trong phiên cũ; truy vấn command line process hiện tại bị Windows từ chối quyền. File tạm cố định cũ hiện không còn tồn tại.

## Sửa đổi

- `core/atomic_status.py`: writer lock liên tiến trình, temp file riêng cùng thư mục, JSON hoàn chỉnh, flush + fsync + close trước replace; retry hữu hạn WinError 5/32/33; lỗi ACL khác dừng ngay; reader retry ngắn qua sharing window.
- `vision/canonical_runtime.py`: một authoritative writer; publish failure không làm lỗi dính vĩnh viễn; latest state fail-closed và tự phục hồi ở lần publish sau; inference không chờ file/network. Candidate ledger và session data không bị xóa.
- `scripts/phase09e_observability.py`: legacy diagnostic writer cũng bỏ tên temp cố định; không trở thành canonical writer.
- `vision/standalone_session.py`: chuyển overlay đã có sang canonical sink; không mở camera/YOLO/tracker thứ hai.
- `backend/integration_status.py`: chỉ đọc, freshness 3 giây, không gia hạn timestamp producer.
- `backend/vision_preview.py`: khi V0 ingest không có frame, dùng preview giới hạn 2 FPS từ canonical camera owner. File ảnh immutable theo revision, metadata và ảnh cùng frame; stale/offline không được trình bày là LIVE.
- `dashboard/dashboard.js`, `dashboard/index.html`: canonical REAL_LIVE là nguồn telemetry camera thống nhất cho Canonical, Vision compatibility và Overview. Machine/servo vẫn `UNKNOWN`; recorded product vẫn là lịch sử; Simulation ENDED không bị biến thành kết quả LIVE.

## Source-of-truth Web SCADA

| Nội dung | Nguồn | Quy tắc |
|---|---|---|
| Camera/model/FPS/inference/UID/detection | Canonical runtime | Chỉ hiển thị LIVE khi status FRESH và camera STREAMING |
| Preview | Overlay từ cùng VisionSession/camera owner | Tối đa 2 FPS; stale/offline xóa LIVE image |
| Quality/recipe | Canonical QualityResult/recipe state | Recipe PROPOSED giữ UNKNOWN và production blocked |
| Candidate/Gateway | Canonical ledger | Một Candidate/UID; queue/motion/dispatch vẫn khóa |
| PLC D200/D270/epoch/lease/RTT | Canonical REAL MC READ | Chỉ READ allowlist Phase09D; stale ẩn giá trị |
| Machine/servo | Chưa có telemetry đã xác minh | Hiển thị UNKNOWN/UNVERIFIED, không suy từ D200 hoặc camera |
| Product/history | Database đã lưu | Gắn nhãn recorded/history; không coi là kết quả camera LIVE |

## Kỳ vọng trước/sau

- Trước: Canonical panel LIVE nhưng runtime ERROR; Vision V0 `UNKNOWN/NO_DATA`; Overview báo chưa có frame.
- Sau: runtime duy trì RUNNING/STREAMING khi publish bình thường; lỗi chia sẻ tạm thời có bounded retry và recovery; ba vùng Web dùng cùng UID/camera state; Overview vẫn không suy machine RUNNING/servo READY/production OK.
- Preview mới phải xuất hiện từ cùng frame overlay của `run_vision.py`. Nếu status hoặc ảnh quá cũ, Web chuyển STALE/NO_DATA thay vì giữ ảnh LIVE cũ.

## Kiểm thử

- 181 Python tests PASS: atomic stress, multiple writers, interrupted replace, Windows sharing violation, recovery, freshness, canonical dedup, Gateway/Mailbox/MC read-only, preview và backend ingest/realtime.
- 46 Vision regression tests PASS trong environment đã duyệt.
- 96 Dashboard tests PASS.
- Concurrent readers không nhận JSON cụt; writer thứ hai bị từ chối; temporary failure phục hồi; non-transient permission error không bị retry che giấu.
- Không có PLC WRITE, Motion Request, source2 dispatch hoặc recipe approval trong source/test.

## Hai Terminal acceptance

Terminal 1 — PowerShell, thư mục project:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\scripts\start_scada_backend.ps1 -Mode Local
```

Kỳ vọng: backend lắng nghe `127.0.0.1:8000`; mở `http://127.0.0.1:8000/dashboard/` và đăng nhập.

Terminal 2 — PowerShell, giữ nguyên entrypoint/model/ROI đã duyệt:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
$env:BLISTER_VISION_MODEL='D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt'
$env:BLISTER_DETECTION_ROI='D:\Blister_AI_System\vision\config\detection_roi_v1.json'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

Chọn BASLER LIVE và xác nhận camera đã được giải phóng. Chạy giám sát 60 giây. Acceptance cần: không PermissionError; runtime RUNNING/STREAMING; status liên tục; cùng UID trên Vision/Gateway/Web; PLC READ valid; preview mới; machine/servo vẫn UNVERIFIED; write/motion đều false.

Artifacts cần giữ: `.runtime/canonical_runtime/active_status.json`, session `status_history.jsonl`, `plc_reads.jsonl`, `integration_summary.json`, preview revision mới và ảnh chụp Overview + Vision.

## Git và giới hạn

Workspace có nhiều modified/untracked artifact từ các phase trước. Không reset, commit, tag hoặc push. Không sửa best.pt, ROI, tracker, Mailbox V2, GXW hoặc PLC parameters. Hardware acceptance sau bản sửa chưa được operator chạy đủ 60 giây, vì vậy chưa tuyên bố joint hardware PASS.

## Một bước operator tiếp theo

Chạy đúng hai Terminal trên, BASLER LIVE 60 giây với một vỉ, rồi gửi thư mục canonical session mới nhất và hai ảnh chụp Overview/Vision.
