# Vision Final Inspection Decision — offline closeout 2026-11-04

## Phạm vi và trạng thái an toàn

Phase này chỉ xử lý dữ liệu đã lưu. Không mở Camera, PLC hoặc Launcher; không tạo PLC packet hay Motion Job production. Product recipe `draft-20261029-v1` vẫn `PROPOSED`, calibration `9b9d6c46-b2a3-426b-b618-c633b9e94244` vẫn `UNVALIDATED`, encoder-at-capture chưa đồng bộ. `eligible_for_motion`, PLC WRITE và production dispatch luôn `false`.

## Dữ liệu REAL được audit

- Vision: `.runtime/vision_standalone/sessions/run-20261104T052153127213Z`
- Vision session: `12682fa6-88db-49b1-b98d-c55070177c21`
- Tracking generation: `a5c0aba3-5fc3-4a44-9716-4182892b9da9`
- Canonical: `.runtime/canonical_runtime/sessions/run-20261104T052153825226Z`
- Canonical runtime: `27380ca1-197f-42ca-83f5-5ffe4a844f5b`
- Frames: 3,650; observation events: 335; confirmed Candidates: 5; duplicate observations: 330.
- Canonical queue max depth 1, overflow 0; terminal `STOPPED`; PLC WRITE/Motion false.

| Track | Object UID | Evidence | Parent class | Pocket evidence nổi bật | Kết luận forensic |
|---|---|---:|---|---|---|
| T00001 | `1ec31cae-...` | 68 observations | full | chủ yếu 10 OK | một UID, có edge recovery |
| T00002 | `68e73259-...` | 76 | full | chủ yếu 10 OK | một UID, có edge recovery |
| T00003 | `7c2d1d4e-...` | 61 | full | pocket_empty xuất hiện nhưng dao động | nhãn vật lý chưa được ground-truth xác nhận |
| T00004 | `52838bc4-...` | 1 | full | 4 OK | tentative noise, không Candidate |
| T00005 | `24efa034-...` | 68 | partial | chủ yếu 8 OK | vỉ partial giữ **một UID** trong phiên này; edge recovery thành công |
| T00006 | `80dab394-...` | 69 | full | nhiều frame có 3 wrong | nhãn vật lý chưa được ground-truth xác nhận |

Phiên này có sáu track hypotheses nhưng chỉ năm track được xác nhận và phát Candidate. Metadata không chứng minh vỉ partial bị tách nhiều ID sau bản sửa edge recovery. Việc gán năm UID cho đúng năm mẫu vật lý vẫn cần video/frame ground truth được operator đánh dấu; không suy diễn chỉ từ thứ tự.

## Vì sao số pocket trên giao diện dao động

Các số pocket live là kết quả YOLO của từng frame, trước temporal decision. Chúng thay đổi khi bbox parent bị cắt ở mép ảnh, pocket confidence đi qua ngưỡng, slot không khớp recipe, hoặc frame có ambiguous/unlinked pocket. Ví dụ T00001 có 56 frame với 10 OK nhưng cũng có frame 5/7/8/9/11 OK; T00006 thường có 7 OK + 3 wrong nhưng cũng dao động theo frame. Đây không phải kết quả kiểm phẩm cuối.

Đã phát hiện một lỗi contract trong source cũ: Quality Engine dùng `calibration_roi_status` để loại evidence chất lượng. CAL ROI chỉ bảo vệ phép chiếu BOARD và không quyết định parent/pocket có đủ nhìn thấy để kiểm phẩm. Source mới dùng ba evidence độc lập từ detection: `detection_roi_status`, `bbox_inside_detection_roi`, `image_clipping_status`.

## Final Inspection contract

`QualityDecisionEngine` tiếp tục là engine duy nhất. Mỗi `(Vision session, generation, Object UID)` tích lũy parent/pocket class và confidence thật, evidence theo recipe slot/capture frame, frame bị từ chối cùng reason, first/last capture, representative frame, timing, model, calibration và source provenance.

`QualityResult` cuối có stable UUID5 `finalization.identity`/`dedup_key`, trigger, gate ID, Candidate ID, evidence frame range, per-slot summary, uncertainty và `immutable=true`. Gọi finalize lần nữa với context khác bị từ chối. Replay sau restart tạo cùng dedup identity để downstream loại trùng; engine không tuyên bố phục hồi evidence chưa persist nếu process mất giữa phiên.

Kết quả chỉ được commit một lần khi track đi qua Decision Gate đã cấu hình, track hết hạn trước gate (`EXPIRED_UNDECIDED`), hoặc session kết thúc (`SESSION_ENDED_UNDECIDED`).

`InspectionDecisionGate` là gate pixel độc lập với Detection ROI và CAL ROI. Cấu hình bắt buộc có axis, coordinate, direction, hysteresis, max gap, identity và approval status. Project hiện không có geometry/direction đã đo, nên Canonical mặc định `DISABLED`; không tự chọn Y production. Offline simulator dùng cấu hình synthetic rõ ràng.

## Replay sau thay đổi

Replay toàn bộ 3,650 frame bằng draft recipe thật:

- 335 observations, 5 Object UID, 5 immutable results;
- 0 frame đạt trọn bộ policy hiện tại;
- 0 quality-valid, 0 motion-eligible;
- official result: 5 `UNKNOWN`;
- accuracy: `NOT_MEASURED`, ground truth: `NOT_AVAILABLE`.

Các nguyên nhân rejection có bằng chứng gồm parent chưa hoàn toàn nằm trong Detection ROI/đang chạm mép ảnh, parent confidence thấp, slot chưa đăng ký, và ambiguous/unlinked evidence. Không hạ confidence/tolerance, không đổi slot layout và không tự approve recipe. Với dữ liệu hiện có chưa thể tuyên bố OK/MISSING/BROKEN/WRONG_MODEL đúng trên phần cứng.

## Web SCADA

Trang Vision tách live preview (UID, raw class, confidence, pocket OK/empty/wrong theo frame, DET/CAL status) khỏi final inspection (final UID, quality, evidence range, trigger, recipe revision, count, reason). Khi gate chưa cấu hình, Web hiển thị `DISABLED`; kết quả diagnostic không được biểu diễn như production result. Không thêm nút gửi PLC hoặc Motion.

## Verification offline

- Quality/Observation/Candidate/Canonical/edge recovery/Motion shadow/Gateway: 82 PASS, 1 SKIP (OpenCV không có trong project env).
- Tracking bằng approved Vision environment: 17 PASS.
- Dashboard DOM: 97 PASS.
- Real replay: COMPLETE, 5 UNKNOWN, write/motion false.

## Phần cần operator/PLC xác nhận

1. Product recipe slot geometry, thresholds và approval record.
2. Ground truth có liên kết UID cho đủ OK, MISSING, BROKEN và WRONG_MODEL.
3. Vị trí Decision Gate pixel thực, hướng chuyển động, hysteresis và vùng bảo đảm nhìn đủ 10 pocket.
4. Camera image/video evidence ở gate; session hiện chỉ giữ metadata cho representative frame.
5. BOARD→MACHINE/TCP, encoder-at-capture/timebase và PLC executor contract trước mọi motion eligibility.

## Bước hardware tiếp theo duy nhất

Đặt một marker Decision Gate trong vùng camera nơi toàn bộ parent và 10 pocket nhìn thấy ổn định; đo `axis`, `coordinate_px` và `direction`, rồi chạy một phiên read-only có video với đúng bốn mẫu đã ground-truth: OK, MISSING, BROKEN, WRONG_MODEL. Giữ nguyên recipe `PROPOSED`; dùng artifacts để duyệt geometry và thresholds trước khi bật bất kỳ production result hay PLC path nào.

---

## Hardware readiness update — 2026-11-04

### Evidence audit theo UID

Audit machine-readable nằm tại `.runtime/final_inspection_readiness/run-20261104T052153127213Z/real-session-audit.json`. `fully visible` nghĩa là Detection ROI PASS, toàn bộ parent bbox nằm trong Detection ROI và không chạm mép ảnh. `complete policy` còn đòi đủ 10 slot một-một, parent/pocket confidence ≥0.96, tolerance ≤0.015 và không ambiguity.

| Track / UID | Confirmed obs | Fully visible | Đủ 10 slot geometry | Complete policy | Parent evidence | Ambiguous |
|---|---:|---:|---:|---:|---|---:|
| T00001 / `1ec31cae…` | 66 | 21 | 0 | 0 | full 66/66 | 1 |
| T00002 / `68e73259…` | 75 | 18 | 0 | 0 | full 75/75 | 0 |
| T00003 / `7c2d1d4e…` | 59 | 2 | 0 | 0 | full 59/59 | 2 |
| T00005 / `24efa034…` | 67 | 19 | 0 | 0 | partial 67/67 | 1 |
| T00006 / `80dab394…` | 68 | 16 | 0 | 0 | full 68/68 | 6 |
| **Tổng** | **335** | **76** | **0** | **0** | — | **10** |

Parent class ổn định tuyệt đối trong từng confirmed UID. Parent confidence median lần lượt xấp xỉ 0.96, 0.95, 0.94, 0.96 và 0.96; min thấp 0.41–0.58 tại các vùng khó quan sát. Capture seconds và raw camera ticks tăng đơn điệu trong cả năm UID.

Per-slot coverage theo draft hiện tại được ghi đầy đủ trong JSON audit. Các điểm chính:

- T00001 chỉ phủ mạnh R1C1–R1C4; R2C1/R2C4/R2C5 không có hit trong tolerance.
- T00002 chủ yếu khớp R2C3; năm slot hàng trên gần như không có coverage.
- T00003 chỉ có một hit R1C3 và một hit R2C1.
- T00005 partial chủ yếu khớp R1C2/R1C3; không được buộc phải đủ layout nguyên vỉ.
- T00006 có pocket_wrong evidence đúng tolerance một lần tại R2C4, chưa đạt temporal confirmation và không chứng minh `WRONG_MODEL`.

Không slot nào có hai class cùng đạt temporal stability trong layout draft, nhưng điều này không làm recipe hợp lệ: **không có frame nào khớp đủ 10 slot**. Layout được đo từ session/product pose cũ và không đăng ký tốt với perspective/parent bbox của phiên 5 vỉ hiện tại.

### Diagnostic result sau guard review

Official vẫn là 5 `UNKNOWN`, `quality_valid=false`, `eligible_for_motion=false`. Diagnostic replay hiện cho 4 UNKNOWN và một proposed `BROKEN` cho T00005 vì có 13 frame partial-parent fully-visible, đủ confidence; quyết định này vẫn `NOT_APPROVED/NOT_FOR_MOTION`. Missing slots không biến thành `pocket_empty`. `pocket_wrong` chỉ là raw evidence cho đến khi operator duyệt semantics sản phẩm; draft hiện thiếu approval đó.

### Decision Gate proposal

Track history đo được chuyển động theo trục `Y`, hướng `-1` (lên ảnh): median velocity của năm UID từ -73.36 đến -55.20 px/s; 308 bước frame theo -Y và 22 bước jitter ngược chiều. Vùng candidate duy nhất có điểm fully-visible gần đường crossing cho cả năm UID là **Y=520…560 original pixels**.

- Axis/direction có bằng chứng: `axis=y`, `direction=-1`.
- Exact `coordinate_px`: **null, OPERATOR REVIEW REQUIRED**.
- Midpoint Y=540 chỉ dùng vẽ/kiểm thử offline, chưa phải production setting.
- Hysteresis review range 15–20 px dựa trên bước frame và jitter quan sát; exact value vẫn null.
- `max_gap_s` vẫn null cho đến khi operator review cadence/dropout tại gate.
- Offline scan Y=520/530/540/550/560 với hysteresis 5/10/15/20 tạo đúng một crossing cho mỗi confirmed UID; tentative T00004 không đi vào observation stream nên không finalize.
- Gate nay không arm/cross nếu timing không `WITHIN_HOST_AGE_LIMIT`, `freshness_valid!=true`, capture provenance thiếu hoặc clock ID đổi.

T00003 chỉ có hai fully-visible frames và không có đủ evidence window trước gate. Vì vậy candidate band phù hợp để **review crossing**, chưa đủ để chốt quality. Runtime gate tiếp tục `DISABLED`.

Annotated overlay: `.runtime/final_inspection_readiness/run-20261104T052153127213Z/decision-gate-candidate-overlay.png`. Đây là trajectory metadata vẽ lên ảnh conveyor cuối phiên, không phải năm vật cùng xuất hiện trong một frame. Proposal JSON: `decision-gate-proposal.json`; `runtime_enabled=false`.

Gate dùng pixel space 1280×960 nên không cần refit calibration BOARD. Điều này chỉ cho phép inspection crossing; calibration vẫn UNVALIDATED và không cấp MACHINE/TCP hoặc motion eligibility.

### Recipe còn thiếu trước approval

1. Product/model code do operator xác nhận và revision mới cho đúng pose/session 5 vỉ.
2. Slot centers/tolerance được đăng ký từ đủ các pose fully-visible, không chỉ một session OK cũ.
3. Ground truth theo UID cho hai OK, một MISSING, một BROKEN và một WRONG physical model.
4. Xác nhận class semantics: `pocket_wrong` có thật sự biểu thị wrong product/model hay chỉ anomaly pocket; không mặc định ánh xạ.
5. Threshold/conflict/occlusion policy được đo trên defect data; hiện chưa có accuracy/confusion matrix.
6. Broken-parent policy và điều kiện minimum fully-visible frames được operator duyệt riêng, không áp đủ 10 slots mù quáng.

### Exact 5-sample hardware checklist tại 500 mm/min

**Chuẩn bị, chưa chạy:**

1. Đánh dấu vật lý ngoài camera view theo thứ tự `GT-OK-A`, `GT-OK-B`, `GT-MISSING`, `GT-BROKEN`, `GT-WRONG-PHYSICAL`. Operator kiểm tra trực tiếp và ghi mô tả lỗi; YOLO không tạo ground truth.
2. Giữ recipe `PROPOSED`, calibration `UNVALIDATED`, encoder `UNSYNCHRONIZED`, PLC WRITE/Motion/dispatch false. Xác nhận Web hiển thị gate `DISABLED` hoặc cấu hình `PROPOSED` đã được operator ký duyệt riêng.
3. Chỉ chạy One-Click owner hiện tại từ PowerShell tại `D:\Blister_AI_System`:

   ```powershell
   .\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
   ```

   Chọn `LOCAL_REAL_READ_ONLY`; không mở Pylon Viewer hoặc một camera reader khác.
4. Screen-record Vision GUI + Web SCADA hoặc dùng camera ngoài. Không dùng camera Basler qua process thứ hai.

**Trong lượt chạy:**

5. Đặt conveyor setpoint 500 mm/min bằng quy trình máy đã được PLC/Motion specialist cho phép độc lập. Ghi timestamp bắt đầu và thứ tự đưa năm mẫu; giữ khoảng cách quan sát được để hai parent không chồng bbox. Không tự suy ra khoảng cách mm chưa đo.
6. Với từng mẫu, ghi UID đầu tiên khi CONFIRMED, Candidate ID, parent class và frame range. Tentative UID không được tính sản phẩm.
7. Quan sát UID giữ nguyên qua vùng Y=520…560. Nếu split/merge/ambiguous, đánh `FAIL/UNKNOWN`; không ghép UID thủ công.
8. Sau khi operator đã duyệt exact gate config trong một lượt riêng, xác nhận đúng một `DECISION_GATE_CROSSED` và một immutable finalization identity cho mỗi confirmed UID. Retry/restart phải giữ dedup identity; không có finalization thứ hai.
9. So sánh Web: LIVE pocket counts có thể dao động; FINAL INSPECTION phải khớp artifact về UID, evidence range, reason, recipe status, provenance và motion eligibility. Không so live count như kết quả cuối.
10. STOP bằng Launcher. Lưu Vision session, Canonical session, `quality_results.jsonl`, `quality_trace.jsonl`, `job_candidates.jsonl`, status history, screenshot/video và bảng operator review. Không xóa ledger/runtime history.

**Bảng nghiệm thu cho mỗi run:**

| Run | Order | Physical ground truth | Object UID | Candidate | Gate crosses | Final identities | Official / Diagnostic | Web match | Split/merge | PASS/FAIL/UNKNOWN |
|---|---:|---|---|---|---:|---:|---|---|---|---|
| 500-A | 1 | OK-A | | | | | UNKNOWN / | | | UNKNOWN |
| 500-A | 2 | OK-B | | | | | UNKNOWN / | | | UNKNOWN |
| 500-A | 3 | MISSING | | | | | UNKNOWN / | | | UNKNOWN |
| 500-A | 4 | BROKEN | | | | | UNKNOWN / | | | UNKNOWN |
| 500-A | 5 | WRONG-PHYSICAL | | | | | UNKNOWN / | | | UNKNOWN |

PASS cho tracking/gate cần đúng năm confirmed UID, năm Candidate, không tentative Candidate, không split/merge, mỗi UID đúng một crossing/final identity, Web khớp artifacts và mọi safety flag false. PASS quality chỉ được đánh sau recipe approval và ground-truth review; trước đó cột official phải là UNKNOWN.

### Blocker trước PLC Motion

- Exact gate coordinate/hysteresis/max gap chưa được operator duyệt.
- Current draft slot registration tạo 0 complete-policy frames.
- Recipe/product identity/class semantics chưa APPROVED; ground truth và accuracy chưa có.
- Representative image tại exact final frame chưa được persist; phiên hiện chỉ có metadata và ba rolling previews cuối.
- Calibration, BOARD→MACHINE/TCP, encoder-at-capture/timebase và PLC AUTO Executor contract chưa hợp lệ.
- Mailbox/source2/write/motion/dispatch vẫn khóa.

Regression hardware-readiness: project core 99 PASS/1 expected OpenCV skip; approved Vision environment 44 PASS; Dashboard DOM 97 PASS. Real replay COMPLETE: five official UNKNOWN, diagnostic labels four UNKNOWN + one BROKEN, zero quality-valid, zero motion-eligible, PLC write/motion false.

Regression hardware-readiness: project core 99 PASS/1 expected OpenCV skip; approved Vision environment 44 PASS; Dashboard DOM 97 PASS. Real replay COMPLETE: five official UNKNOWN, diagnostic labels four UNKNOWN + one BROKEN, zero quality-valid, zero motion-eligible, PLC write/motion false.

### Next operator action

Mở annotated overlay và xác nhận hoặc chỉnh **candidate band Y=520…560 cùng hướng -Y**; cung cấp một exact crossing line và hysteresis sau khi đối chiếu trực tiếp với Vision GUI. Chưa chạy 5-sample finalization trước khi bước review này hoàn tất.

---

## Slot registration correction from REAL evidence — 2026-11-04

### Root cause

Session `run-20261104T052153127213Z` lưu metadata detection nhưng không lưu ảnh đúng các frame inspection. Ba rolling preview Canonical còn lại là frame 3638/3643/3647, sau khi sản phẩm đã đi qua. Vì vậy **IMAGE NOT AVAILABLE** cho các frame dưới đây; overlay trajectory tổng hợp không được dùng như ảnh một frame.

Matcher cũ so trực tiếp mỗi tâm pocket trong parent-local space với các tâm recipe cố định và tolerance 0.015. Parent bbox thay đổi theo pose/perspective nên cả lưới 2×5 bị dịch, shear và scale có hệ thống. Frame 76 của T00001 có đủ 10 pocket nhưng matcher cố định chỉ nhận 3/10; frame 188 của T00002 nhận 0/10. Đây là lỗi mô hình đăng ký geometry, không phải thiếu pocket trong hai frame đó. T00003, T00005 và phần lớn T00006 còn có vấn đề detection count/confidence riêng, nên sửa registration không che YOLO dropout/extra detections.

Audit số đầy đủ: `.runtime/final_inspection_readiness/run-20261104T052153127213Z/affine-slot-prototype-audit.json`.

| UID / track | Fully visible | Pocket count ở frame visible | Fixed complete | Affine geometry | Policy-valid | Kết luận |
|---|---:|---|---:|---:|---:|---|
| `1ec31cae…` / T00001 | 21 | 10×20; 0×1 | 0 | 20 | 13 | Registration là blocker chính; 13 frame đủ toàn policy |
| `68e73259…` / T00002 | 18 | 10×18 | 0 | 18 | 4 | Registration là blocker chính; 14 frame còn thấp parent confidence |
| `7c2d1d4e…` / T00003 | 2 | 9×1; 11×1 | 0 | 0 | 0 | Dropout/extra + ambiguity; không đủ exact 10 |
| `24efa034…` / T00005 | 19 | 8×19 | 0 | 0 | 0 | Partial parent; không ép qua layout nguyên vỉ |
| `80dab394…` / T00006 | 16 | 10×6; 11×7; 12×2; 0×1 | 0 | 6 | 0 | Exact geometry có, nhưng pocket confidence/extra detections chặn policy |
| **Tổng** | **76** | **44 exact-10** | **0** | **44** | **17** | — |

Representative numerical evidence:

| UID | Frame | Parent | Pockets | Fixed matched / unmatched | Affine max residual | Duplicate | Invalid reason sau policy |
|---|---:|---|---:|---:|---:|---|---|
| `1ec31cae…` | 76 | full | 10 | 3 / 7 | 0.005333 | no | PASS |
| `68e73259…` | 188 | full | 10 | 0 / 10 | 0.003660 | no | PASS |
| `7c2d1d4e…` | 302 / 303 | full | 9 / 11 | 0 / 9; 0 / 11 | n/a | no | INCOMPLETE / EXTRA DETECTION; low confidence 1 / 2 |
| `24efa034…` | 410 | partial | 8 | 0 / 8 | n/a | no | INCOMPLETE intact-slot geometry; partial evidence handled separately |
| `80dab394…` | 510 | full | 10 | 0 / 10 | 0.004754 | no | LOW_POCKET_CONFIDENCE (2 pockets) |

Frame 76 per-slot residuals R1C1…R2C5 lần lượt: `0.002822, 0.000736, 0.002983, 0.005333, 0.005049, 0.005080, 0.004094, 0.004393, 0.001240, 0.004334`. Frame 188: `0.000384, 0.001574, 0.001082, 0.003660, 0.002618, 0.003619, 0.002059, 0.003226, 0.002593, 0.003106`. Tất cả nhỏ hơn tolerance gốc 0.015; tolerance không được tăng.

### Minimal correction và recipe revision

`vision/quality_decision.py` thêm policy tùy chọn `PARENT_LOCAL_AFFINE_2X5`. Policy chỉ chạy khi đúng 10 assigned pockets thuộc đúng một parent, tách đúng hai hàng 5+5 theo Y, sắp slot theo X trong từng hàng, fit affine có determinant dương và bắt buộc max residual ≤ tolerance hiện hữu. Thiếu detection vẫn là `INCOMPLETE_SLOT_VISIBILITY`; thừa detection là `EXTRA_OR_DUPLICATE_POCKET_DETECTIONS`; không chọn subset và không đổi missing thành empty. Old recipe không có policy mới nên tiếp tục dùng fixed matcher như trước.

Revision riêng `vision/config/product_recipes/blister_live_2x5_affine_proposed_20261104.json` giữ status `PROPOSED`, parent revision và canonical slot grid. Recipe gốc không bị ghi đè. `pocket_wrong` của revision này chỉ là `EVIDENCE_ONLY`; không tự suy ra WRONG_MODEL.

### Before/after replay trên cùng source hash

Source SHA-256: `a6e1b76227041e45e75f66de30f6cef7c093654d295450cb2aaaf1dbf09cceaf`.

| Metric | Fixed draft | Affine proposed |
|---|---:|---:|
| Frames / confirmed observations / UIDs | 3650 / 335 / 5 | 3650 / 335 / 5 |
| Geometry-complete frames đi qua toàn bộ engine guards | 0 | 22 (T1=13, T2=4, T6=5) |
| Policy-accepted frames | 0 | 17 (T1=13, T2=4) |
| Official result | 5 UNKNOWN | 5 UNKNOWN |
| Diagnostic | 4 UNKNOWN + 1 BROKEN | 2 OK + 2 UNKNOWN + 1 BROKEN |
| Quality-valid / motion-eligible | 0 / 0 | 0 / 0 |
| PLC write / motion | false / false | false / false |

T1 và T2 có stable `pocket_ok` evidence ở cả 10 slot. T3 không có exact-10 unambiguous frame. T5 có stable partial-parent evidence riêng và proposed BROKEN. T6 có 5 geometry-complete frames nhưng cả 5 bị low pocket confidence; raw `pocket_wrong` không có semantics đã duyệt. Không có physical ground truth nên accuracy và false-merge rate vẫn **NOT VERIFIED**. Cả năm UID giữ nguyên; correction không đổi tracker/fragmentation.

Artifacts replay: `fixed-replay-results/`, `affine-quality-results.jsonl/` và `affine-replay-validation.json` trong thư mục audit trên.

Offline regression: project environment 101 PASS, 1 expected OpenCV-path SKIP; approved Vision environment 44 PASS. Coverage gồm stable 2×5 dưới parent geometry changes, missing≠empty, extra/duplicate fail-closed, flicker/conflict, wrong semantics, partial/broken, one UID/one final, gate timing, Candidate/Gateway, Q2 Canonical, Q3 Pick Target, Q4 Conveyor Shadow và Milestone 2 Motion Shadow. Không test nào mở Camera/PLC hoặc phát write/motion/dispatch.

### Gate verdict

Giữ Y=540 và band Y=520…560 là candidate proposal, runtime vẫn `DISABLED`. T1/T2 đã có evidence đủ trước crossing; T5 có partial-parent evidence. T3 thiếu exact-10/unambiguous evidence và T6 thiếu confidence, nên gate tại band này chưa thể tạo đủ năm diagnostic classifications. Chưa có bằng chứng rằng dịch band sẽ sửa detection dropout/confidence; không đổi vị trí chỉ từ metadata hiện tại. Exact line, hysteresis và recipe vẫn cần operator approval.

### Next operator action

Chạy **một lượt read-only có screen recording hoặc camera ngoài** với năm mẫu đã đánh dấu ground truth, giữ band Y=520…560 và recipe affine ở `PROPOSED`; lưu exact-frame images quanh crossing để review T3/T6 và xác nhận topology/slot identity trước khi duyệt recipe hoặc bật gate runtime.
