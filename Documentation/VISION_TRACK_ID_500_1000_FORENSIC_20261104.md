# REAL video forensic — Track ID at operator setpoints 500 vs 1000 mm/min

Ngày audit: 2026-11-04. Phạm vi chỉ đọc video/session đã lưu; không mở Camera, PLC, Launcher, không sửa tracker/model/ROI/calibration và không phát write/motion/dispatch.

## Correlation và giới hạn bằng chứng

Video mới: `D:\Blister_AI_System\BLISTER FLOW • Vision Standalone V1.4 • AI TEST 2026-11-04 18-22-41.mp4`, 57,478,673 bytes, 1920×992, 1,431 frames, 30.7555 FPS, 46.5283 s. Đây là screen recording Vision Standalone. Tại video 8.46 s, GUI hiển thị đúng session frame 156, T00001, UID `c5a7a4be-...`; các giá trị khớp `run-20261104T112224662242Z`. Vì vậy correlation video↔session 1000 là PROVEN.

Ứng viên 500 gần trước video là `run-20261104T111323547793Z`. Thứ tự thời gian và mô tả operator phù hợp, nhưng setpoint không được ghi trong summary/frame contract và không có video 500 tương ứng trong project root, `.runtime` hoặc các đường dẫn video được tài liệu khai báo. Correlation speed label 500 vì vậy là PARTIAL; mọi liên kết “cùng vỉ vật lý” của lượt này chỉ là SUSPECTED từ geometry/time, không được nâng thành ground truth.

Cả hai session dùng model profile `V1_BLISTER_POCKET`, SHA-256 `46449a5a...da321`, inference confidence `.40`, image 1280×960, Detection ROI `proposal-20261021-01` `[95,110,1210,958]`, expiry `.9 s`, recovery `.3 s`, edge recovery `.45 s`, edge gate ratio `.6`, gate 100 px, size ratio 2.0 và confirm hits 2. Session behavior có `EDGE_CLIPPED_RECOVERY`, chứng minh source edge recovery mới đang chạy. Source hash lịch sử không được persist; current `vision/tracking.py` hash `BF81F643...034E34` không được dùng như attestation ngược thời gian.

## Video 1000: physical blister ↔ Track IDs

Screen recording cho thấy đúng năm vỉ vật lý tuần tự. Không có hai vỉ chồng nhau tại các event được xem.

| Physical order | Video evidence | Track IDs | Confirmed IDs | Kết luận |
|---|---|---|---:|---|
| P1 | khoảng 6.6–11.7 s | T00001 | 1 | Một identity; full, một edge frame đổi partial |
| P2 | khoảng 17.1–22.7 s | T00002 | 1 | Một identity; edge recovery frame208 PASS |
| P3 | khoảng 24.8–30.4 s | T00003 | 1 | Một identity |
| P4 partial | khoảng 32.5–37.1 s | T00004 → T00005 | 1 | SAME PHYSICAL PROVEN bởi video continuity; T00005 chỉ tentative một frame, không Candidate |
| P5 | khoảng 38.8–44.5 s | T00006 + T00007 | 1 | Video chỉ có một vỉ; T00007 là one-frame small/nested false parent hypothesis, không phải whole-blister merge và không Candidate |

Artifacts hình: `.runtime/track_id_forensic_20261104/video-contact-sheet.jpg` và `video-30-45s-camera-sheet.jpg`. Các ảnh là frame thật từ screen recording; không phải raw Basler frame. Raw exact-frame image của session 500 không tồn tại: `IMAGE NOT AVAILABLE`.

### Event P4: confirmed partial T00004 tạo tentative T00005

- T00004 UID `7f600aaf-...`, last observed frame299 / capture 51.494487 s, bbox `[248.964,0,1021.274,404.665]`.
- T00005 UID `b2a0d887-...`, first/new frame304 / 52.469642 s, bbox `[278.968,0,968.055,222.469]`.
- Gap `0.975155 s`; both touch TOP; predicted distance `5.928 px`; size ratios `[0.8922,0.5498]`; motion continues; predicted IoU `0.490520`.
- Edge recovery requires IoU `>=0.50`. It missed by `0.009480`, so diagnostic is `NO_GATED_CANDIDATE / RECOVERY_GRACE_GEOMETRY`; tracker created T00005. T00005 never confirmed and expired after `.943699 s`. No duplicate Candidate.

### Event P5: T00007 is a false parent hypothesis

T00006 begins frame313. At frame314 YOLO also emits a small `blister_full` bbox `[605.365,824.630,722.735,960]` inside the same physical blister shown by video. Because bottom clipping makes its visible height more than half the large parent height, the current nested-parent suppression does not defer it. On the next frame the nearest whole-parent bbox has size ratios `[6.54,1.87]`, so association correctly rejects it. T00007 stays tentative and produces no Candidate.

## 500 candidate session: geometric lineage only

Assuming the operator timeline identifies this as the 500 run, five confirmed IDs/Candidates exist. Two additional tentative IDs explain the GUI `New=7` without producing duplicate jobs.

| Suspected physical order | Track IDs | Evidence | Status |
|---|---|---|---|
| P1 | T00001 → T00002 | Same TOP edge; gap 1.352635 s; predicted distance 36.48 px; IoU .62564; size `.999/.673`; motion continues | SAME PHYSICAL SUSPECTED; no 500 video |
| P2 | T00003 → T00004 | T00003 only two tentative observations at bottom; 1.447 s to T00004 continuing upward | SAME PHYSICAL SUSPECTED; no 500 video |
| P3 | T00005 | One confirmed identity; one edge recovery PASS | Metadata-consistent distinct blister |
| P4 | T00006 | One confirmed identity | Metadata-consistent distinct blister |
| P5 | T00007 | One confirmed identity; partial/full switching | Metadata-consistent distinct blister |

T00001→T00002 is the strongest source-level event. The confirmed edge track retention is exactly `1.35 s`; the next sample arrives at `1.352635 s`, only `2.635 ms` late. Expiry runs before association, so otherwise-passing same-edge geometry is never evaluated and a new tentative ID is allocated. T00002 never confirms. T00003 is tentative, has only two observations, expires at the conservative `.9 s` horizon and cannot use confirmed-edge recovery; T00004 later becomes the sole confirmed Candidate for that suspected physical item.

## 500 versus 1000

The values 500/1000 are operator setpoints, not measured belt speed.

| Metric | 500 candidate | 1000 proven video session |
|---|---:|---:|
| Physical blisters with video ground truth | 0 | 5 |
| Confirmed IDs / Candidates | 5 / 5 | 5 / 5 |
| All allocated IDs | 7 | 7 |
| Confirmed split count | 0 from artifacts; physical mapping NOT VERIFIED | 0 |
| Tentative extra IDs | 2 | 2 |
| False merge | NOT VERIFIED; no metadata evidence | 0 in video window |
| Product passage window | 58.98 s | 37.12 s |
| Median approximate time/FOV per physical item | 10.51 s | 5.10 s |
| LOST transitions | 18 | 12 |
| Within-track dropout gaps | 11; avg .518 s, max 1.290 s | 5; avg .686 s, max 1.007 s |
| Edge recoveries | 1 | 1 |
| Detection ROI excluded / accepted+excluded | 15/338 = 4.44% | 11/135 = 8.15% |
| Accepted-parent frame fraction in product window | 322/428 = 75.23% | 122/194 = 62.89% |
| Processing cadence in product window | 7.24 FPS | 5.20 FPS |
| Inference ms avg / p95 / max in product window | 121.36 / 146.44 / 182.91 | 171.17 / 205.65 / 233.85 |
| Capture timestamp gap max in product window | 188.74 ms | 251.65 ms |
| Full/partial class switches | T5:1; T7:5 | T1:1; P4 stays partial |

The slower run keeps each item in view roughly twice as long and produces more LOST transitions/dropout episodes. This supports the operator hypothesis that longer residence creates more opportunities for dropout. It does **not** prove more total fragmentation in this single pair: both runs allocate seven IDs and five Candidates. The specific first-blister tentative fragment occurs only in the 500 candidate; the partial-blister tentative fragment occurs in the 1000 video.

Inference is not the cause of the 500 event. Its 2.65 s maximum is frame0 warmup, before products. During product passage, 500 inference/cadence is better than 1000. There is no generation reset or timestamp discontinuity inside either product window.

## Module attribution

- **YOLO parent continuity:** trigger. Intermittent/malformed parent boxes at image edges create the gaps and small nested hypothesis.
- **Tracker time/edge gates:** determines whether the trigger becomes a new ID. Proven cases are the 1.35 s hard retention boundary at 500-candidate metadata and full clipped-bbox IoU `.49052 < .50` at 1000.
- **Detection ROI:** runs before tracker and can remove a parent whose center is outside the ROI, but its rejection rate is higher at 1000; it does not explain a 500-only increase.
- **CAL ROI / Direct Homography:** not an identity filter. Both sessions retain tracks through many `CAL ROI REJECT` frames. Homography only supplies provisional board projection; it does not reset tracker or generation.
- **Affine slot registration / Final Inspection:** downstream of tracking and cannot allocate/reset IDs. No regression path found.
- **Edge recovery patch:** active and helpful. Deterministic replay with edge recovery off gives 8 new/6 confirmed; actual config gives 7 new/5 confirmed in both runs. It removed one confirmed duplicate per run rather than causing fragmentation.
- **Candidate dedup:** exactly five Candidate records in each Canonical session; tentative T00002/T00003 at 500 and T00005/T00007 at 1000 emitted none. PLC write and motion remain false.

## Conclusion and minimal next work

Overall root cause status: **PARTIAL**. The 1000 partial split is PROVEN from video and source gates. The precise 500 source boundary is measured, but SAME PHYSICAL BLISTER and the 500 session label are not fully proven because no synchronized 500 video/raw frame evidence exists.

No code patch is applied. If a synchronized 500 capture proves T00001→T00002 is the same item, the single minimal fix to test is: for a **confirmed shared-edge track only**, attempt current-frame edge association before expiry with at most one measured processed-frame cadence allowance; retain distance, size, motion, mutual-nearest and ambiguity gates. This avoids a global retention increase and directly addresses the 2.635 ms sampling-boundary miss. False-merge tests with two close blisters are mandatory before adoption.

### Next operator action

Repeat one 500 mm/min read-only run with the same five marked blisters and a screen recording that includes GUI frame/Track ID, while preserving the Vision/Canonical folders. This is the only missing evidence needed to confirm or reject the proposed sampling-boundary fix.
