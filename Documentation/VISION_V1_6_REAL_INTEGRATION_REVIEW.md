# V1.6 REAL PC ↔ PLC — Offline integration review

Ngày 2026-10-23. **GXW_LADDER_NOT_VERIFIED / LADDER_NOT_DOWNLOAD_READY.**
AUTO DATA TEST: Python simulator PASS, PLC implementation NOT ACCEPTED.
AUTO MOTION: LOCKED, không được nối với bản tin TEST. Không có PLC WRITE/live transport trong sender hiện tại.

## 1. Evidence và giới hạn kiểm tra

- Đọc `PLC_HANDOFF/pr_22_10_TEST_GXWtoPC.gxw` (1,026,560 bytes) và bản gốc tại `D:/KhoaHocDoAn/Main!!!/GxWork2/`. SHA256 cả hai: `ddef4c389c11ae0a34bd2a1b293fd6506ec84a2e3a0d97e69a4696a1b4482570`.
- Markdown trong PLC_HANDOFF và Downloads giống nhau, SHA256 `2c3c2bb0a24aed443dabf47791400b79373fb3e17d933227780be0a6c604bfc6`.
- GXW có signature OLE compound file. GX Works2 GD2.exe có cài đặt nhưng phiên này không có native UI/CLI export/compiler được hỗ trợ. Không reverse-engineer binary thành Ladder, không mở project/hardware. **Chưa xác minh bất kỳ network thực tế nào trong GXW**, chưa kiểm tra Auto Refresh, retention, GOT hoặc indirect/block addressing. Không lấy Markdown làm nội dung GXW đã xác minh.
- Đã đọc source MC, result_mailbox, simulator, tests, schema v2 và đối chiếu toàn bộ 80 word/vector. CSV kèm gói patch phân biệt schema khai báo và hành vi trong Markdown; cột GXW đều NOT_VERIFIED.
- Operator báo LIVE: 200 mm/min 2 vỉ→3 UID; 500 và 1000 mm/min mỗi lượt 4 vỉ→4 UID, khoảng cấp 50–60 mm. Chọn 500 mm/min baseline. Encoder đã cập nhật sau nạp đúng chương trình theo operator. Chưa có log mới để tự nghiệm thu; không sửa Tracking/encoder vì thông tin này.

## 2. Findings — tham chiếu Markdown, không phải GXW step đã kiểm tra

Số dòng dưới đây thuộc `PLC_HANDOFF/b_n_b_n_giao_h_th_ng_plc.md`; “Bậc” là mục trong bản bàn giao. Step 451 chỉ do tác giả mô tả, chưa xác minh offset instruction thực.

| Mức | Evidence trong handoff | Vấn đề / thay đổi bắt buộc trên COPY |
|---|---|---|
| CRITICAL | Bậc1, dòng243–246: LDP M26 / SET M200 / SET Y81 | DATA TEST không được dùng M26/M200 hoặc bật servo. TEST_READY phải từ local test-isolation riêng, mặc định khóa. |
| CRITICAL | Bậc3, dòng280–292: M200, magic, COMMIT<>0, quality1..4 → MOV D1010 D200, SET M201 | Dữ liệu TEST đi trực tiếp vào state machine motion. Xóa liên kết này khỏi DATA TEST; snapshot vào queue TEST riêng, không D200/M201. |
| CRITICAL | Bậc4/5 dòng300/322/337/341/345: SET M14/M17/M22/M23/M24 | Cả TEST OK và NG đều có thể kích chuyển động theo handoff. Không đủ chỉ chặn NG. DATA TEST phải không reach các rung này, kể cả helper/subroutine/HMI. |
| HIGH | Dòng291 MOV K0 D1063 | PLC ghi PC-owned COMMIT, gây race với retry/new record; bỏ write này. Không chỉ xóa COMMIT rồi bỏ dedup: phải có state/receipt/highwater. |
| HIGH | Dòng271–272 DMOV D1006 D1104 / D1008 D1106 | Echo không chứng minh epoch/lease PLC-owned. PLC phải quản lý khởi tạo, restart, lease và deadline; không tin epoch do PC cấp. |
| HIGH | Dòng270 MOV K0 D1103; dòng288–290 echo seq/CRC, DINC count | Python 0=IDLE, không ACCEPTED. Echo CRC không phải tính CRC. Chưa validate version/TEST/source/UUID/sequence-copy/token/payloadCRC/epoch/lease/dedup/queue/isolation; count có nguy cơ đếm lại. |
| HIGH | Không có writer tính D1114/D1115 trong IL được cung cấp | ACK CRC32 thiếu; Python từ chối. Tính CRC ACK độc lập trên D1100..1113 staging, rồi publish đủ16word. |
| HIGH | Một D200 và cờ M201; không receipt/immutable queue | Không xử lý nhiều UID hoặc idempotent retry. Chỉ một in-flight PC không thay thế PLC queue và dedup. |
| HIGH | Dòng325 LD M96, 370 LD M92 và completion bits khác | Cờ hoàn tất manual có thể tác động state Auto theo handoff; chưa chứng minh done=motion settled. Cần review task/scan/enable/error dependencies, không suy ra an toàn từ X8C OFF. |
| HIGH | M17 gọi fixed Data No.5 theo mục4; chưa có TCP/time prediction | Không phải flying pick hoặc MACHINE target từ Vision. Giữ ngoài DATA TEST; không phát hành pick_target. |
| MEDIUM | Dòng309 OUT T0 K30, timer100ms theo Markdown | 3s cố định không phải correlation vị trí/UID. Nếu tốc độ đều500mm/min thì tham khảo25mm/3s, không chứng minh vị trí vỉ, tăng/giảm tốc hoặc trượt. |

M27 theo handoff còn SET M15; không dùng nút Auto OFF như nút DATA TEST disable. Không thêm RST outputs như cách “cách ly” phần mềm: phải loại đường dữ liệu TEST tới motion, giữ nguyên safety vật lý. Danh sách cần audit còn M1..M25, M200..M210, Y80..Y9F, vacuum output thực, ZP.PSTRT*, TO/DTO, direct U8 writes, interrupt/FB và GOT macros.

## 3. Protocol exact match

Layout khai báo phần lớn khớp schema v2; **hành vi ACK/ownership/isolation không khớp** theo Markdown. Full map từng word và 4 vector nằm trong `Documentation/V1_6_PLC_PATCH_PACKAGE/mailbox-word-audit.csv`; schema chuẩn giữ tại `VISION_V1_6_FINAL_MAILBOX_LADDER.md`.

- Wire word uint16 little-endian; uint32/64 least-significant word trước. UUID = canonical UUID.bytes, chia từng 2 byte little-endian; không dùng UUID.bytes_le. Signed encoder/coordinate là two's complement nhưng TEST bắt buộc invalid/zero payload, không biến zero thành tọa độ hợp lệ.
- TX CRC32: zlib/IEEE reflected polynomial 0xEDB88320, init0xFFFFFFFF, xorout0xFFFFFFFF, byte thấp rồi byte cao từng word D1000..1060 (122 bytes). CRC tại1061low/1062high. Không gồm CRC/COMMIT.
- ACK CRC32 cùng thuật toán trên D1100..1113 (28 bytes), low/high tại1114/1115. Không chép payloadCRC thành ACKCRC.
- COMMIT=(uint32 sequence %65535)+1; sequence copy1044/45 phải bằng1004/05; sequence>0. So sánh/modulo unsigned phải đúng trên bit31; không dùng signed DCMP như unsigned. Chặn overflow, không wrap âm thầm.
- TEST flags1002=1, source1003=1, validity1011=1; source2 chưa hỗ trợ. Counts1046/47/48 = OK/EMPTY/WRONG,65535 UNKNOWN.1049=0,1050..1057=0,1058=1 PROVISIONAL,1059=0,1060=0. Quality0 reject;1..4 chỉ là fixture TEST.
- ACK D1103:0 IDLE,1 ACCEPTED_TEST,2 DUPLICATE_ACCEPTED,3 UNKNOWN_REJECTED,4 STALE,5 NOT_READY,6 INCOMPLETE,7 QUEUE_FULL,8 EPOCH_MISMATCH,9 SEQUENCE_CONFLICT,10 INVALID_TEST_RECORD,11 DUPLICATE_OBJECT. MC endcode0 khác accepted status.
- Duplicate cùng seq/CRC không tăng count/queue; seq cùng nhưng CRC khác reject. Identity là session+generation+object UUID, không track number đơn lẻ. Cùng identity/new seq reject. Reset đổi PLC epoch; PC pending journal chỉ reconcile, không tự resend qua epoch mới.
- Lease phải do PLC cấp và hết hạn theo clock PLC; ns PC chỉ metadata, không so trực tiếp với PLC timer. ACK sau accept có thể mang lease kế tiếp, không bắt bằng lease request. Count/receipt/epoch/lease retention phải được thiết kế trước khi LIVE.

CRC bảo vệ integrity không chứng minh Ladder đã validate hoặc có motion isolation; cần GX simulation/trace và independent review.

## 4. Gói patch và địa chỉ

`Documentation/V1_6_PLC_PATCH_PACKAGE/PATCH_PLAN.md` và `DATA_TEST_SYMBOLIC_IL.txt` chứa thứ tự sửa, state machine, IL skeleton và việc còn thiếu. **Không phải bản import/compile/download hoàn chỉnh.** CRC/unsigned/receipt/queue/retention và labels chưa bind device cần người PLC hoàn thiện trên COPY và cung cấp compile report. Không tự gán scratch M/D/T.

D1000..1063/D1100..1115: PROPOSED / CONFLICT_AUDIT_PENDING dù xuất hiện trong handoff. Staging/queue/receipt/epoch/lease/TEST_READY: SYMBOLIC / UNALLOCATED. Cần audit mọi80word và block/index overlaps, Auto Refresh, initial values, latch ranges, programs/tasks và GOT read/write/macros. Không chỉ kiểm tra4endpoint.

## 5. PC và offline tests

Tái sử dụng MC codec; writer default DRY_RUN, executable sender chỉ SIMULATED, không LIVE socket/flag. Allowlist write chỉ D1000..1063; ACK read chỉ D1100..1115. Journal fsync trước invalidate→63wordbody→COMMIT cuối. Hai ACK giống nhau, đúng magic/version/CRC; retry cùng seq/words, timeout giữ UNKNOWN/pending.

Sửa tối thiểu `result_mailbox.py`: kiểm enum READY/status; matching echo ở IDLE giữ UNKNOWN thay vì terminal REJECTED; persist accepted_count_before vào PREPARED và chỉ DELIVERED khi accepted count tăng đúng1. Journal cũ thiếu baseline giữ UNKNOWN cần reconcile, không tự nâng. Không có transport LIVE mới; explicit operator gate cho LIVE tương lai vẫn CHƯA IMPLEMENT, chỉ được thêm sau approval Ladder/map/isolation và một PC owner.

99 tests PASS/0FAIL/0SKIP:31mailbox +32MC +21Axis4 +15sync. Tests gồm fixture101–104 qua demo; UNKNOWN/invalid/duplicate/badCRC/partialCOMMIT/epoch/lease/lostresponse/reset/queue/multiUID/isolation; 5 tests mới cho ACK enum/IDLE/count/legacy-journal/missingCRC. Mock socket chặn hardware. Không chứng minh GXW hoặc physical motor isolation.

Lệnh đã chạy trong Windows PowerShell, offline:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.result_handoff_demo --simulate --start-sequence 101
```

4/4 DELIVERED, acceptedTESTcount4. Artifact `.runtime/result_handoff/SIMULATED-20261023T052709824989Z/` có word-vectors/result/journal/MC-packets; đối chiếu nguyên vẹn vectors trước. Bỏ `--simulate` đã kiểm chứng DRY_RUN, chỉ in frame bytes, không gửi packet. Không đưa lệnh WRITE thật trong bàn giao.

Tests: `venv\Scripts\python.exe -B -m unittest tests.test_result_mailbox tests.test_mc_udp_adapter tests.test_mc_udp_probe tests.test_axis4_encoder tests.test_axis4_diagnostic tests.test_encoder_sync`.

## 6. Trình tự nghiệm thu trước PC WRITE

1. Operator dùng COPY offline của đúng GXW; xuất toàn bộ MAIN và programs/FB/interrupt thành Ladder PDF hoặc Instruction List, kèm Device Use/Cross Reference, PLC/I/O/network/intelligent-module/Auto Refresh/initial/latch parameters và GOT project/audit. Không download. Manual chính thức có mục Print Ladder, Device List, Cross Reference và parameters: [GX Works2 Operating Manual Common](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080779eng/sh080779engas.pdf).
2. Người PLC duyệt full map và scratch, sửa độc lập DATA TEST, khóa motion branch; compile COPY và so diff trước/sau. Chạy GX simulator: từng vector, negative cases, retry/restart/partial write; ghi trace count/ACK/outputs. Không coi Python PASS là GX PASS.
3. Xác nhận không có thay đổi Y81, các M motion hoặc QD75 commands do TEST; trace trước/trong/sau, không chỉ snapshot cuối. Audit mọi direct/indirect writer và đường HMI; physical safety không bị bypass. Có motion trigger từ TEST → FAIL.
4. Sau khi approved isolation, parameters, backup/readback/version, epoch/retention/CRC/timing và kế hoạch test: operator duyệt riêng download và riêng LIVE write implementation/test. Hiện **chưa đạt** bước này.

Một hành động operator tiếp theo: gửi gói export offline từ GX Works2 ở bước1 cho người PLC và Codex đối chiếu network thật. Giữ AUTO MOTION khóa; chưa chạy PC→PLC WRITE.

Git HEAD705ecff; không stage/commit/tag/push. Thay source chỉ result_mailbox + tests; thêm gói review, cập nhật context/progress. Original GXW/Markdown, model/Tracking/H/ROI/MC hash giữ nguyên. V1.6 REAL PC↔PLC INTEGRATION — OFFLINE SAFETY REVIEWED WITH GXW VERIFICATION BLOCKED; CONTROLLED DATA TEST ONLY AFTER PLC LADDER APPROVAL.
