# Vision Track ID Fragmentation — session 04/11/2026

## Kết luận bằng chứng

- **Root mechanism: PROVEN.** Tracker đang chạy đã mất association sau các khoảng không có parent detection 0.94–1.23 s. Bbox bị cắt ở mép ảnh đổi chiều cao mạnh nên generic recovery gate từ chối, hoặc track hết retention 1.20 s trước detection kế tiếp.
- **Physical equivalence: SUSPECTED.** Metadata chuyển động liên tục hỗ trợ mạnh ba chuỗi `T00001→T00002`, `T00004→T00005` và `T00005→T00007`, nhưng session không lưu ảnh/nhãn ground truth để chứng minh các cặp là cùng một vỉ vật lý.
- **CAL ROI không gây reset.** Cả bảy track có Detection ROI `PASS` và CAL ROI `REJECT`; tracker vẫn theo được 3–11 s bên ngoài CAL ROI. CAL ROI chỉ làm BOARD projection unavailable.
- Vision Standalone thực sự dùng `MultiObjectTracker` trong `vision/tracking.py`. Các sửa V1.5.3 về robust velocity, LOST/grace, parent duplicate deferral, nested-parent guard và expiry đều có trong runtime path.

Session Vision: `run-20261104T042333452846Z`; VisionSession `dfa58bc0-80e4-4e75-ad53-b73d149053d7`; generation `f828b993-86b4-4ce7-bd39-e7c823474230`. Session có 507 processed frames, capture 31.79 FPS, 291 parent observations, 7 confirmed IDs, 19 LOST transitions và 6 expiries. Canonical tương ứng là `run-20261104T042334097019Z`.

## Timeline theo ID

Tất cả tọa độ là pixel bbox center/size, timestamp là capture clock Basler cùng `clock_id`. Confidence là min–max trong đời track.

| ID | First → last frame; capture s | First center/size → last center/size | Class; confidence | LOST / expiry | Object UID → Candidate ID |
|---|---|---|---|---|---|
| T00001 | 128→136; 15.539570→16.546182 | (656.53,890.73)/(745.16,138.54) → (627.18,834.23)/(780.83,251.54) | full; .632892–.947081 | final LOST 137; expired 147/17.835904 | `f09cb351-cdb6-5a37-ac75-84d387141814` → `3645d0a1-e6a2-56d9-934f-1d027065457d` |
| T00002 | 144→212; 17.489881→25.888798 | (642.81,780.52)/(742.02,358.96) → (655.44,174.22)/(808.33,348.43) | full; .436862–.980435 | final LOST 213; expired 223/27.115606 | `1ea690a1-a923-559d-9852-498cdd0a122b` → `aff3cad8-1026-52c3-92b7-a9bd9e1def5b` |
| T00003 | 234→319; 28.656981→40.107191 | (645.06,893.74)/(782.55,132.52) → (656.32,118.40)/(795.60,236.80) | full; .414685–.977543 | intermittent recoveries; final expiry 329/41.365455 | `eb648544-f50c-5e62-8403-11ac21c38cb0` → `5025e7a1-f3de-565c-91c7-3826c9e82685` |
| T00004 | 337→345; 42.403524→43.378679 | (620.76,888.75)/(723.55,142.51) → (604.72,837.43)/(747.00,245.14) | full; .497361–.800449 | intermittent LOST 343; final LOST 346; expired 355/44.605487 | `591e49ca-7d62-50cd-9bae-c6d522384e93` → `4ee358f9-4336-5afd-88d3-6c31d68f1c8f` |
| T00005 | 355→419; 44.605487→52.658382 | (629.81,754.24)/(806.87,411.52) → (639.16,173.71)/(790.60,347.43) | full; .708752–.968471 | final LOST 420; expired 429/53.948103 | `e74b12b8-ba50-5217-8e58-9040f5258679` → `e4805468-c02e-589c-941a-2d417bcf0b99` |
| T00006 | 427→498; 53.664994→62.755957 | (674.15,773.85)/(803.37,372.29) → (609.66,112.10)/(654.63,224.20) | partial; .632174–.983040 | intermittent LOST; LOST at session stop, not expired | `c6e83d70-890a-5049-96fc-7efcc8f468ee` → `495b8da4-7bf3-5bba-9787-72e625c82e12` |
| T00007 | 427→429; 53.664994→53.948103 | (667.50,115.29)/(713.45,230.57) → (634.20,120.02)/(732.21,240.05) | partial; .708643–.860229 | LOST 430; expired 439/55.237825 | `33094dd1-b0ad-54fc-8ca8-f0b40a44d269` → `c08a0716-703d-5ca4-9d8c-9f92f5697860` |

Processing UTC first/last observations respectively: T1 04:23:49.579706→04:23:50.561293; T2 04:23:51.491516→04:23:59.893561; T3 04:24:02.669785→04:24:14.180571; T4 04:24:16.426509→04:24:17.410997; T5 04:24:18.614435→04:24:26.698278; T6 04:24:27.700272→04:24:36.744726; T7 04:24:27.700272→04:24:27.989670.

## Ba split cụ thể

| Suspected chain | Gap / missing processed frames | Position and shape evidence | Original decision |
|---|---|---|---|
| T00001→T00002 | frame136→144, 0.943699 s; frames137–143 không có matched parent | actual center gap 55.94 px; predicted gap 26.276 px; predicted IoU .666886; same BOTTOM edge; height ratio 1.4271 | old track còn LOST, chưa expired. Generic grace từ chối vì height ratio vượt 1/.75=1.3333 (`RECOVERY_GRACE_GEOMETRY`). T2 được tạo mới. |
| T00004→T00005 | frame345→355, 1.226808 s; frames346–354 không có matched parent | actual center gap 86.89 px; predicted gap 53.009 px; predicted IoU .531480; same BOTTOM edge; height ratio 1.6787 | retention cũ .9+.3=1.20 s hết trước detection mới 26.8 ms; T4 expired và T5 được tạo tại cùng frame355. |
| T00005→T00007 | frame419→427, 1.006612 s; frames420–426 không có matched parent | actual center gap 64.93 px; predicted gap 25.447 px; predicted IoU .598901; same TOP edge; height ratio .6637; full→partial | T5 vẫn LOST. Generic grace từ chối vì height ratio dưới .75; T7 được tạo mới. Frame427 đồng thời có T6 ở đáy ảnh, nên đây không phải blanket single-detection merge. |

## Phân loại nguyên nhân

- **A — YOLO parent dropout: PROVEN.** Mỗi split có 7–9 processed frames không có parent được match.
- **B — full/partial alternation: không phải nguyên nhân chung.** Hai split đầu giữ `blister_full`; tracker vốn class-agnostic. Split T5→T7 có đổi class nhưng gate fail là geometry.
- **C — duplicate parents: không có bằng chứng tại ba split.** V1.5.3 duplicate-parent resolver đang hoạt động.
- **D — Detection ROI filtering: không.** Parent hai phía split đều Detection ROI PASS.
- **E — CAL ROI reset: không.** CAL REJECT chỉ xóa BOARD projection; parent vẫn đi vào tracker.
- **F — association distance/size gate: PROVEN.** Predicted distance đều trong bounded edge gate mới; strict generic height-ratio gate từ chối T1/T5 và would reject T4 nếu retention được kéo dài.
- **G — expiry/recovery timing: PROVEN cho T4→T5.** Detection trở lại trễ hơn retention cũ 26.8 ms.
- **H — warmup/stall: không phải split trigger.** Warmup ở frame0; split đầu sau 15.5 s. Cadence inference thưa góp phần vào khoảng evidence nhưng không có stall reset.
- **I — timestamp discontinuity: không.** Capture timestamps tăng đơn điệu, cùng Basler clock.
- **J — tracker/session/generation reinit: không.** Một tracker, một session và một generation xuyên suốt.

## Targeted fix

`vision/tracking.py` thêm recovery riêng, mặc định tắt, chỉ áp dụng cho confirmed LOST track khi:

- có ít nhất ba observations để robust velocity tồn tại;
- bbox cũ và mới cùng chạm đúng một image edge;
- gap không quá `.9 + .45 = 1.35 s` trong Standalone;
- predicted distance không quá `.6 × 100 = 60 px`;
- predicted IoU ít nhất .50;
- displacement tiếp tục cùng hướng velocity;
- size ratio vẫn nằm trong main bound .5–2.0;
- existing mutual-nearest, ambiguity 8 px và one-to-one association đều PASS.

`vision/standalone_session.py` bật edge grace .45 s riêng cho Standalone và persist grace/gate ratio trong summary. Generic recovery .3 s, gate100, ambiguity8, max-size-ratio2, confirmation, expiry semantics và capture timestamps giữ nguyên. Successful recovery ghi `EDGE_CLIPPED_RECOVERY` với frame/track/gap/distance/IoU/shared edge/bbox để lần chạy thật sau có thể audit.

Trade-off: một vật khác xuất hiện gần cùng mép, cùng hướng, trong 1.35 s vẫn có rủi ro association nhầm. Direction, IoU, robust-velocity, mutual-nearest và ambiguity gates giảm rủi ro nhưng không thể đo false-merge rate nếu thiếu video/physical ground truth.

## Replay và regression

Deterministic replay dùng detection metadata đã lưu, không chạy lại YOLO:

| Metric | Original policy replay | Edge-clipped recovery |
|---|---:|---:|
| Confirmed IDs / new tracks | 7 / 7 | 4 / 4 |
| Expired tracks | 6 | 3 |
| LOST rows | 89 | 93 |
| Explicit edge recoveries | 0 | 3 (frames144,355,427) |
| Object UIDs / unique Candidates | 7 / 7 | 4 / 4 |
| Repeated observations deduplicated | 273 | 274 |
| Released jobs / PLC writes | 0 / false | 0 / false |

`LOST rows` tăng vì recovered identity được giữ ở trạng thái LOST trong bounded grace thay vì bị xóa rồi thay ID. Không có physical object count nên fragmentation accuracy và false-merge count là **NOT VERIFIED**; con số 4 chỉ là kết quả association hợp lý nhất theo metadata.

Focused regressions: 104/104 Vision tests PASS bằng approved `yolo_basler_env`; thêm 28/28 Candidate/Gateway tests PASS bằng project environment, tổng 132/132. Coverage gồm edge recovery mới, CAL/DET ROI continuity, short dropout, full/partial, first partial, sequential/nearby/crossing ambiguity, true expiry/re-entry, generation reset, timestamp reject, unlinked pockets, ObjectLedger/Candidate dedup và Standalone ownership. Không mở camera, PLC hoặc Launcher.

## Hardware check ngắn tiếp theo

Từ project root, operator chạy One-Click `LOCAL_REAL_READ_ONLY`, cho ít nhất 4 vỉ độc lập đi hết từ mép dưới qua mép trên trong 60–90 s, rồi STOP bình thường. Giữ một video/ảnh màn hình có timestamp và session directory. Acceptance tối thiểu: cùng vỉ không đổi UID qua CAL ROI/dropout ngắn; hai vỉ đồng thời/đi sát không bị gộp; artifact có `EDGE_CLIPPED_RECOVERY` khi recovery xảy ra; không duplicate Candidate; PLC write/motion/dispatch vẫn false. Cần đọc `frames.jsonl`, `object-events.jsonl`, `summary.json` và canonical `job_candidates.jsonl` của đúng session mới.
