# PHASE 09A — SOURCE CODE & EXACT LEGACY JSON CONTRACT

**Ngày kiểm tra:** 2026-10-29. **Tình trạng:** source gốc có thật; `phase09a_jobs.json` là output được chạy lại bằng source gốc trong phiên này; đây là schema **Phase 09A legacy adapter**, không phải schema Job Gateway LIVE hoặc thiết kế Mailbox V2 cuối cùng.

## 1. Provenance

| Tên | Có trong phiên | Phân loại | Bằng chứng |
|---|---|---|---|
| `phase09a_build_jobs.py` | Có | File source đã dùng ở Phase 09A | `make_jobs()`, `MAX_QUEUE_CAPACITY=4` và CLI trùng lệnh/log operator báo trước đây |
| `phase09a_detections_demo.json` | Có | Input demo gốc | `DEMO_FRAME_001`, 1 detection OK, bbox `[100,110,240,220]` |
| `phase09a_jobs.json` | Được tái tạo | **Derived output**, KHÔNG khẳng định là byte-for-byte file gốc của operator | Chạy `python phase09a_build_jobs.py --input phase09a_detections_demo.json --output phase09a_jobs.json` trong phiên; `generated_utc` là timestamp thời điểm chạy lại |
| `MAILBOX_PROTOCOL.md` | Có | Protocol V1.6 DATA TEST gốc, phiên bản 24/10 | File gốc đính kèm pack |
| `MAILBOX_V1_6.csv` | Có | Bảng chính thức các word + Seq101..104 mẫu | File gốc đính kèm pack |

**Không suy ra** Phase 09A có Object UID, calibrated world coords, encoder snapshot hay packet encoder: source tự đặt `None` cho các trường chưa hoàn thành.

## 2. Input JSON của `make_jobs(payload)`

```json
{
  "demo_sample": true,
  "camera_id": "basler_1",
  "frame_id": "DEMO_FRAME_001",
  "detections": [
    {"class_name": "OK", "confidence": 0.95, "bbox_xyxy": [100, 110, 240, 220]}
  ]
}
```

- Root phải là object. `frame_id`: bắt buộc, stringify được và không được rỗng; giá trị này định danh frame, **không phải Object UID**.
- `camera_id`: tùy chọn, mặc định chuỗi `camera_1`.
- `detections`: bắt buộc, array. Mỗi phần tử phải là object.
- `class_name`: chuỗi không rỗng, source **không giới hạn tập nhãn**.
- `confidence`: số hữu hạn, không phải boolean, trong `[0,1]`.
- `bbox_xyxy`: đúng 4 số hữu hạn `[x1,y1,x2,y2]`, điều kiện `x2 > x1`, `y2 > y1`. **Đơn vị: pixel; hệ tọa độ ảnh**. Source không kiểm tra chiều rộng/chiều cao camera.
- `demo_sample`: truthy thì output `origin=DEMO_SAMPLE`; ngược lại `DETECTIONS_FILE`. Không phải bảo đảm đã chạy camera/YOLO thật.

## 3. Output JSON — trường, nguồn, đơn vị, ý nghĩa

| Trường | Kiểu từ code | Nguồn / đơn vị | Ý nghĩa |
|---|---|---|---|
| `generated_utc` | string ISO UTC | Đồng hồ của máy chạy Python | Thời điểm tạo file job, **không phải capture timestamp** |
| `origin` | string | `demo_sample` | `DEMO_SAMPLE` hoặc `DETECTIONS_FILE` |
| `frame_id` | string | Input `frame_id` | Mã frame |
| `queue_capacity_current` | int | Hằng `MAX_QUEUE_CAPACITY=4` | Số tham chiếu từ receipt cache trong ladder cũ; **không phải chứng nhận sức chứa hàng đợi motion** |
| `job_count` | int | `len(jobs)` | Số detection hợp lệ được chuyển |
| `queue_overflow` | bool | `job_count > 4` | Cờ cảnh báo demo, không chặn tạo output |
| `jobs` | array | Detections | Danh sách một job/detection |
| `plc_write_performed` | bool | Hằng `False` | Không ghi PLC |
| `motion_command_performed` | bool | Hằng `False` | Không ra lệnh motion |

Mỗi phần tử trong `jobs`:

| Trường | Kiểu / giá trị legacy | Nguồn / đơn vị | Ghi chú |
|---|---|---|---|
| `job_id` | string `f"{frame_id}:{index}"` | Input frame + **zero-based** index | ID demo, không ổn định theo Object UID khi tracking nhiều frame |
| `camera_id` | string | Input, mặc định `camera_1` | Mã camera |
| `frame_id` | string | Input | Mã frame |
| `class_name` | string | `class_name` | Nhãn do nguồn gửi; chưa map PLC |
| `class_code` | **null** | Không có | Chờ class mapping chính thức |
| `confidence` | float round 6 chữ số | Độ tin cậy `[0,1]`, unitless | Số từ detector, không phải quality decision đầy đủ |
| `center_px` | `[number,number]` | `((x1+x2)/2,(y1+y2)/2)`, pixel, round 3 | Tâm bbox trong ảnh, chưa chuyển tọa độ máy |
| `bbox_xyxy` | mảng 4 số | Input, pixel | Không đổi điểm bbox đầu vào |
| `world_mm` | **null** | Không có | Chưa calibration |
| `encoder_count_at_capture` | **null** | Không có | Chưa gắn encoder và timestamp |
| `protocol_seq` | **null** | Không có | Sender cấp sequence/epoch/lease sau |
| `status` | `WAITING_FOR_CALIBRATION_AND_PROTOCOL_MAPPER` | Hằng | Không được gửi thành pick command |

## 4. Kết quả test vector có bằng chứng

- CLI tái chạy: `python phase09a_build_jobs.py --input phase09a_detections_demo.json --output phase09a_jobs.json`.
- `job_count=1`, `job_id=DEMO_FRAME_001:0`, `class_name=OK`, `confidence=0.95`, `bbox_xyxy=[100,110,240,220]`, `center_px=[170.0,165.0]`, `queue_overflow=false`, `plc_write_performed=false`, `motion_command_performed=false`.
- Chạy `python -m unittest -v test_phase09a_contract.py` → 5 tests PASS trong Python offline ở phiên này.

## 5. Hướng Codex ghép MultiObjectTracker (PROPOSED ADAPTER, không thay source gốc)

Giữ nguyên Phase 09A source để làm baseline. Đặt một **adapter mới** nhận Observation hiện hành: `object_uid`, `frame_id`, `camera_id`, `class_name`, `confidence`, `bbox_xyxy`, `center_px`, capture time, calibration revision, encoder captured time và trạng thái quyết định chất lượng. Mỗi Object UID chỉ được cấp **một Job qua lần quality decision cuối cùng**, không cấp một job mới cho mỗi frame.

Đối với class map của hồ sơ V1.6 (không phải từ hàm Phase09A): `UNKNOWN=0`, `OK=1`, `MISSING=2`, `BROKEN=3`, `WRONG_MODEL=4`; OK đi cuối băng tải, các class NG 2/3/4 là ứng viên pick sau khi đã kiểm chứng vị trí. **Chưa được dùng source2 AI live trong Mailbox V2 hiện hành**, do protocol legacy từ chối source2.

Không dùng giá trị bbox/center pixel thay thế `MACHINE X/Y` hoặc gán bừa `D212,D213` theo mm. Ở Phase09C.4A, tuple `[101,1,100,50]` được đánh dấu rõ **test numbers / NOT motion units**.
