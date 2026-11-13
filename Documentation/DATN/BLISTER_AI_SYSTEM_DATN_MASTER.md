# BLISTER AI SYSTEM — Master handoff cho báo cáo Đồ án tốt nghiệp

Mốc tổng hợp: 2026-10-23, repository `D:/Blister_AI_System`, HEAD `705ecff` cộng working tree chưa commit. Đây là hồ sơ kỹ thuật theo bằng chứng, không phải chứng nhận máy sẵn sàng chạy. Đọc cùng `DATN_EVIDENCE_MATRIX.csv` và `DATN_SOURCE_INDEX.md`; đường dẫn tương đối đều tính từ project root. Trong HANDOFF_PACKAGE, bản sao tài liệu giữ cấu trúc đường dẫn; raw BMP/video/model/database không đóng gói.

**Quy ước:** IMPLEMENTED = có source; OFFLINE_VERIFIED = đã kiểm thử/replay offline; HARDWARE_VERIFIED = có bằng chứng phần cứng trong phạm vi hẹp nêu rõ; OPERATOR_REPORTED = thông tin operator chưa tự kiểm log tương ứng; DESIGN_ONLY = thiết kế; PENDING = còn thiếu triển khai/nghiệm thu. Các nhãn có thể đồng thời áp dụng. HARDWARE_VERIFIED capture hoặc MC response không có nghĩa calibration/safety/flying pick đã đạt.

## 1. Tên đề tài đề xuất

Tiếng Việt: **Thiết kế và phát triển hệ thống kiểm tra, theo dõi và phân loại vỉ thuốc ứng dụng thị giác máy và PLC Mitsubishi**.
English: **Design and Development of a Machine-Vision and Mitsubishi PLC System for Blister Inspection, Tracking and Sorting**.
Đây là tên đề xuất để duyệt với giảng viên; tránh đưa “high-speed fully automatic” thành kết quả đã nghiệm thu.

## 2. Bối cảnh và lý do

Hệ thống hướng tới quan sát vỉ trên băng tải, nhận biết cấu trúc vỉ/hốc thuốc, theo dõi đối tượng và cung cấp dữ liệu cho PLC phân loại. Bài toán liên ngành gồm ảnh phản quang, hình học camera, liên kết đối tượng, thời gian truyền dữ liệu và motion. Động cơ nghiên cứu là tạo một chuỗi đo–xử lý–bàn giao có thể truy vết; chưa có khảo sát định lượng nhà máy hoặc thống kê kinh tế trong repo để khẳng định lợi ích năng suất/tỷ lệ lỗi.

## 3. Mục tiêu cuối cùng

Camera cố định đầu conveyor; PC Vision xác định vỉ/quality đã được kiểm chứng; theo dõi vị trí dựa trên camera và encoder; PLC thực hiện phân loại, XYZ/vacuum gắp vỉ lỗi đang di chuyển. Web SCADA giám sát; Standalone SIMPLE/FULL hỗ trợ AI TEST. Băng tải liên tục/flying pick là mục tiêu DESIGN_ONLY/PENDING, không phải kết quả vận hành tích hợp hiện tại.

## 4. Phạm vi và yêu cầu kỹ thuật

Ảnh gốc1280×960; một owner camera; giữ capture timestamp khác inference timestamp; xử lý queue hữu hạn; identity gồm session/generation/object UID; dữ liệu thiếu giữ UNKNOWN/null; không nâng ROI PASS thành quality OK. PLC quyết định realtime/interlock/motion, frontend dùng normalized API. Nguồn SIMULATION/REAL phải phân biệt. Product sensor hoãn; không giả tạo Product_ID cho frame. Chưa có dung sai pick, năng suất hoặc tỷ lệ lỗi nghiệm thu toàn máy được duyệt.

## 5. Kiến trúc phần cứng tổng thể

Theo baseline HW-R02 và handoff: Q33B, Q61P, Q04UDEHCPU, QY42P, QX42, QD75MH4; Basler acA1300-30gm lens8mm đặt cố định; XYZ và conveyor servo, đầu hút vacuum. Handoff mô tả QY42P XY0000, QX42 XY0040, QD75MH4 XY0080. Nguồn: SYSTEM_ARCHITECTURE, PLC handoff, log capture. Sơ đồ điện as-built, safety circuit, wiring/terminal và nameplate đầy đủ chưa có bằng chứng nghiệm thu trong lượt này.

```mermaid
flowchart LR
  Camera[Basler cố định] --> Vision[VisionSession: YOLO ROI Tracking]
  Encoder[Axis4 feedback D400/D401] --> Observe[Read-only diagnostic / dual recorder]
  Vision --> Draft[Object contract: quality UNKNOWN]
  Observe --> Sync[Clock association offline — PENDING real sync]
  Draft --> Test[Mailbox TEST simulator]
  Test -. approval còn thiếu .-> PLC[PLC DATA TEST]
  PLC -. scope tương lai .-> Motion[PLC AUTO Motion / XYZ vacuum]
  Web[Web SCADA] --- API[FastAPI + normalized model + PostgreSQL]
```

Đường nét đứt là phần chưa nghiệm thu, không biểu diễn kết nối LIVE đã mở.

## 6. PLC Q04UDEHCPU và QD75MH4

PLC hardware theo operator/handoff; MC read thật đã có log. QD75MH4 Start XY0080H, U8; Axis1/2/3=XYZ, Axis4=conveyor. Handoff GXW cũ 1,026,560bytes SHA256 `ddef4c389c11ae0a34bd2a1b293fd6506ec84a2e3a0d97e69a4696a1b4482570`; **GXW_LADDER_NOT_VERIFIED** vì chưa export Ladder bằng công cụ được hỗ trợ. Markdown có instruction nhưng không thay thế network GXW. Không gọi phần AUTO đó là an toàn hoặc đúng protocol.

## 7. Servo XYZ, conveyor và encoder

SYSTEM_ARCHITECTURE HW-R02 ghi amplifier XYZ MR-J4W3-444B; conveyor MR-J4-10B; motor X HF-KP23, Y chuỗi `HG-KRO53B` giữ đúng tài liệu, Z HG-KR13B, conveyor HG-KR13. Cần đối chiếu nameplate, không tự sửa tên Y. Hành trình/HOME/TCP/offset và calibration MACHINE chưa đủ bằng chứng.

Axis4 Md.101 U8\\G1150–G1151 mirror D400–D401, signed32 low/high,0.0001mm/raw theo cấu hình đã báo cáo. MC response/chiều T+ tăng,T− giảm có diagnostic; feedback servo khác displacement dây băng, lại khác displacement vỉ khi trượt. Thử dấu dây băng100/130mm là bằng chứng cục bộ, chưa là phép đo trượt vỉ. Source age, coherence hai word, competing writers và encoder epoch cần nghiệm thu.

## 8. Basler, YOLO26 và dataset

Basler serial22452240 trong recording,1280×960, khoảng31.79FPS capture. V0 một class `Blister`; V1 mapping source:0 blister_full,1 blister_partial,2 pocket_empty,3 pocket_ok,4 pocket_wrong. Model V1 dùng trong replay hash `46449a5a6dc1e55a914da3a5faecef8a2013fddc03459856409d5377ea6da321`, profile V1_BLISTER_POCKET, imgsz960/conf0.40 trong benchmark; model metadata training date2026-10-20, reference `/content/data.yaml`. **Dataset provenance UNVERIFIED**: chưa có số ảnh/split, quy trình nhãn, precision/recall/mAP hoặc độc lập testset đủ để báo cáo chất lượng model. Không suy luận từ tên thư mục Dataset(Fake) rằng toàn bộ ảnh đều synthetic; phải hỏi người train.

## 9. Vision pipeline 5 class

`run_vision.py` → Standalone Tkinter SIMPLE/FULL → `VisionSession` → source REPLAY REAL/BASLER LIVE → YOLO → normalize bbox original pixel → Detection ROI → calibration guards → MultiObjectTracker → ObjectLedger. Tái sử dụng BaslerBridge/offline analysis, không thêm engine riêng. Bbox tọa độ gốc do adapter xử lý kết quả YOLO, không lấy pixel letterbox làm gốc. Pocket gán khi toàn bbox nằm trong đúng một parent; UNASSIGNED/AMBIGUOUS không cộng vào vỉ tùy ý. Counts CURRENT FRAME, expected pockets TBD; UI màu/nhãn không phải quality decision.

## 10. Bốn kết quả phân loại

OK/MISSING/BROKEN/WRONG_MODEL là taxonomy nghiệp vụ và fixture TEST codes1..4; UNKNOWN=0. Dự kiến OK đi thẳng; ba NG tới ba box, nhưng routing thực chưa nghiệm thu. `pocket_ok` chỉ class hốc, không chứng minh cả vỉ OK. Recipe/expected slots, defect priority, temporal policy và tiêu chí quality chưa duyệt. Raw quality NOT_EVALUATED, object quality UNKNOWN/BLOCKED. Không được dùng simulator labels làm kết quả AI thật.

## 11. Tracking và Object UID

Tracker dùng pixel/capture time, gate100px và ambiguity guards; vận tốc median giúp giảm jitter. V1.5.3 đợi≥3observations trước dùng vận tốc, trì hoãn tiny nested-parent hypothesis; Standalone expiry0.9s và confirmed recovery grace0.3s có IoU/size chặt. Đây là lựa chọn thực nghiệm trong phạm vi footage, không bảo đảm mọi tốc độ/occlusion. UID phân biệt session/generation/track; RESET generation tránh tái dùng UID. UID khác Product_ID nghiệp vụ, event_sequence khác sequence transaction PLC.

S1/S2 V1.5.2 giữ một UID mỗi session. Hai vỉ V1.5.3 full replay3→2UID; cadence11FPS4→2,12FPS3→2. Hai vỉ thực nhìn thấy riêng; vỉB parent nhận muộn frame251 (~7.896s), chỉ44observations; không có positive crossing/near occlusion/full exit đủ để nghiệm thu. LIVE200mm/min vẫn3UID/2vỉ theo operator, cần ghi như hạn chế.

## 12. Calibration Pixel → BOARD → MACHINE/TCP

Tool `vision.calibration` intrinsics/plane/validate/predict/collect-controls có code và tests. Bảng A15×9 inner corners, pitchX6mm/Y7mm; B9×5 cùng pitch chữ nhật có chủ ý. Bản in mới được operator xác nhận; không trộn bộ cũ thu nhỏ/màn hình. Direct H lưu cùng setup/image size/version/ROI; K/distortion vẫn PROVISIONAL, không bắt buộc dùng K chưa ổn định.

Hệ BOARD: góc0 là gốc, +X tới góc1, +Y tới góc cols, đơn vịmm. `[x',y',w']ᵀ=H[u,v,1]ᵀ`, BOARD=(x'/w',y'/w'). Với H direct hiện dùng, không tự khử méo thêm lần nữa. Phải giữ camera/lens/focus/ROI và mặt phẳng; gốc phải được đăng ký lại nếu bảng di chuyển. Lens→mặt đo155mm là số operator đính chính, không phải chênh cao155mm hoặc bằng chứng accuracy.

P1 sáu physical controls: RMS0.640585mm,max0.886487mm,mean0.612919mm,coverage0.713587; thước1mm, DIAGNOSTIC ONLY, threshold cố ý1e-6mm nên VALIDATION_FAILED. Hold-out corners khác phép đo vật lý độc lập. P2 bboxcenter(614.454834,483.981995)→BOARD(44.561504,26.438453) là diagnostic, không PICK/TCP. BOARD→MACHINE cần≥3điểm không thẳng hàng ở hai hệ, controls độc lập, origin/hướng/handedness/TCP/Z/limits và tolerance duyệt. Calibration_valid=false,machine_ready=false.

## 13. Camera–encoder synchronization

Dual recorder ghi camera ticks/BlockID, host acquisition và MC request start/end; host perf_counter_ns bản mới giảm lượng tử hóa timer, không biến nó thành timestamp servo. Encoder_sync offline yêu cầu mapping clock rõ với validity interval/uncertainty, sample brackets/freshness/coherence/epoch, session/generation và real ROI/status. Thiếu bằng chứng trả UNSYNCHRONIZED, encoder_at_capture null, predicted_pick null. Correlation hình ảnh–encoder trong S1/S2 chỉ HOST_ARRIVAL_PROXY, không chứng minh sync.

Log23/10 delta−0.0471mm trong10s không dùng để đo đồng bộ. Operator giải thích chưa nạp đúng PLC, sau nạp lại encoder chạy; **OPERATOR_REPORTED**, chưa có log mới đủ để xác nhận mọi nguồn encoder. Không sửa lịch sử anomaly thành PASS.

## 14. MC Protocol và mailbox v2

Existing MC UDP Binary3E, read0401; codec write1401 chỉ dựng frame/offline. Endpoint192.168.0.10:5040 theo log/handoff, không hardcode vào frontend. TXD1000..1063(64word),ACKD1100..1115(16word), vẫn PENDING full allocation audit. uint16 little-endian, multiword low-first; CRC32 payload61word/ACK14word; COMMIT=(sequence%65535)+1 và publish cuối sau invalidate/body. UUID/session/generation/epoch/lease/count và full ACK validation bảo vệ transaction. Sender journal fsync, retry cùng sequence, unknown giữ pending; simulator không chứng minh Ladder thật.

## 15. AUTO DATA TEST và mục tiêu AUTO Pick & Place

DATA TEST chỉ RECEIVE→VALIDATE→SNAPSHOT→ACK/display, local TEST_READY riêng. Handoff cũ M26→M200/Y81 và D1010→D200→motion là BLOCKER theo Markdown, chưa verify GXW. PLC-owned epoch/lease/CRC/receipt/queue và motion isolation cần GX review. Python không có LIVE sender, chưa nghiệm thu MC WRITE. Fixed DataNo5 trong handoff không phải target động. Flying pick cần sync+MACHINE/TCP+motion planning+safety/servo acceptance riêng.

## 16. Web SCADA, backend và Digital Twin

Source FastAPI có auth/session/role, snapshot/status, events/alarms/history, reports, WebSocket realtime, observation/preview endpoints; dashboard HTML/CSS/JS có overview/preview/history/export. PostgreSQL và gateway logging có source. REAL observation preview S-V0.3 có báo cáo lịch sử, khác supervisory PLC LIVE.

`gateway/plc/factory.py` REAL raise configuration error; `vision/factory.py` REAL cũng chưa implement adapter trong business Gateway. Standalone Basler REAL đi theo đường riêng đã có, không đồng nghĩa Gateway quality/PLC REAL hoàn chỉnh. `dashboard/index.html` ghi **3D DIGITAL TWIN — DEFERRED**; chỉ placeholder, không có digital twin máy3D đã nghiệm thu. AI assistant source ở ai_agent hỗ trợ thông tin, không authority motion. Không chạy backend/database hay tuyên bố kiểm thử lại Web toàn bộ trong lượt này.

## 17. Quy trình mục tiêu từ cấp vỉ tới phân loại

Operator cấp vỉ → camera capture → detect parent/pockets → theo dõi UID → quality theo recipe đã nghiệm thu → associate encoder-at-capture → dự đoán vùng pick MACHINE/TCP → PC gửi verified result → PLC validate/interlock/queue → PLC motion/vacuum → xác nhận kết quả và logging. Hiện chỉ các đoạn capture/detect/ROI/tracking và diagnostic/offline contract có bằng chứng riêng; quality/sync/machine/realhandoff/motion còn PENDING. Không viết quy trình mục tiêu như một phép thử end-to-end đã hoàn thành.

## 18. Kết quả kiểm chứng đã có

| Kết quả | Evidence / giới hạn |
|---|---|
| S1/S2:319+319BMP; session2vỉ:320BMP | Đếm lại file và frames.jsonl; đây là capture thực, replay offline |
| Capture≈31.7898FPS | Camera ticks/BlockID trên recordings; không phải inference FPS |
| V1.5.1 CPU inference11.40/12.13FPS S1/S2 | real_replay_summary.json, gồm cold inference; warm13.11/12.22; wall6.67/7.55 |
| V1.5.2 CPU11.60/13.50FPS | verified-metrics.json; không ép mọi phiên thành11–12FPS |
| V1.5.2 S1 UID3→1; S2giữ1 | Replay/report; không exhaustive ground-truth ID annotation |
| V1.5.3 full3→2UID;11/12FPSđều2 | Real detections, cadence SIMULATED;112/122frame xử lý,208/198bỏ |
| LIVE200:2vỉ→3UID;500:4→4;1000:4→4 | OPERATOR_REPORTED; khoảng50–60mm; chưa có precision/recall/IDF1 hoặc mẫu thống kê đủ |
| P1 RMS0.640585mm/max0.886487mm | Sáu physical controls diagnostic, không machine acceptance |
| V1.6 101–104:4/4DELIVERED | Python SIMULATED_TEST, không real PLC ACK |
| V1.6.1 preflight33PASS/0FAIL/6BLOCKED | 31regression gates+vectors+frame checks; LIVE vẫnBLOCKED |
| Regression lượt này102PASS | 99existing+3preflight wrapper; wrapper có gọi lại31tests, không cộng thành test độc lập mới |

Các số liệu không đại diện năng suất phân loại hoàn chỉnh; chưa có cycle-time pick, miss-pick rate, quality confusion matrix hoặc throughput end-to-end.

## 19. Vấn đề và cách xử lý

- Bản in checkerboard sai kích thước/khác màn hình: tách dataset, xác nhận pitch6×7 thực, không ép RMS thấp; giữ intrinsics provisional.
- Preview/frame backlog: owner/worker và latest-frame policy; tách FPS/time semantics, không giả realtime.
- Jitter/clipping bbox và dropout: median velocity, ≥3observations, grace có guard; nested falseparent không tự tạoUID. Parent miss muộn vẫn là giới hạn model.
- Host timer cũ15.625ms: recorder mới perf_counter_ns; không sửa timestamps lịch sử hoặc công nhận clock sync tự động.
- Handoff echo ACK/TEST nối motion: review chặnLIVE, preflight, yêu cầu isolation và CRC/receipt thực. Không tự thay schema đang bàn giao PLC.

## 20. Các phần chưa hoàn thành/nghiệm thu

Quality Decision Engine/recipe; dataset test metrics; independent machine tolerance; BOARD→MACHINE/TCP; encoder coherence/freshness/reset/clock map/slip; real mailbox WRITE/ACK; fullGX/GOTaudit; AUTO motion/vacuum/flyingpick; DigitalTwin; ProductSensor; fullintegrationStandalone/Web normalizedtransport. Các permission/parameters và safety as-built phải có chủ sở hữu phê duyệt.

## 21. Roadmap còn lại

Ưu tiên nhận GXW+export mới → audit isolation/map/CRC/compile → GXsimulationnegative tests → approval riêng cho guardedPCWRITE DATA TEST → giữ AUTO Motion khóa. Song song hoàn thiện recipe/dataset metrics, tracking real gần/raROI, calibrationMACHINE/TCP và syncuncertainty. Chỉ sau đó mới thiết kế/kiểm chứng pick tĩnh rồi movingpick trong phạm vi được duyệt. Không đưa ngày hoàn thành hoặc tiêu chí sai số không có người duyệt.

## 22. Cấu trúc chương DATN đề xuất

1.Tổng quan bài toán, phạm vi và mục tiêu. 2.Cơ sở camera/YOLO/PLC/coordinates/time/communication. 3.Thiết kế phần cứng, kiến trúc và safety boundaries. 4.Triển khai Vision, calibration/tracking, SCADA và mailbox. 5.Thực nghiệm có dataset/setup/metric/evidence phân tầng, kết quả lỗi/hạn chế. 6.Kết luận phần đạt, phần chưa nghiệm thu và hướng phát triển. Phụ lục: protocol80word, readinesschecklist, evidence matrix, sourceindex. Viết lý thuyết cần tài liệu học thuật/manual nguồn gốc riêng, không lấy code làm tài liệu khoa học duy nhất.

## 23. Nguồn tham chiếu và chỉ dẫn cho chat viết báo cáo

Source Index liệt kê theo chương, trạng thái và path; Evidence Matrix là claim→evidence→limitation. Ưu tiên source/log hiện tại hơn báo cáo lịch sử. SYSTEM_ARCHITECTURE có phần VisionPro và trạng thái REAL cũ; ELECTRICAL_ARCHITECTURE còn QD77MS4 legacy, **không dùng thay QD75MH4 hiện tại**. Gói chứa các tài liệu cũ để truy vết, không hợp nhất mọi câu “PASS” thành nghiệm thu toàn máy.

Giữ nguyên OPERATOR_REPORTED, PROVISIONAL, NOT_EVALUATED, UNKNOWN và BLOCKED khi viết. Không suy ra quality từ class/confidence, identity accuracy từ sốUID, motion accuracy từ encoder response hoặc machine calibration từ fitRMS. Không tạo số liệu còn thiếu. Có thể trích các kết quả trong bảng18 với ngày/session và giới hạn kèm theo; cần bổ sung sơ đồ điện as-built, thông số cơ khí/TCP, cấu hìnhPC, bộ dữ liệu/train metrics, GXexports/GOT và logLIVE tương ứng trước khi viết phần nghiệm thu toàn hệ thống.
