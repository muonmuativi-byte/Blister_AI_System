# V1.6 — Mailbox v2 và thiết kế Ladder AUTO DATA TEST

Ngày 2026-10-22. VERIFIED ở mức codec/offline; **MAP_NOT_APPROVED**, **GOT_AUDIT_PENDING**, **LADDER_NOT_DOWNLOAD_READY**.
Không kết nối PLC, không download, không tạo project GX giả. Đây là thiết kế để review trên COPY, chưa phải file Ladder biên dịch được.

## 1. Evidence và audit vùng nhớ

Operator xác nhận project GX: Q04UDEHCPU, QD75MH4 Start XY 0080H; IP 192.168.0.10, Binary, Enable online change checked; FTP Use.
Chưa có CPU parameter readback. Enable online change cho phép write khi RUN; FTP Use dành cho truyền file, không phải điều kiện MC Batch Write.
Đối chiếu [manual Mitsubishi SH080811, §5.1.1–5.1.2 và chương FTP](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080811eng/sh080811engy.pdf): 1401/0000 là batch write word, 0401/0000 là read word. Không đổi parameter.

Đã đọc PLC_DEVICE_MAP.md: đây vẫn là template NOT VERIFIED, write allowlist NONE APPROVED.
Tìm file GX/GOT trong repository không thấy .gxw/.gx2/.gtw/.gtx. Không có source Ladder/Device Use List để chứng minh allocation hoặc copy project.
Cross reference Entire project 0 ref của D1000/D1063/D1100/D1115 là evidence operator, không phải audit của 76 word ở giữa.

| Kiểm tra | D1000–1063 | D1100–1115 |
|---|---|---|
| Direct cross-ref từng word | 2 endpoints operator: 0 ref; 62 interior TBD | 2 endpoints operator: 0 ref; 14 interior TBD |
| Device Use List / comments / retention | TBD | TBD |
| MOV/DMOV/BMOV/FMOV destination overlap | TBD, kể cả lệnh bắt đầu trước vùng | TBD, kể cả lệnh bắt đầu trước vùng |
| Indexed/indirect, Z range, loops | TBD | TBD |
| Auto Refresh / initial values | TBD | TBD |
| GOT/SoftGOT scripts, recipes, alarms, writes | GOT_AUDIT_PENDING | GOT_AUDIT_PENDING |
| Gateway/other PC writers | no approved writer; external inventory TBD | external inventory TBD |
| Approval | NOT APPROVED | NOT APPROVED |

Không được suy ra trống bằng text search D1000. DMOV bắt đầu D999 cũng đè D1000; BMOV/FMOV phải tính toàn bộ destination length; index phải xét miền runtime. Bảng dưới mô tả schema, không xác nhận allocation từng word.

## 2. Migration và quy tắc wire

v1 thiếu counts/ROI/BOARD/MACHINE. v2 chỉ dùng D1046–D1059 trước đây reserved; D1060 vẫn reserved. Tất cả offset cũ giữ nguyên, VERSION tại D1001/D1101 đổi 1→2; CRC thay đổi theo payload. Simulator từ chối v1; PC từ chối ACK khác version. Không replay journal v1 vào v2; giữ session cũ để audit, khởi tạo journal/session TEST mới. Không có LIVE writer.

Mỗi D word uint16 little-endian; uint32 LOW rồi HIGH. signed32 two's complement: u=low+65536*high; s=u nếu u<2^31, ngược lại s=u−2^32. BOARD/MACHINE scale 0.001 mm/raw là **đề xuất wire format**, không phải resolution máy. TEST chưa cho phép tọa độ: words=0 và flags=false có nghĩa INVALID, không phải vị trí gốc hợp lệ. Encoder scale 0.0001 mm/raw nhưng encoder_at_capture vẫn INVALID.
UUID giữ đủ 128 bit, UUID canonical bytes (không dùng bytes_le), mỗi cặp byte ghép word little-endian. Session/generation/object là ba định danh riêng; ObjectUID không phải bằng chứng nhận dạng vật lý qua nhiều tracking reset.
D1049 bit0 ROI evaluated, bit1 ROI pass, bit2 BOARD valid, bit3 calibration valid, bit4 MACHINE valid, bit5 time-sync valid; bit6–15 reserved. v2 TEST chỉ chấp nhận toàn bộ word=0. ROI unknown khác ROI reject: cả hai không tạo target; tương lai evaluated=1/pass=0 biểu thị reject nhưng chưa mở trong sender TEST này.
D1058: 0 UNKNOWN, 1 PROVISIONAL, 2 VALID reserved/rejected ở TEST. D1059: 0 UNSYNCHRONIZED; 1 synchronized reserved/rejected. D1013 encoder validity=0; timestamp handoff chỉ metadata PC, không dùng để chứng minh freshness PLC.
Counts 0..65534, 65535=UNKNOWN; không phải expected pocket count. Chưa có recipe được duyệt. quality validity=1 TEST_DATA_ONLY, reason0 fixture label / reason1 UNKNOWN. AI source2 chưa được triển khai/chấp nhận.
CRC32 ISO-HDLC, reflected polynomial 0xEDB88320, init FFFFFFFF, xorout FFFFFFFF; xử lý byte LOW rồi HIGH của mỗi word. Payload CRC trên D1000..1060 (122 byte), không gồm CRC/COMMIT. ACK CRC trên D1100..1113 (28 byte). Check vector ASCII 123456789 → CBF43926. CRC không phải authentication hay bằng chứng atomicity.

## 3. Đầy đủ 80 word, tất cả địa chỉ PROPOSED

| Device | State | Owner | Field / datatype |
|---|---|---|---|
| D1000 | USED | PC_WRITES | magic 0xB116 |
| D1001 | USED | PC_WRITES | protocol version 2 |
| D1002 | USED | PC_WRITES | TEST mode = 1 |
| D1003 | USED | PC_WRITES | source 1=SIMULATED_TEST; 2=AI reserved/rejected |
| D1004 | USED | PC_WRITES | sequence uint32 LOW |
| D1005 | USED | PC_WRITES | sequence uint32 HIGH |
| D1006 | USED | PC_WRITES | PLC epoch uint32 LOW |
| D1007 | USED | PC_WRITES | PLC epoch uint32 HIGH |
| D1008 | USED | PC_WRITES | lease uint32 LOW |
| D1009 | USED | PC_WRITES | lease uint32 HIGH |
| D1010 | USED | PC_WRITES | quality 0 UNKNOWN / 1 OK / 2 MISSING / 3 BROKEN / 4 WRONG_MODEL |
| D1011 | USED | PC_WRITES | quality validity 1 TEST_DATA_ONLY |
| D1012 | USED | PC_WRITES | reason 1 UNKNOWN; 0 fixture label only |
| D1013 | USED | PC_WRITES | encoder validity 0 INVALID |
| D1014 | USED | PC_WRITES | encoder signed32, 0.0001 mm/raw; INVALID zero payload LOW |
| D1015 | USED | PC_WRITES | encoder signed32, 0.0001 mm/raw; INVALID zero payload HIGH |
| D1016 | USED | PC_WRITES | session UUID word 0, canonical UUID bytes[0:2] little-endian |
| D1017 | USED | PC_WRITES | session UUID word 1, canonical UUID bytes[2:4] little-endian |
| D1018 | USED | PC_WRITES | session UUID word 2, canonical UUID bytes[4:6] little-endian |
| D1019 | USED | PC_WRITES | session UUID word 3, canonical UUID bytes[6:8] little-endian |
| D1020 | USED | PC_WRITES | session UUID word 4, canonical UUID bytes[8:10] little-endian |
| D1021 | USED | PC_WRITES | session UUID word 5, canonical UUID bytes[10:12] little-endian |
| D1022 | USED | PC_WRITES | session UUID word 6, canonical UUID bytes[12:14] little-endian |
| D1023 | USED | PC_WRITES | session UUID word 7, canonical UUID bytes[14:16] little-endian |
| D1024 | USED | PC_WRITES | generation UUID word 0, canonical UUID bytes[0:2] little-endian |
| D1025 | USED | PC_WRITES | generation UUID word 1, canonical UUID bytes[2:4] little-endian |
| D1026 | USED | PC_WRITES | generation UUID word 2, canonical UUID bytes[4:6] little-endian |
| D1027 | USED | PC_WRITES | generation UUID word 3, canonical UUID bytes[6:8] little-endian |
| D1028 | USED | PC_WRITES | generation UUID word 4, canonical UUID bytes[8:10] little-endian |
| D1029 | USED | PC_WRITES | generation UUID word 5, canonical UUID bytes[10:12] little-endian |
| D1030 | USED | PC_WRITES | generation UUID word 6, canonical UUID bytes[12:14] little-endian |
| D1031 | USED | PC_WRITES | generation UUID word 7, canonical UUID bytes[14:16] little-endian |
| D1032 | USED | PC_WRITES | object UUID word 0, canonical UUID bytes[0:2] little-endian |
| D1033 | USED | PC_WRITES | object UUID word 1, canonical UUID bytes[2:4] little-endian |
| D1034 | USED | PC_WRITES | object UUID word 2, canonical UUID bytes[4:6] little-endian |
| D1035 | USED | PC_WRITES | object UUID word 3, canonical UUID bytes[6:8] little-endian |
| D1036 | USED | PC_WRITES | object UUID word 4, canonical UUID bytes[8:10] little-endian |
| D1037 | USED | PC_WRITES | object UUID word 5, canonical UUID bytes[10:12] little-endian |
| D1038 | USED | PC_WRITES | object UUID word 6, canonical UUID bytes[12:14] little-endian |
| D1039 | USED | PC_WRITES | object UUID word 7, canonical UUID bytes[14:16] little-endian |
| D1040 | USED | PC_WRITES | host handoff ns uint64 word 0, least significant first; NOT capture time |
| D1041 | USED | PC_WRITES | host handoff ns uint64 word 1, least significant first; NOT capture time |
| D1042 | USED | PC_WRITES | host handoff ns uint64 word 2, least significant first; NOT capture time |
| D1043 | USED | PC_WRITES | host handoff ns uint64 word 3, least significant first; NOT capture time |
| D1044 | USED | PC_WRITES | sequence copy uint32 LOW |
| D1045 | USED | PC_WRITES | sequence copy uint32 HIGH |
| D1046 | USED | PC_WRITES | pocket_ok count; 65535 UNKNOWN |
| D1047 | USED | PC_WRITES | pocket_empty count; 65535 UNKNOWN |
| D1048 | USED | PC_WRITES | pocket_wrong count; 65535 UNKNOWN |
| D1049 | USED | PC_WRITES | validity flags; TEST must be 0 |
| D1050 | USED | PC_WRITES | BOARD X signed32 0.001 mm/raw LOW |
| D1051 | USED | PC_WRITES | BOARD X signed32 0.001 mm/raw HIGH |
| D1052 | USED | PC_WRITES | BOARD Y signed32 0.001 mm/raw LOW |
| D1053 | USED | PC_WRITES | BOARD Y signed32 0.001 mm/raw HIGH |
| D1054 | USED | PC_WRITES | MACHINE X signed32 0.001 mm/raw LOW |
| D1055 | USED | PC_WRITES | MACHINE X signed32 0.001 mm/raw HIGH |
| D1056 | USED | PC_WRITES | MACHINE Y signed32 0.001 mm/raw LOW |
| D1057 | USED | PC_WRITES | MACHINE Y signed32 0.001 mm/raw HIGH |
| D1058 | USED | PC_WRITES | calibration status 1 PROVISIONAL |
| D1059 | USED | PC_WRITES | time-sync status 0 UNSYNCHRONIZED |
| D1060 | RESERVED | PC_WRITES | RESERVED must be 0 |
| D1061 | USED | PC_WRITES | CRC32 payload uint32 LOW |
| D1062 | USED | PC_WRITES | CRC32 payload uint32 HIGH |
| D1063 | USED | PC_WRITES | COMMIT = (uint32 sequence % 65535)+1; 0 invalidates |
| D1100 | USED | PLC_WRITES | magic 0xB116 |
| D1101 | USED | PLC_WRITES | protocol version 2 |
| D1102 | USED | PLC_WRITES | READY 0/1, includes local test isolation |
| D1103 | USED | PLC_WRITES | status/error enum (combined, see below) |
| D1104 | USED | PLC_WRITES | PLC epoch uint32 LOW |
| D1105 | USED | PLC_WRITES | PLC epoch uint32 HIGH |
| D1106 | USED | PLC_WRITES | lease uint32 LOW |
| D1107 | USED | PLC_WRITES | lease uint32 HIGH |
| D1108 | USED | PLC_WRITES | ACK sequence uint32 LOW |
| D1109 | USED | PLC_WRITES | ACK sequence uint32 HIGH |
| D1110 | USED | PLC_WRITES | ACK payload CRC32 uint32 LOW |
| D1111 | USED | PLC_WRITES | ACK payload CRC32 uint32 HIGH |
| D1112 | USED | PLC_WRITES | accepted TEST count uint32 LOW |
| D1113 | USED | PLC_WRITES | accepted TEST count uint32 HIGH |
| D1114 | USED | PLC_WRITES | ACK CRC32 uint32 LOW |
| D1115 | USED | PLC_WRITES | ACK CRC32 uint32 HIGH |

ACK status/error dùng chung D1103, không có error word riêng; MC end code thuộc transport response, không phải D1103.

0=IDLE, 1=ACCEPTED_TEST, 2=DUPLICATE_ACCEPTED, 3=UNKNOWN_REJECTED, 4=STALE, 5=NOT_READY, 6=INCOMPLETE, 7=QUEUE_FULL, 8=EPOCH_MISMATCH, 9=SEQUENCE_CONFLICT, 10=INVALID_TEST_RECORD, 11=DUPLICATE_OBJECT.

## 4. Các test vector chính xác

Cả bốn loại dùng cùng mailbox, không có địa chỉ routing riêng theo class. Nhận xét nghiệp vụ operator: OK đi thẳng; MISSING liên quan pocket_empty/recipe; BROKEN blister_partial/xé/cắt; WRONG_MODEL pocket_wrong. Ba nhóm NG đến ba box chỉ là yêu cầu tương lai sau motion acceptance. Không có defect priority, không có quality engine mới hoặc kết luận từ một frame.

Dữ liệu dưới đây hoàn toàn SIMULATED_TEST, không phải Vision thật; counts UNKNOWN; mọi tọa độ/encoder INVALID, calibration PROVISIONAL. Mỗi record có UID khác, session/generation giữ nguyên. ACK epoch=1, READY=1, status=1 ACCEPTED_TEST; accepted count tăng 1..4; lease tăng sau mỗi accepted transaction. COMMIT retry cùng sequence không tăng count.

Artifact: `.runtime/result_handoff/SIMULATED-20261022T075817717728Z/word-vectors.json`, journal.jsonl, result.json, mc-packets.json. Bảng đầy đủ số word decimal sau đây có thể đối chiếu Device Monitor; không phải lệnh write.

| Device | seq101 OK | seq102 MISSING | seq103 BROKEN | seq104 WRONG_MODEL |
|---|---|---|---|---|
| D1000 | 45334 | 45334 | 45334 | 45334 |
| D1001 | 2 | 2 | 2 | 2 |
| D1002 | 1 | 1 | 1 | 1 |
| D1003 | 1 | 1 | 1 | 1 |
| D1004 | 101 | 102 | 103 | 104 |
| D1005 | 0 | 0 | 0 | 0 |
| D1006 | 1 | 1 | 1 | 1 |
| D1007 | 0 | 0 | 0 | 0 |
| D1008 | 1 | 2 | 3 | 4 |
| D1009 | 0 | 0 | 0 | 0 |
| D1010 | 1 | 2 | 3 | 4 |
| D1011 | 1 | 1 | 1 | 1 |
| D1012 | 0 | 0 | 0 | 0 |
| D1013 | 0 | 0 | 0 | 0 |
| D1014 | 0 | 0 | 0 | 0 |
| D1015 | 0 | 0 | 0 | 0 |
| D1016 | 17344 | 17344 | 17344 | 17344 |
| D1017 | 3475 | 3475 | 3475 | 3475 |
| D1018 | 1749 | 1749 | 1749 | 1749 |
| D1019 | 55897 | 55897 | 55897 | 55897 |
| D1020 | 35500 | 35500 | 35500 | 35500 |
| D1021 | 56607 | 56607 | 56607 | 56607 |
| D1022 | 21591 | 21591 | 21591 | 21591 |
| D1023 | 41037 | 41037 | 41037 | 41037 |
| D1024 | 59319 | 59319 | 59319 | 59319 |
| D1025 | 18601 | 18601 | 18601 | 18601 |
| D1026 | 2211 | 2211 | 2211 | 2211 |
| D1027 | 9300 | 9300 | 9300 | 9300 |
| D1028 | 57019 | 57019 | 57019 | 57019 |
| D1029 | 17130 | 17130 | 17130 | 17130 |
| D1030 | 64067 | 64067 | 64067 | 64067 |
| D1031 | 61559 | 61559 | 61559 | 61559 |
| D1032 | 32952 | 64965 | 58960 | 7388 |
| D1033 | 27536 | 53582 | 58506 | 64988 |
| D1034 | 12494 | 59570 | 46225 | 55648 |
| D1035 | 31837 | 34390 | 39257 | 30292 |
| D1036 | 18830 | 7316 | 1939 | 13468 |
| D1037 | 7989 | 55578 | 35584 | 7426 |
| D1038 | 47465 | 53654 | 38530 | 18903 |
| D1039 | 55627 | 46534 | 38078 | 26650 |
| D1040 | 51712 | 51713 | 51714 | 51715 |
| D1041 | 15258 | 15258 | 15258 | 15258 |
| D1042 | 0 | 0 | 0 | 0 |
| D1043 | 0 | 0 | 0 | 0 |
| D1044 | 101 | 102 | 103 | 104 |
| D1045 | 0 | 0 | 0 | 0 |
| D1046 | 65535 | 65535 | 65535 | 65535 |
| D1047 | 65535 | 65535 | 65535 | 65535 |
| D1048 | 65535 | 65535 | 65535 | 65535 |
| D1049 | 0 | 0 | 0 | 0 |
| D1050 | 0 | 0 | 0 | 0 |
| D1051 | 0 | 0 | 0 | 0 |
| D1052 | 0 | 0 | 0 | 0 |
| D1053 | 0 | 0 | 0 | 0 |
| D1054 | 0 | 0 | 0 | 0 |
| D1055 | 0 | 0 | 0 | 0 |
| D1056 | 0 | 0 | 0 | 0 |
| D1057 | 0 | 0 | 0 | 0 |
| D1058 | 1 | 1 | 1 | 1 |
| D1059 | 0 | 0 | 0 | 0 |
| D1060 | 0 | 0 | 0 | 0 |
| D1061 | 23941 | 33013 | 22902 | 22850 |
| D1062 | 49129 | 55877 | 48887 | 16578 |
| D1063 | 102 | 103 | 104 | 105 |
| D1100 | 45334 | 45334 | 45334 | 45334 |
| D1101 | 2 | 2 | 2 | 2 |
| D1102 | 1 | 1 | 1 | 1 |
| D1103 | 1 | 1 | 1 | 1 |
| D1104 | 1 | 1 | 1 | 1 |
| D1105 | 0 | 0 | 0 | 0 |
| D1106 | 2 | 3 | 4 | 5 |
| D1107 | 0 | 0 | 0 | 0 |
| D1108 | 101 | 102 | 103 | 104 |
| D1109 | 0 | 0 | 0 | 0 |
| D1110 | 23941 | 33013 | 22902 | 22850 |
| D1111 | 49129 | 55877 | 48887 | 16578 |
| D1112 | 1 | 2 | 3 | 4 |
| D1113 | 0 | 0 | 0 | 0 |
| D1114 | 57396 | 54790 | 41509 | 45529 |
| D1115 | 8060 | 36215 | 35784 | 26839 |

Sequence 102: đổi so với bản trước: D1004, D1008, D1010, D1032, D1033, D1034, D1035, D1036, D1037, D1038, D1039, D1040, D1044, D1061, D1062, D1063. Các TX word còn lại giữ nguyên (danh sách explicit trong JSON).

Sequence 103: đổi so với bản trước: D1004, D1008, D1010, D1032, D1033, D1034, D1035, D1036, D1037, D1038, D1039, D1040, D1044, D1061, D1062, D1063. Các TX word còn lại giữ nguyên (danh sách explicit trong JSON).

Sequence 104: đổi so với bản trước: D1004, D1008, D1010, D1032, D1033, D1034, D1035, D1036, D1037, D1038, D1039, D1040, D1044, D1061, D1062, D1063. Các TX word còn lại giữ nguyên (danh sách explicit trong JSON).

## 5. Thiết kế GX Works2 trên COPY — chưa thể nhập/download hoàn chỉnh

Không có project để tạo COPY hoặc conflict-check scratch. Các tên StageA, StageB, Queue, ReceiptCache, Epoch, Lease, State, LocalIsolation dưới đây là **symbolic operands chưa gán device**, không phải địa chỉ được duyệt. Không tự phân bổ M/D/T mới. Cần ít nhất StageA/B mỗi64word, ACK buffer16word, queue4×64word, receipt cache giữ sequence/CRC/status/fullUID, metadata/count/timer; capacity/retention cần thiết kế bộ nhớ thực. Không giảm dedup chỉ còn last sequence nếu cho phép nhiều retry. Khi cache đầy: READY=0 và yêu cầu reconcile, không âm thầm quên UID.

LocalIsolation là điều kiện PLC riêng, mặc định false trên PLC thực, không lấy từ D1002. Chỉ mở sau khi review xác nhận chương trình DATA TEST không có đường đến AUTO Motion và routine motion không đọc mailbox/staging/test flags. Trong simulator local isolation được bật rõ để chạy fixture; test tắt nó phải reject. Đây không thay thế safety circuit hoặc chứng nhận Ladder thực.

| Rung/section | Trigger / instruction & operands đề xuất | State / comments |
|---|---|---|
| R00 INIT | First scan của COPY: MOV K0 D1102; khởi tạo ACK buffer; LocalIsolation=false | Chưa dùng SM/device mới chưa duyệt. Epoch phải mới sau restart, retention/rollover policy TBD; không giữ READY nếu epoch chưa xác nhận. Không ghi TX của PC. |
| R01 ENABLE | LocalIsolation AND initialized AND capacity available | MOV K1 D1102 chỉ khi ACK coherent; mất isolation lập tức READY=0, không nhận thêm. Không dùng PC TEST flag để tự bật. |
| R02 RECEIVE | State=WAIT và D1063<>K0: BMOV D1000 StageA K64 | State=SNAPSHOT_A; lưu full COMMIT/sequence, không cần pulse trên COMMIT: token có thể lặp, dùng full sequence/state. |
| R03 STABILITY | Scan kế tiếp: BMOV D1000 StageB K64; so từng word StageA[i]=StageB[i] | Nếu khác, thay StageA và chờ scan sau. Nếu D1063=0 quay WAIT. Hai bản giống chưa chứng minh MC atomicity; vẫn cần CRC/commit. |
| R04 FORMAT | So StageB[0]=HB116, [1]=K2, [2]=K1, [3]=K1; kiểm tra flags/UUID/count schema | Sai → error10, không queue. D1004/1005 và D1044/1045 bằng nhau, seq>0; commit=(seq mod65535)+1. uint32 modulo/compare phải đúng unsigned; không dùng signed DCMP đơn thuần cho số vượt 2^31. |
| R05 CRC | CRC32 routine trên StageB[0..60], so StageB[61..62] | Sai seqcopy/CRC/commit → error6. Routine CRC chưa có GX implementation/scan-budget proof, KHÔNG thay CRC bằng tổng word. |
| R06 EPOCH/DEDUP | So epoch với Epoch; receipt lookup sequence + CRC | Sai epoch8; cùng seq/CRC trả ACK cũ (accepted→2), count không tăng; cùng seq khácCRC9. Seq thấp hơn highwater không có receipt →9. Chặn rollover trước uint32 overflow. |
| R07 FRESHNESS | So lease với Lease và timer chưa hết; local isolation/ready; quality!=UNKNOWN; fullUID chưa accepted | Lease sai/hết→4; notready→5; UNKNOWN→3; UID lặp→11; queuefull→7. Lease dùng clock PLC, không lấy ns PC làm clock PLC. Lease2s là policy SIM đề xuất, timer thực chưa gán. |
| R08 SNAPSHOT | Một lần khi State=VALIDATED: BMOV StageB QueueSlot K64 | Copy chỉ vào queue DATA TEST, lưu receipt/highwater/UID, acceptedcount++, chuyển ACK ngay; không chạy rung này mỗi scan. Queue full không overwrite. |
| R09 ACK BUILD | MOV HB116 AckBuf[0]; MOV K2 AckBuf[1]; MOV Status AckBuf[3]; DMOV Epoch AckBuf[4]; DMOV Lease AckBuf[6]; DMOV StageB[4] AckBuf[8]; DMOV StageB[61] AckBuf[10]; DMOV Count AckBuf[12] | Tính CRC AckBuf[0..13] vào [14..15]. Lease tăng sau terminal decision, không tăng khi duplicate. ACK sequence là transaction đang trả lời, không phải sequence tự tạo. |
| R10 ACK PUBLISH | BMOV AckBuf D1100 K16 | ACK có CRC và PC đọc hai bản giống. BMOV không được coi là atomic với MC read. State=WAIT_CHANGE để không enqueue lại bản không đổi. Receipt giúp resend idempotent. |
| R11 DISPLAY | GX Device Monitor đọc D1004/5,D1010/11/12,D1032..1039,D1102..1115 | HMI chỉ monitor, không bind test quality vào routing/outputs; hiện TEST_DATA_ONLY/INVALID/PROVISIONAL. Counts acceptedTEST không phải sản phẩm đã phân loại. |
| R12 RESET/TIMEOUT | Local test disable, PLCrestart, leaseexpiry, PCtimeout | PLC READY=0 khi init/uncertain; PC timeout giữ journal pending, reconcile ACK không tạo seq mới để lặp cùng vỉ. PLC reset đổi epoch và dừng retry tự động. |

Các phép compare/CRC/lookup/lease trong bảng là logic thiết kế, chưa phải instruction list GX hoàn chỉnh. BMOV/MOV/DMOV là mẫu operand; cần chọn label/device hợp lệ trong project COPY và kiểm tra instruction manual/compile/scan-time trước download. Không có lệnh Y, ZP.PSTRT, JOG, servo hoặc vacuum trong thiết kế này. Không khẳng định chỉ vì không có các lệnh đó thì existing AUTO đã cách ly.

PC: invalidate D1063=0 → body D1000..1062 → COMMIT D1063 cuối. Một writer/one in-flight. Retry cùng words/seq; ACK phải đúng epoch/seq/CRC/status. MC success chỉ là transport, không DELIVERED. Hai ACK snapshot khác nhau không được chấp nhận. PC journal fsync trước write; restart chỉ reconcile, không tự resend pending. Chưa có process owner lock/approved LIVE transport; không dùng cho nhiều PC.

## 6. Review/monitor và điều kiện còn thiếu

Trên COPY: duyệt full80word + staging/queue/timer/cache; kiểm tra writer/reader và mọi vùng block overlap; cross-ref toàn bộ đường tới motion. Sau đó thực hiện codec vectors trên GX simulator/COPY:101→104, UNKNOWN, duplicate, brokenCRC, oldepoch, partialbody, queuefull, isolationoff. ACK và TESTcount theo bảng; duplicate không tăng count, không có output motion. HMI phải hiển thị INVALID, không vẽ “ready to pick”. Chưa có HMI source nên đây là kịch bản, không phải HMI đã sửa.

Trước download thật: cần COPY compile OK, memory/retention/epoch/CRC/timer được duyệt, isolation được review độc lập, backup/compare/current project, kế hoạch operator và quyền download riêng. Trước LIVE write: thêm CPU readback permission/endpoint, exactallowlist được duyệt, singleowner, guarded transport tái sử dụng MC hiện có, write count/timeout/reconcile và explicit operator approval. FTP Use không thay thế các điều kiện đó.

Một hành động operator tiếp theo: **review gói schema/Ladder này trên bản COPY GX kèm GOT**, cung cấp toàn bộ Device Use List/cross-ref/block&index/refresh/initialvalue và kết luận chấp nhận hoặc thay vùng nhớ. Không yêu cầu lặp lại bốn endpoint hoặc chạy máy.

## 7. Chạy lại offline

Windows PowerShell; lệnh tự chuyển về project, không network:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.result_handoff_demo --simulate --start-sequence 101
```

Đã chạy:4/4 DELIVERED,4 accepted TEST. Không có --live; bỏ --simulate là DRY_RUN. Artifact cũ v1 và toàn bộ P1–P4/Vision/encoder được giữ nguyên.


## 8. Kết quả kiểm thử và Git

108 PASS / 0 FAIL / 0 SKIP: 32 MC,21 Axis4,15 encoder sync,26 mailbox,14 VisionV1.4. Mailbox tests chặn socket và bao phủ migration v1 reject, counts0/7/3 và UNKNOWN, invalid geometry/sync, local isolation, snapshot immutable, checksum/sequence sai, UNKNOWN, multiUID, duplicate/conflict, mất ACK/response, PCrestart/PLCepochreset, partial write, queuefull, address deny, write denied. Chỉ chứng minh simulator không có đường motion; không chứng nhận isolation của Ladder chưa cung cấp.

Lệnh tests đã chạy: `python -B -m unittest discover -s tests -p test_result_mailbox.py`; tương tự `test_mc_udp*.py`, `test_axis4*.py`, `test_encoder_sync.py` bằng venv project; `test_vision_v14.py` bằng yolo_basler_env. Đây là offline/mocked tests, không hardware.

HEAD705ecff, index không stage, toàn bộ thay đổi cũ giữ nguyên. Source sửa trong lượt: result_mailbox.py, result_mailbox_sim.py, result_handoff_demo.py, test_result_mailbox.py. Thêm báo cáo này; cập nhật report v1 pointer, PROJECT_CONTEXT.md, FIX_PROGRESS.md. mc_udp.py đã modified từ lượt trước, không sửa trong lượt này; BaslerBridge cũng là thay đổi trước. Không sửa Device Map, Ladder, Encoder D400/401, model, calibration, ROI.

V1.6 — VERIFIED MAILBOX SCHEMA + GX WORKS2 AUTO DATA TEST LADDER DESIGN, PENDING OPERATOR REVIEW.
