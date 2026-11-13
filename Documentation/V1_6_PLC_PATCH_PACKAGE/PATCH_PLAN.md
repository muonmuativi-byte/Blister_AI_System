# Patch package — COPY offline only / NOT DOWNLOAD READY

Đọc `../VISION_V1_6_REAL_INTEGRATION_REVIEW.md` trước. Network numbering thật TBD sau export GXW. Các bậc sau là tham chiếu Markdown, không gán số network GX giả.

| Phần cần sửa trên COPY | Thay đổi thiết kế | Điều kiện hoàn tất |
|---|---|---|
| Bậc1 Auto ON/OFF | DATA TEST không dùng M26/M27/M200/Y81. LocalTestEnable mặc địnhfalse riêng, không PC-writable; không gọi M15 khi tắt TEST. | Audit đường enable/disable và HMI, không thay safety circuit |
| Bậc2 ACK init | Bỏ echo epoch/lease và reset status0 mỗi scan. ACK staging riêng; READY từ local isolation/initialization/capacity. | PLC-owned epoch/lease/CRC/retention được duyệt |
| Bậc3 receive | Bỏ D1010→D200, SET M201, PLC write D1063. Dùng double snapshot, validate, immutable TEST queue/receipt. | Toàn bộ validate matrix pass trong GX simulator |
| Bậc4..6 routing/motion | Không reachable từ TEST/staging/ACK/quality. AUTO MOTION riêng vẫn khóa. Không thêm RST motion để che đường SET còn tồn tại. | Cross-reference toàn bộ Y/M/U8/ZP/FB/interrupt/GOT |
| Manual/completion background | M96/M92/M100/M104/M108 không tự kéo TEST state vào AUTO; xem cả các routine trước step451. | Review export toàn bộ, không chỉ đoạn thêm |

## Memory chưa phân bổ

TX64word/ACK16word đang là proposed D1000..1063/1100..1115, chưa approved. Cần xác minh overlap cả BMOV/FMOV/DMOV/ranges/indexZ/indirect writes, refresh, file registers, HMI macros và initialization.

| Symbol | Dung lượng đề xuất | Owner / trạng thái |
|---|---:|---|
| StageA, StageB | 64word mỗi buffer | PLC internal / UNALLOCATED |
| AckBuf | 16word | PLC internal / UNALLOCATED |
| TestQueue | tối thiểu theo capacity duyệt; simulator4×64word | immutable accepted TEST snapshots / UNALLOCATED |
| ReceiptCache | seq2+CRC2+status1+identity24word mỗi entry, thêm metadata | capacity/retention TBD, đầy thì khóa READY; không âm thầm bỏ dedup |
| Epoch, Lease, Count, Highwater | uint32 mỗi trường | PLC-owned, retention/reset/overflow TBD |
| LocalTestEnable, IsolationVerified, State, Validated, Timers | chưa gán M/D/T | không dùng M26/M200 hoặc TX flag làm bằng chứng isolation |

Không ấn định lease2s hoặc queue4 là thông số PLC đã nghiệm thu; đó là policy simulator. Chọn timer, scan budget CRC và receipt capacity sau audit thực.

## State machine và validate

INIT(block READY) → WAIT → RECEIVE StageA → scan kế STABILITY StageB → VALIDATE → SNAPSHOT TEST-only → BUILD_ACK → PUBLISH → WAIT_CHANGE.
StageA/B khác nhau hoặc commit0: đợi/restart snapshot, không count. CRC/token/copy sai: error6, không queue. Format/source/mode/flags/UUID sai:10. Epoch sai:8. Duplicate seq+CRC trả receipt (accepted→2), không count; seq conflict/highwater:9. Lease sai/timeout:4. Isolation/readyfalse:5. UNKNOWN:3. Identitylặp:11. Queuefull:7. Accept:1 và count+1 đúngmộtlần.

Receipt tra trước lease cho retry đã accept: không reject bản cũ hợp lệ chỉ vì PLC đã advance lease. Tuy nhiên không được bypass epoch. Không tự bỏ history khi tắt TEST; reset đổi epoch và bắt PC reconcile. ACK content coherent và CRC riêng, không dựa vào BMOV atomic với MC.

## CRC32 implementation contract cho người PLC

Khởi tạo crc=0xFFFFFFFF; với mỗi word theo địa chỉ tăng, xử lý low byte rồi high byte: crc XOR byte, lặp8bit, nếu bit0=1 thì logical-right-shift1 XOR0xEDB88320, khác thì logical-right-shift1; cuối XOR0xFFFFFFFF. CRC payload61word/ACK14word. Đây là thuật toán, chưa là routine QCPU biên dịch. Không dùng arithmetic signed shift; test bằng vectors, gồm bit31 set. Không dùng tổngword hoặc copy CRC nhận vào làm kết quả validate.

COMMIT unsigned modulo65535; so sequence uint32 bằng high-word unsigned rồi low-word unsigned hoặc routine tương đương đã chứng minh. UUID so đủ24word identity. Host ns uint64 chỉ lưu/display, không timebase PLC. Không wrap epoch/lease/count/highwater; khóa và yêu cầu reconcile khi hết miền số.

## GX simulation và Device Monitor

Theo dõi D1000..1063, D1100..1115, symbolic State/Stage/CRC/queue/receipt/count; hiển thị TEST_DATA_ONLY. Quan sát cả M26/M200/M201..M210, M1..M25, Y81/Y84..Y8F và toàn bộ motion/vacuum outputs tìm được qua cross-ref; giám sát ZP.PSTRT*/U8 writes trong trace. Danh sách hiện có không được coi là đầy đủ.

Test101OK→count1;102MISSING→2;103BROKEN→3;104WRONG_MODEL→4, đúngACKCRC và immutablequeue. Duplicate không tăng count; badCRC/partial/noCOMMIT/wrongcopy/token/source/epoch/lease/UNKNOWN/queuefull đều không enqueue; mất ACK retry không doublecount; reset epoch mới không replay cũ. TESTenable/disable không làm thay đổi motion outputs/command buffers. Chỉ là kịch bản cần chạy trên GX simulator/COPY, chưa chạy ở đây.

Deliverables còn thiếu từ người PLC: Ladder/IL export có step numbers, full memory/GOT audit, label bindings, CRC and unsigned routines, compile report, simulator trace + negative test results, motion isolation review và backup/readback approval. Không download gói này.
