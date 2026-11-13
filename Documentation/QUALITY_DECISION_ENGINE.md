# Quality Decision Engine — offline validation

Follow-up Product Recipe draft và REAL ground-truth workflow: `Documentation/PRODUCT_RECIPE_V1_DRAFT.md`.

Ngày: 2026-10-29. Phạm vi: evidence Vision đã lưu và Python Gateway offline. Không camera, PLC, GXW, motion, model, calibration, ROI hoặc tracker bị thay đổi.

## Audit baseline

Nguồn hiện có đã được giữ và tái sử dụng:

- `vision/model_profiles.py`: schema năm class và parent/pocket ownership bằng full bbox trong đúng một parent.
- `vision/tracking.py`: Object UID, CONFIRMED/TENTATIVE/LOST, duplicate-parent ambiguity và recovery.
- `vision/object_contract.py`: temporal evidence theo Object UID; các khóa `RECIPE_NOT_APPROVED`, `POCKET_SLOTS_NOT_REGISTERED`, `CLASS_MAPPING_NOT_APPROVED`, `TEMPORAL_POLICY_NOT_APPROVED`.
- `vision/job_observation.py`: chỉ phát current CONFIRMED observation, kiểm tra session/generation/UID, parent/pocket ownership và provenance.
- `gateway/job_candidates.py` và `gateway/job_gateway.py`: Candidate bất biến, lifecycle/queue fail-closed, V2 source2 chưa được duyệt.

Không tìm thấy recipe sản phẩm đã được duyệt có revision, expected pocket count, vị trí slot, confidence threshold và temporal policy. `model_info.expected_pockets=null`, `recipe_status=TBD`, `quality_mapping=UNVERIFIED`. Vì vậy mọi dữ liệu thật vẫn `UNKNOWN`; 10 pocket detection trong một frame không tự xác nhận 10 registered slots.

## Source và quy tắc kiểm tra được

`vision/quality_decision.py` thêm contract `vision-quality-recipe/v1` và `vision-quality-result/v1`. Recipe chỉ được nạp khi `approval_status=APPROVED`, có danh sách tâm slot chuẩn hóa, expected count khớp số slot, ngưỡng confidence/vị trí và tối thiểu hai frame nhất quán.

| Evidence | Quyết định chỉ khi recipe và temporal rule đạt |
|---|---|
| Mọi registered slot là `pocket_ok` | `OK=1` |
| Ít nhất một registered slot có `pocket_empty` rõ ràng | `MISSING=2` |
| Parent `blister_partial` fully-visible và ổn định | `BROKEN=3`; không buộc qua layout 10 slot của vỉ nguyên |
| Registered slot có `pocket_wrong` rõ ràng | Chỉ là evidence; chỉ thành `WRONG_MODEL=4` khi recipe APPROVED xác nhận semantics này |
| Thiếu recipe/slot, thiếu visibility, low confidence, ambiguity hoặc evidence xung đột | `UNKNOWN=0`, invalid |

Matching là một-một theo tâm pocket chuẩn hóa trong bbox parent. Pocket ngoài tolerance hoặc hai detection vào cùng slot làm frame bị loại. Frame có unresolved parent, ambiguous/unlinked pocket hoặc partial ROI không được dùng. Slot không thấy chỉ là thiếu chứng cứ; không biến thành `MISSING`. `blister_full` không tạo `OK`. Hai loại lỗi ổn định đồng thời không có priority đã duyệt nên trả `UNKNOWN`. Engine chỉ commit một final result cho mỗi session/generation/Object UID; evidence đến sau không đổi kết quả.

Revision proposed ngày 04/11/2026 bổ sung một policy registration tùy chọn cho đúng topology 2×5: `PARENT_LOCAL_AFFINE_2X5`. Policy yêu cầu chính xác 10 pocket đã thuộc về cùng parent, hai hàng tách được, thứ tự trái→phải ổn định, affine không lật hướng và residual không vượt tolerance recipe hiện hữu. Nó không tăng tolerance, không chọn subset khi có detection thừa và không biến detection thiếu thành pocket empty. Recipe không khai báo policy vẫn dùng fixed parent-normalized matcher. Chi tiết REAL replay nằm trong `Documentation/VISION_FINAL_INSPECTION_DECISION.md`; revision vẫn PROPOSED và không cấp production quality/motion.

Từ hardware-readiness review 04/11/2026, production recipe ánh xạ `pocket_wrong` sang `WRONG_MODEL` còn phải có `class_semantics.pocket_wrong=WRONG_MODEL_OPERATOR_VALIDATED`; approval chung không được dùng để ngầm suy ra semantics. Decision Gate cũng chỉ arm/cross khi capture provenance hợp lệ và timing có `WITHIN_HOST_AGE_LIMIT`/`freshness_valid=true`; timebase đổi hoặc timing unknown giữ gate không phát event.

`QualityResult` chứa full identity, code/label/validity, confidence hỗ trợ, raw/accepted/rejected temporal evidence, recipe id/revision, capture-clock decision timestamp, rejection reason và motion gates. `attach_quality_result()` tạo view mới và giữ nguyên Candidate Phase09B.3. `OfflineJobGateway.ingest_quality_result()` ghi result hợp lệ vào lifecycle rồi vẫn chuyển `INELIGIBLE` vì MACHINE/TCP, encoder sync và source2 chưa duyệt; result UNKNOWN giữ state CANDIDATE/BLOCKED. Không enqueue hoặc gọi Mailbox.

## Kết quả trên dữ liệu thật

Exporter `scripts/quality_decisions.py` đã đọc lại 1,265 frame, 1,116 confirmed observations và tạo đúng 5 result cho 5 Object UID. Các con số pocket dưới đây là số detection occurrence qua nhiều frame, không phải số pocket vật lý hoặc ground truth.

| Run / UID | Obs | Parent full/partial | Pocket ok/empty/wrong occurrences | Parent confidence min–max | Kết quả |
|---|---:|---:|---:|---:|---|
| LIVE `2885404e-5836-5543-a0a5-6941908293f3` |305|305/0|3050/0/0|0.964918–0.968525|UNKNOWN|
| Replay1 `f0aa59d6-47ce-51f0-bf21-0c13ad1d20fe` |175|128/47|910/0/0|0.409601–0.965913|UNKNOWN|
| Replay2 `d10ec296-f3e7-580a-add1-81bfe928838f` |274|254/20|2720/0/0|0.442208–0.974992|UNKNOWN|
| Replay3 `d781ba28-5be8-5179-a857-7b2e30b95624` |319|317/2|3145/1/0|0.543984–0.982240|UNKNOWN|
| Replay3 `b4ec4d78-be60-5fb0-b51e-895d419eb2ad` |43|0/43|348/0/0|0.409415–0.907616|UNKNOWN|

Ví dụ LIVE ở `.runtime/quality_decision/final/live/quality_result_example.json`: `class_code=0`, `quality_valid=false`, `recipe_revision=null`, `rejection_reason=RECIPE_NOT_APPROVED`, `eligible_for_motion=false`. Dù LIVE có 305 frame cùng parent full và 3,050 pocket_ok occurrences, không có registered slots/recipe/ground truth nên không kết luận OK. Một pocket_empty occurrence ở Replay3 cũng không đủ để kết luận MISSING.

Mỗi run có `quality_results.jsonl`, `quality_result_example.json`, `quality_trace.jsonl`, `candidate_quality_views.jsonl` và `validation_report.json` dưới `.runtime/quality_decision/final/`.

## Kiểm thử và giới hạn

- 195/195 relevant project tests PASS, gồm Quality Engine, Candidate/Gateway, timing, Observation, Vision V1.4–V1.5.3 và Mailbox simulator.
- 22/22 official Phase09A/bridge handoff tests PASS. Tổng relevant: 217 PASS, 0 FAIL.
- Synthetic tests kiểm chứng OK/MISSING/BROKEN/WRONG_MODEL, missing/occluded slot, ambiguity, low confidence, duplicate slot, conflicting defects, immutable final result và Gateway motion lock. Chúng không phải dữ liệu thật và không chứng minh accuracy.
- Bốn run thật không có ground-truth annotation; accuracy là `NOT_MEASURED`.
- Full repository discovery không phải một môi trường thống nhất: project venv thiếu OpenCV/Pillow, YOLO env thiếu FastAPI/PostgreSQL dependencies. Việc này không đổi kết quả 217 test liên quan chạy trong đúng môi trường.

Lệnh offline từ PowerShell tại `D:\Blister_AI_System`:

```powershell
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m scripts.quality_decisions --frames '.runtime\phase09b_live_observations\run-20261029T055358685286Z\vision\run-20261029T055403741626Z\frames.jsonl' --candidates '.runtime\phase09b3\final\live\job_candidates.jsonl' --output '.runtime\quality_decision\operator-review'
```

Kết quả mong đợi hiện tại: COMPLETE, 307 frames, 305 observations, 1 UID/result, UNKNOWN1, quality_valid0, eligible_for_motion0, PLC write false.

## Dữ liệu còn thiếu và bước nghiệm thu

Cần một package recipe duy nhất cho đúng product/model gồm revision được operator duyệt, expected pocket count, tâm từng slot chuẩn hóa, tolerance, confidence threshold, số frame nhất quán, quy tắc visibility/occlusion, policy cho evidence xung đột và tập video/ảnh lỗi thật được gán nhãn theo Object UID (OK, missing, broken, wrong model, occluded/ambiguous). Sau đó chạy engine trên tập có ground truth, lập confusion matrix theo Object UID và duyệt threshold; trước bước này không công bố accuracy hoặc mở motion.
