# Source2 / Phase12 bridge — review gửi PLC specialist

2026-10-29. **PROPOSAL ONLY. Không đổi protocol, codec, địa chỉ, GXW/Ladder hoặc parameters trong task này.** Các đề nghị dưới đây chưa được PLC chấp thuận; Python model không thay cho GX Simulator2.

## Candidate → Gateway: interface hiện tại

Input: `blister-job-candidate/09B.3-v1` từ adapter đã pin Phase09A source. `gateway_admission(candidate)` trả BLOCKED, enqueue_allowed=false, giữ source, không cấp protocol_seq hoặc gọi Sender. Bản ghi có quality/class/geometry/clock evidence để review, không phải `encode_record` TEST input. Cả5real Candidates đã thử trực tiếp hàm encoder hiện có và đều bị từ chối trước tạo payload. Không tạo codec MC khác.

V2 giữ nguyên magic0xB116/version2/TEST1/source1, CRC và flags. Source2 hiện không nhận. Source REAL_LIVE không được rename thành SIMULATED_TEST; replay cũng không thành source2. TEST suite dùng fixture độc lập từ scripts.result_handoff_demo, UUID namespace SIMULATED-V16, không lấy UID hoặc tọa độ thực thay vào fixture.

## Đề xuất migration versioned cần quyết định

1. Giữ nguyên V2 TEST implementation và golden101–104. Tạo **protocol V3 đề xuất**, capability/schema manifest mới do cả PC/PLC review; từ chối peer/version không khớp. Không “enable source2” bằng thay riêng offset3 hoặc bỏ validator. Khi chưa approved manifest + test vectors + GX build, Gateway không có encoder source2.
2. Phạm vi V3 đợt đầu: **source2 REAL_LIVE observation data only**, không tự động motion khi receipt accepted. Source1 TEST tách biệt; REAL_REPLAY chỉ lưu PC. Unknown quality/coordinates/encoder được biểu diễn missing + validity=false; không giả định0 là giá trị thật. Định nghĩa status `ACCEPTED_OBSERVATION` khác `ACCEPTED_TEST`, `JOB_STAGED`, `JOB_DONE`, `MOTION_DONE_VERIFIED`; mã wire cụ thể phải đưa vào manifest được duyệt, không dùng lại ACK1 với nghĩa mới.
3. Logical payload V3 tối thiểu: session/generation/object UUID128, Candidate ID/version, evidence revision/digest; raw YOLO label/confidence chỉ là evidence; final class enum0UNKNOWN/1OK/2MISSING/3BROKEN/4WRONG_MODEL với quality validity/reason/decision revision riêng. `class_code=null` của Candidate không tự biến thành OK; nếu quy ước wire UNKNOWN0 thì phải kèm validityfalse. Recipe/temporal acceptance cần version, không có trong09A.
4. Geometry: BOARD và MACHINE/TCP riêng; signed32 scaled0.001mm chỉ được dùng sau chốt range/rounding/overflow/TCP/frame/calibration revision. Candidate world_mm null không có mapping số hợp lệ. Không copy center pixel hoặc Direct demo100/50. `encoder_count_at_capture` là **count**, còn V2 offsets14–15 là scaled position0.0001mm/raw: cần trường count/units/type và signedness được xác nhận hoặc conversion revision riêng; không copy trực tiếp. Không lấy host handoff ns offsets40–43 thay camera capture ticks.
5. Timing: camera ticks uint64, frequency, camera clock identity; host arrival + clock session identity, processing end, capture→encoder mapping revision/uncertainty và dispatch deadline/age policy. PLC không trực tiếp so sánh host monotonic với clock PLC. PC kiểm tra age lại khi publish; PLC cần hợp đồng validity window/clock conversion riêng. STALE/TIMING_UNKNOWN chặn Job release; historical data có thể lưu diagnostic nhưng không nằm trong execution queue.
6. Payload hiện64word không chứa đầy đủ metadata trên. Chốt layout **mới/extension có version, length, toàn bộ CRC coverage và transaction binding** sau Xref/HMI/refresh audit; không tự chiếm D1060 hoặc staging chưa cấp quyền. V3 vẫn dùng duy nhất MC transport hiện có sau review allowlist/layout; không thêm MC client. Bản này chưa chốt địa chỉ extension, do thiếu ownership proof và PLC decision.
7. Bước release/execution là contract tách khỏi observation admission: chỉ final quality valid + accepted MACHINE/TCP + encoder sync + current freshness + execution interlock/ownership mới có thể xét release. PC lưu durable UNIQUE(session,generation,uid), Candidate revision immutable, seq32/epoch/lease/CRC allocation journal riêng. ID Candidate UUID không rút xuống uint16; PLC cần handle registry chống collision/wrap và giữ full identity để reconcile.
8. Receipt và execution capacity riêng, không ACK enqueue rồi drop khi BUSY/full. Response có nhận dữ liệu/đã reserve queue/active/done/fault khác nhau. Retry network giữ transaction; reconnect/epoch reset UNKNOWN yêu cầu reconcile, không tự retry motion. TEST không chạm outputs/QD75.

Review migration cần trả về: approved manifest/version/enums/layout/units/owners; vectors positive/negative cho source2 và unknown/stale/overflow/epoch/reset; test conflict UUID/seq/CRC; compile + GX trace matching identity accepted→staged→active→class-specific done, không motion với invalid/TEST. PC sau đó mới sửa `result_mailbox` trong cùng transport và simulator, thêm Capability/admission/queue/reconciliation tests. **Không có thay đổi V3 nào đã được triển khai.**

## Compatibility: spec cũ, handoff mới và PDF Phase12

| Chủ đề | Đã khớp | Mâu thuẫn / thiếu bằng chứng | Việc PLC / PC cần làm |
|---|---|---|---|
| Legacy source |09A13fields, null class/world/encoder/seq; source không có UID | Spec cũ ghi chưa có schema, nay đã có legacy; không phải LIVE release schema | PC Candidate version riêng đã làm; cập nhật trạng thái, giữ09A nguyên |
| V2 ownership/CRC |PC D1000–1063, commit cuối;PLC D1100–1115;4TX vectors codec=CSV | Comment source Python còn PROPOSED allocation; CSV trạng thái cũ, không phải CPU verification | PLC Xref/ownership xác nhận revision; PC giữ allowlist hiện hành |
| Source2 |Cả hai spec và codec đều khóa REAL trong V2 | Không có LIVE packet contract đã approved | Review V3 ở trên; không bypass source/testflags |
| M306 validated snapshot |PDFp140–141 copy D1328..1391 vào4receipt slots, count/lease | Handoff mới dựa revision Phase9; hiện PDFPhase12 xác nhận dataflow, nhưng chưa bridge→D210 | PLC thêm receipt event idempotent trên validated snapshot; không đọc live TX |
| Class routing |Protocol chính thức xác nhận1OK/2MISSING/3BROKEN/4WRONG_MODEL | Spec cũ thiếu semantic; PDFp166 cho **class1..4** qua M640/M699 request. Review/model yêu cầu OK bypass | PLC tách class1 pass-through và2..4NG sau policy acceptance; PC không map blister_full→OK |
| SIM completion |M670/M671 chỉ simulation; không physical DONE | PDFp167 chỉ D27010→20; Job DONE M520/D20040 và clear M522 ởp165 riêng. Model tự JOB_DONE và clear active ngay sau simulated done | PLC cần completion/release network với identity và class policy; PC theo dõi receipt/job/motion riêng |
| OK completion |Model không phát simulated pick cho class1 | Model báo JOB_DONE_SIM ngay dispatch OK; review nói chờ pass-through confirmation | PLC chốt sensor/event pass-through và timeout; model cần explicit evidence event, không mặc nhiên DONE |
| Queue/backpressure |4receipt slots không phải motion queue;PC Sender mặc định8 chỉ TEST | Model max_jobs4 là đề xuất;M601 count>=4 không gate direct intake M512;chưa queue real | PLC allocation/capacity/owner/readiness riêng;PC bounded durable queue + explicit reject/reconcile |
| READY full |CSV Seq104 READY1 và Python simulator thực READY1 khớp; fifth new receipt có thể FULL | Handoff báo Ladder policy count<4; M306 intake xác nhận count<4, READY/export policy cần trace cùng revision | PLC trả log fourth/fifth receive, READY khi full/TEST OFF;không sửa vectors để che khác biệt |
| Identity/width |Mailbox seq32+UUID128;Direct D210..213 chỉ4words | Không đủ seq/UUID/signed32XY/encoder; không được low16 truncation | PLC cấp internal handle ledger, overflow/reuse rules;PC full identity journal |
| Epoch/dedup |Review yêu cầu epoch+seq+CRC+UID | Reference code receipts keyed **seq only**;reset giữ ledger. Probe epoch2/same seq sau reset trả SEQUENCE_CONFLICT | PLC/model bổ sung epoch-scoped ledger/recovery;PC không coi model reset test là restart acceptance |
| Schema validator |Codec V2 khóa geometry/flags/reserved;handoff tests có source2 negative | Reference ingest chỉ kiểm một phần: probe reserved word60=123 + valid CRC vẫn SIM_JOB_QUEUED | Không dùng model làm validator production; bổ sung toàn enum/reserved/count/geometry/type cases |
| Reset/timeout |Model timeout latch và không auto replay | Reset xóa active/queue nhưng giữ receipts; không terminal outcome/persistent storage/reconciliation cho work đã bỏ | PLC/PC phải giữ trạng thái UNKNOWN/CANCELLED có evidence và recover;17tests không chứng minh crash persistence |
| Runtime evidence |22handoff và103project tests chạy offline;4TEST receipts delivered | Chưa GX bridge compile/run, chưa physical feedback/safety, không thật Mailbox→AUTO multi-job | GX_SIMULATOR_PENDING/PLC_HARDWARE_PENDING;không tuyên bố AUTO READY |

Các probe chỉ dùng Python offline với existing CRC helpers, không sửa official source. Kết quả nguyên ở `.runtime/phase09b3/protocol-compatibility-evidence.json`. Không tạo giao thức hay codec thứ hai từ reference model.

## Các patch cần chuyển cho PLC specialist

Chốt V3 data-only scope và state separation; Xref/HMI/refresh allocate BR_*; receiver validation→immutable receipt event→queue reservation; queue→internal single-owner staging có identity; class1 bypass và2..4route; completion/release có feedback tương ứng; reset/persistence/timeout không replay motion. PDFPhase12 chưa chứa các cầu nối này. Chỉ review/patch trên bản sao với GX build + simulator trace; không download production từ tài liệu này.

PC đã có Candidate adapter và admission BLOCKED. Các phần PC **chưa triển khai**: final quality decision/recipe, accepted calibration/TCP, camera–encoder mapping, persistent release ledger, V3 validator/serializer trong codec hiện hữu, capabilities handshake và execution-status consumer. Chúng cần contract đã được nhóm PLC duyệt trước.
