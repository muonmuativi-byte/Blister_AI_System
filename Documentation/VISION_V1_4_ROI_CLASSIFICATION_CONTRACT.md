# Vision V1.4 — Detection ROI và object contract offline

2026-10-21. **OFFLINE RUNNABLE — quality/routing/handoff vẫn BLOCKED.** Operator xác nhận V1.3.1 LIVE hoạt động; lượt này chỉ replay BMP đã lưu, không mở camera/PLC. HEAD705ecff, source trước đó chưa commit được bảo toàn.

## 1. Audit và ba vùng độc lập

Đã đọc AGENTS/context, calibration core, P3 map/analyze_result, tracker, model_profiles, BaslerBridge, Standalone/session, V3 design, V1.3.1 report, Vision/PLC draft và Axis4 evidence. Context trước ghi V1.3.1 LIVE pending; nay operator xác nhận đã chạy. Điều đó không nghiệm thu quality hoặc calibration.

Trước V1.4, YOLO xử lý **toàn ảnh gốc**, calibration ROI không crop/filter detector hay ngăn pixel tracking. P3 kiểm tâm + toàn bbox + tiếp xúc mép ảnh. MultiObjectTracker xuất BOARD chỉ khi toàn bbox đạt và không chạm mép ảnh; ngoài vùng vẫn track pixel. `calibration.predict` chỉ xét tâm, nên raw P2 detection có thể chứa projection chẩn đoán khi bbox vượt ROI, nhưng track không được dùng nó. V1.4 còn che projection đó trong bản xuất đã qua observation gate (kể cả nested calibration_prediction), không sửa core/H.

| Vùng | Vai trò V1.4 | Quyết định |
|---|---|---|
| Detection/tracking ROI | Cửa sổ quan sát pixel operator chỉnh, **không crop ảnh YOLO** | Tâm bbox trong hình chữ nhật inclusive → eligible cho tracker. Cả bbox trong vùng là field riêng. Tâm ngoài → giữ raw/excluded evidence, không cấp track mới từ detection đó. |
| Calibration ROI | Polygon H hiện có, không thay đổi | PASS chỉ là kiểm tra hình học, **không phải accuracy đã nghiệm thu**. Bbox/center/edge guard P3 giữ nguyên. BOARD xuất khi phù hợp nhưng vẫn PROVISIONAL. |
| Machine/PICK ROI | Chưa cấu hình | null/NOT_CONFIGURED. Không có MACHINE/TCP/PICK target. |

Vỉ đi qua biên calibration không tự đổi ID. Đi ra Detection ROI → track LOST, không xuất tọa độ hiện tại; quay lại trước expiry và đủ association gates có thể giữ ID. Sau expiry có thể có ID mới; không bảo đảm cùng sản phẩm vật lý. Giữ nguyên gate100px, ambiguity8px, expiry0.6s; đây là cấu hình visual tracker cũ, **không phải deadline PLC**. Bbox gần mép ảnh: POSSIBLE_IMAGE_CLIPPING, không khẳng định vật bị cắt thật.

Fields quan sát: `detection_roi_status`, `bbox_inside_detection_roi`, `calibration_roi_status`, `reason`, `board_projection_available`, `board_position_valid`. Field cuối luôn false ở trạng thái calibration hiện tại; projection_available không phải validity. LOST dùng NOT_OBSERVED/NOT_EVALUATED và BOARD=null. Parent indices gốc được giữ sau filter để pocket không gán sang vỉ khác; outside/ambiguous/unresolved pocket không biến thành linked pocket.

## 2. Cấu hình và thao tác operator

File ban đầu: `vision/config/detection_roi_v1.json`, revision `proposal-20261021-01`, setup `P1-A-20261016-132546`, size1280×960, bounds **[95,110,1210,958]**, policy CENTER_INCLUSIVE, status PROPOSED. Đây là con số user ước lượng, **chưa xác minh từ screenshot**: attachment hiện chỉ có văn bản, không có ảnh khung đỏ. Không khẳng định khung overlay khớp screenshot. Native overlay vẽ trực tiếp original pixels; GUI scale theo kích thước canvas, không dùng tọa độ màn hình làm tọa độ gốc.

- Viền **trắng**: Detection ROI đề xuất (tránh nhầm với pocket_wrong đỏ). Viền **tím**: calibration polygon hiện có. Cyan/orange là class vỉ, xanh/vàng/đỏ là pocket.
- Stop, chờ worker kết thúc → Setup/files → Detection ROI → Load ROI. Chỉnh Left u/Top v/Right u/Bottom v bằng tọa độ ảnh gốc. Save new ROI revision tạo JSON UUID mới dưới `.runtime/vision_standalone/roi-configs/`, không ghi đè JSON cũ hoặc board-plane.json.
- Edit chưa Save sẽ bị từ chối khi Start. Invalid size/setup/version/bounds bị chặn trước mở source. Khi chạy, các control cấu hình bị khóa. Save không tự đánh dấu geometry/quality ACCEPTED.
- Phiên sau Browse đúng JSON đã lưu hoặc đặt `BLISTER_DETECTION_ROI` trỏ tới nó. Không có env thì launcher dùng bản đề xuất ban đầu; không tự thay default bằng file mới nhất. Revision/source/setup trong JSON và summary/session input hash là bằng chứng cấu hình đã dùng.
- Duyệt overlay bằng cách đối chiếu bốn biên với screenshot/ảnh gốc. Quyết định center-gate + bbox-crossing warning cần operator chấp thuận; nó cho phép quan sát một phần vỉ nhưng không cấp quality/PICK.

## 3. Classification contract theo object, không quality engine đã nghiệm thu

`vision/object_contract.py::ObjectLedger` nhận snapshot từ **cùng VisionSession/MultiObjectTracker**, không sở hữu model/camera hoặc association thứ hai. `objects` nằm trong frame JSONL; `object-events.jsonl` lưu events qua thời gian và EXPIRED khi kết thúc. Mỗi active object giữ first/last capture, observed_frames, các parent class đã thấy, min/max detection confidence, latest pocket counts/pockets và min/max counts giữa frame. Không cộng pocket qua các frame thành số lượng sản phẩm/hốc duy nhất. Raw observations vẫn nằm trong frames.jsonl; bộ nhớ ledger chỉ giữ object đang active, xóa khi expired/end.

`object_uid = UUIDv5(namespace, [vision_session_id, tracking_generation, track_id])`. Session UUID và generation UUID mới sau Start/Reset tránh reuse UID khi T00001 lặp. Đây là **visual object identity**, không Product_ID vật lý. Reset khi cùng vỉ vẫn còn trong ảnh có thể tạo UID mới; chưa có correlation để khẳng định đó là cùng sản phẩm hoặc đếm sản lượng xuyên reset.

Mỗi event có sequence tăng trong session/generation; event_id ghép session/generation/sequence là khóa toàn cục. Observation events nhiều frame **không phải nhiều quyết định/lệnh phân loại**. Hiện không event nào committed, không gửi lệnh. Candidate vocabulary `OK/MISSING/BROKEN/WRONG_MODEL/UNKNOWN` được kiểm tra bởi `candidate_review`; mọi đề xuất vẫn trả candidate UNKNOWN/final null/BLOCKED. Không có mapping mặc định từ blister_partial hoặc pocket_wrong.

| Trạng thái | Triển khai hiện tại / điều kiện |
|---|---|
| OBSERVING | Quan sát đầu tiên của track; chưa kết luận. |
| DECISION_PENDING + quality UNKNOWN | Đã có thêm frame hoặc track LOST, còn thiếu quy tắc/bằng chứng. Hai frame chỉ là marker tiến trình, không ngưỡng nghiệm thu quality. |
| EVIDENCE_READY | **Reserved, chưa đi vào**: cần recipe đúng model/product, 10 slot độc lập nếu recipe10, đăng ký hình học/visibility, temporal/confidence rules đã duyệt. 10 detections không đủ chứng minh đủ10slot. |
| DECISION_COMMITTED | **Reserved/BLOCKED**: cần mapping và tiêu chí chất lượng được duyệt; phải commit tối đa một quyết định/UID trong tương lai. |
| HANDOFF_PENDING / ACKED | **Reserved/BLOCKED**: chưa có transport/PLC schema/ack/deadline/encoder. |
| EXPIRED | Tracker expiry hoặc end/Stop/error; current positions/counts bị xóa, lịch sử giữ nguyên. Không tự route UNKNOWN thành OK. |

LOST không dùng counts/coordinates cũ; class thay đổi ghi PARENT_CLASS_CONFLICT; calibration reject và bbox clipping ghi lý do, không tự đổi chất lượng. Reset chỉ sau Stop theo lifecycle có sẵn, ledger cũ đã đóng, generation mới. Duplicate cùng frame/payload → DUPLICATE_IGNORED, không thêm event; payload conflict/timestamp thiếu, NaN, lùi hoặc clock thay đổi → từ chối trước cập nhật. Stale theo tuổi vận hành **chưa đánh giá được nếu chưa có TTL/clock alignment được duyệt**, vì vậy freshness UNKNOWN và handoff false, không lấy 0.6s tracker hoặc 2s UI làm TTL máy.

Raw detector/track quality_status vẫn NOT_EVALUATED để giữ contract cũ; object assessment quality_status=UNKNOWN vì không có quy tắc để kết luận. Confidence min/max là độ tin cậy detection, **không phải quality confidence**; quality confidence=null.

## 4. Handoff schema offline — không địa chỉ PLC

Mỗi object event là một draft record chạy được, không là wire packet:

| Field | Kiểu / semantics hiện tại |
|---|---|
| schema_version | vision-object-contract/v1 |
| vision_session_id / tracking_generation / track_id | String identities, generation không tái dùng qua Reset |
| object_uid / event_id | UUID object và composite event key; không nhét UUID vào D-register hay giả định word width |
| event_sequence_id / sequence_id | Integer cùng giá trị, tăng trong generation; transport width/wrap TBD |
| setup_id / detection_roi_revision / source | Setup, config revision, REPLAY REAL/BASLER LIVE/SIMULATED_TIME đúng nguồn |
| quality_status / quality_candidate / quality_final | UNKNOWN / UNKNOWN / null |
| decision_status / result_code / confidence | BLOCKED / null / null; codes0–4 chưa duyệt |
| capture_time | seconds + clock_id/source/frame_id/raw_camera_ticks; camera-relative, không UTC; host age nếu có, freshness UNKNOWN |
| decision_time / recorded_at_utc | null / thời gian ghi audit UTC; không thay capture clock |
| encoder_at_capture / encoder_status | null / NOT_AVAILABLE; không có count hoặc scale suy đoán |
| position | pixel, board_mm nếu guard cho phép, coordinate_frame BOARD, units mm, validity PROVISIONAL/UNAVAILABLE, board_position_valid=false, machine_mm/pick_position=null |
| calibration_id / model_id | Calibration UUID / SHA256 model; guards và input hashes từ session |
| data_validity | observation CURRENT/NOT_CURRENT, quality UNVERIFIED, calibration PROVISIONAL, encoder MISSING, clock_sync/deadline UNKNOWN |
| expiry | deadline=null, clock_id=null, status TBD_NOT_APPROVED; không có timing target giả |
| ack_status / handoff_valid / transport_status | NOT_SENT / false / DISABLED_OFFLINE |

`data_validity.observation=CURRENT` chỉ nghĩa có observation trong frame ghi đó, không chứng minh dữ liệu còn mới tại máy; REPLAY là lịch sử. Phải đọc source + capture_time.freshness; hiện freshness UNKNOWN và handoff luôn false.

Thiết kế consumer tương lai: dedup theo event_id và hash payload; cùng key khác payload phải lỗi, cùng key cùng payload chỉ trả trạng thái ack đã biết. Decision idempotency theo object_uid + decision revision, không theo mỗi observation event. Receiver phải kiểm generation/epoch, schema/model/calibration revision, trạng thái COMMITTED, TTL đã duyệt và clock alignment, encoder snapshot đúng capture/quality, transform MACHINE/TCP, trạng thái máy trước khi nhận queue. Thiếu deadline/clock/encoder hoặc expired → reject; ack chỉ từ phản hồi thật gắn đúng event/UID/generation. **Các consumer/commit/ack này chưa implement trong V1.4**, hiện luôn BLOCKED, không có gateway ghi thật.

Axis4 vẫn TBD theo hai hồ sơ đã đọc: actual feedback source vs commanded position, module/Start I/O, buffer/device map, datatype/sign/word order, scaling/electronic gear/mm-count, direction, rollover/reset epoch, sampling timestamp/cycle/clock sync. Không tự điền bất cứ địa chỉ/count/scaling/READY/RUN/ALARM nào. BOARD→MACHINE, TCP, hành trình/camera→pick, độ trượt và deadline chưa đủ; 155mm là lens→mặt đo, không giải quyết các thiếu hụt đó.

## 5. Kiểm chứng và artifacts

**137 PASS / 0 FAIL / 0 SKIP** = 129 Vision tests +8 bridge regression. Có14tests V1.4 mới: ba vùng/gates, bbox clipping, ra/vào ROI giữ ID khi đủ gates, parent index sau filter, hai vỉ/ambiguous pockets, temporal counts không cộng dồn, năm label đề xuất đều UNKNOWN/BLOCKED,10ok chưa slots-complete, duplicate/stale/clock/identity, lost/conflict/expiry, reset UID, persistence và GUI Save revision. Đây là simulated contracts, không phải model quality accuracy.

Replay V0/V1 thật60BMP mỗi model, không import camera SDK; cùng BMP SHA/manifest/capture timestamps và model hiện có. V0 có46 và V1 có37observations **Detection PASS + Calibration REJECT**, đều không BOARD. V1 vẫn1UID/1track,16calibration geometryPASS,7LOSTframes (5lần chuyển vào LOST),0tracker expiry trong chuỗi; cuối session EXPIRED do replay kết thúc. 61object events gồm60frame updates và1closure, tất cảUNKNOWN/BLOCKED/NOT_SENT. Không đổi track IDs/positions hoặc raw V1 detections/pocket ownership so với V1.3.1. Không có Detection ROI REJECT thật trong chuỗi này; chỉ test giả lập cho ra/vào vùng mới/hai vỉ, không tuyên bố nghiệm thu hardware các tình huống đó.

Artifact cuối trong `.runtime/vision_standalone/v14-review-20261021-01/final/`:

- `real-overlays/0000.png`…`0059.png`: native1280×960 hai ROI, bbox/track, BOARD nếu được phép.
- `gui-full-real-00.png`, `gui-full-real-30.png`, `gui-simple-real-00.png`, `gui-setup-roi.png`: cửa sổ Tk thật với saved REAL inference. Frame0 minh họa DET PASS/CAL REJECT, frame30 minh họa PROVISIONAL BOARD.
- `real-sessions/*/frames.jsonl`, `object-events.jsonl`, `summary.json`; `V1-frame-00/30/59.json`; `outside-calibration-evidence.json`; `real-verification.json`.
- `SIMULATED-two-object-contract.json`: hai UID riêng, evidence/UNKNOWN/decision state riêng qua3frame và closure. `SIMULATED-label-contract-cases.json`: vocabulary test, không mapping được phê duyệt.
- `focused-final.txt` (129tests), bridge log ở thư mục review cha (8tests); `gui-verification.json`; source/runtime backup/hash và final audit ở thư mục cha.

Lần kiểm tra cuối nằm trong `focused-reviewed.txt` (129PASS), kết hợp8bridge PASS vẫn137. `final-audit.json` xác nhận HEAD705ecff, index trống, diff-check PASS;1.048artifact có hash baseline không đổi, weights/H không đổi. Hai tệp **không có hash baseline**: `.runtime/vision_standalone/sessions/run-20261021T054903686809Z/frames.jsonl` và `.runtime/vision_standalone/owner.lock` của phiên đang mở; không tuyên bố hash-preserved cho hai tệp đó. Task không ghi vào chúng/không dừng owner hiện hữu. Báo cáo Git đầy đủ ở `git-status.txt`; toàn bộ thay đổi cũ và mới chưa commit.

## 6. RUN và điều kiện operator cần xác nhận

Windows PowerShell, Stop→Exit phiên cũ để nạp source mới. Một lệnh tự chứa mở IDLE, không tự Start camera:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; $env:BLISTER_VISION_MODEL='D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt'; $env:BLISTER_DETECTION_ROI='D:\Blister_AI_System\vision\config\detection_roi_v1.json'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

REPLAY REAL → Start → FULL chọn track để xem DET/CAL ROI và UID/UNKNOWN. Setup/files chỉnh4biên sau Stop, Save revision rồi Start phiên mới. SIMPLE/FULL giữ cùng session. Không cần thêm capture để review contract.

Trước kết luận quality cần operator: duyệt bounds từ ảnh gốc/screenshot và center-gate; recipe/product/model binding, expected count và10slot nếu dùng vỉ10hốc; giải thích blister_partial/pocket_wrong; xác nhận dữ liệu lỗi thật/ground truth; temporal persistence/confidence/visibility/occlusion rules và điều kiện finalize; chính sách UNKNOWN có quyền xử lý riêng. Trước handoff cần thêm result-code mapping/wire format/sequence wrap/deadline/ack/encoder/clock và các nghiệm thu máy nêu trên. Không tự mở các phase này.

**VISION V1.4 — EXTENDED DETECTION ROI + CLASSIFICATION/HANDOFF CONTRACT OFFLINE RUNNABLE.** Không PLC connection, classification routing, commit/tag/push.
