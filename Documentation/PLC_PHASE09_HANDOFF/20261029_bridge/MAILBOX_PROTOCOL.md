# Mailbox Camera AI / PC → PLC — V1.6 DATA TEST

Mốc 24/10/2026. Tài liệu bàn giao đang phát triển, không phải chứng nhận vận hành.

## Quyền ghi và layout
- PC ghi D1000–D1063. PLC không ghi/xóa D1063.
- PLC ghi D1100–D1115. PC chỉ đọc ACK.
- Chi tiết đủ 80 word và 4 test vectors nằm trong MAILBOX_V1_6.csv và sheet Mailbox.
- uint16 little-endian; uint32 word LOW trước HIGH. UUID dùng byte canonical ghép cặp little-endian.
- Protocol version 2, magic 0xB116; TEST mode 1; source 1 SIMULATED_TEST. Source 2 AI chưa chấp nhận.

## CRC và COMMIT
- CRC32 reflected IEEE, polynomial 0xEDB88320; init 0xFFFFFFFF, xorout 0xFFFFFFFF.
- Payload: đúng D1000–D1060, 61 word =122 byte, low byte mỗi word trước high byte. Lưu CRC LOW/HIGH tại D1061/D1062.
- ACK: đúng D1100–D1113, 14 word =28 byte. Lưu CRC LOW/HIGH tại D1114/D1115.
- COMMIT=(uint32(sequence)%65535)+1. COMMIT0 không hợp lệ; sequence phải khác0.
- PC hạ COMMIT0 trước khi thay payload; ghi payload và CRC; cuối cùng ghi COMMIT. Giữ bản ghi cho đến khi nhận ACK khớp.
- PLC snapshot A/B, so sánh đủ64 word rồi kiểm tra token, seq copy, schema, CRC, epoch, receipt, lease, highwater và identity trước accept.
- BMOV không chứng minh ACK atomic qua Ethernet/MC. PC phải đọc ổn định và xác minh ACK CRC, sequence, payload CRC.

## Status
0 IDLE; 1 ACCEPTED_TEST; 2 DUPLICATE; 3 UNKNOWN; 4 LEASE/STALE;
5 NOT_READY; 6 INCOMPLETE/CRC/TOKEN; 7 FULL; 8 EPOCH;
9 SEQUENCE_CONFLICT; 10 SCHEMA; 11 IDENTITY_DUPLICATE.
Quality1 OK,2 MISSING,3 BROKEN,4 WRONG_MODEL đều là dữ liệu test có thể nhận với status1; không phải lệnh motion.

## Giới hạn phải xử lý tiếp
Epoch và lease do PLC quản lý, không echo vô điều kiện từ PC. Manager, timeout, persistence và reset chưa hoàn tất.
Receipt lookup trước lease cho retry; cùng epoch/seq/CRC không tăng count. Cùng seq khác CRC lỗi9.
Cache4 slot không tự bỏ lịch sử. Cần chốt policy đầy cache: vector gốc seq104 có READY1 nhưng Ladder hiện dùng count<4.
Khi TEST OFF, đường ACK hiện chưa hoàn chỉnh. Không dùng bộ này để kết nối live trước review.
