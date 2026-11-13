# PROMPT — GỬI CHATBOX THIẾT KẾ WEB SCADA

Tôi gửi `PLC_PHASE30_REVC_NATIVE_TO_WEB_SCADA_20261030.zip`, là **bản cập nhật bằng chứng GX Works2 native** cho PLC Phase 30 Revision C. Hãy đọc `00_READ_FIRST.md`, `01_NATIVE_VERIFICATION_REPORT.md`, `02_PLC_TO_WEB_SCADA_UPDATE.md` và các file trong `evidence/` trước khi đề xuất thay đổi PC.

**Đã xác minh:** 1471/1471 lệnh Instruction List của GX-export trùng opcode, toán hạng và thứ tự với Candidate C. Số Step đổi: Candidate END 3445, GX native END 3448; original comparator so cả Step nên `normalized_equal=False`, nhưng không tìm thấy khác biệt opcode/toán hạng. Có PDF Ladder 174 trang và native Cross Reference 70 trang từ GX Works2. Người vận hành báo Rebuild All/Compile 0 lỗi, nhưng chưa cung cấp GXW binary và compile/Check Program logs. Python regression 15/15 PASS.

**Phạm vi làm việc ngay:** kiểm toán PC repo; chuẩn hóa Mailbox V2 transport ACK vs ACCEPTED_TEST vs execution vs terminal DONE; adapter typed words 16/32-bit LOW-first; xử lý FULL=7 giữ nguyên identity; durable DB/outbox/idempotent retry và reconnect; mock/simulator-only diagnostic polling. Không viết PLC production, không cấp địa chỉ PLC mới, không dùng D3465 hoặc D3540..D3603 để xác nhận DONE production.

**Vẫn BLOCKED:** terminal journal/commit/event sequence/ACK địa chỉ, PLC retentivity, GOT/HMI/MC writer access, GX Simulator2, QD75 physical feedback/safety. Các cổng này cần phối hợp với chatbox PLC. Không tuyên bố giao thức PLC-PC production được APPROVED.

Hãy phản hồi ngắn gọn: (1) phần backend hiện có phù hợp/chưa phù hợp, (2) bản kế hoạch hoặc patch PC offline/mock có kiểm thử, (3) các địa chỉ/field cần PLC phê duyệt để khóa Interface Contract cuối. Không thay đổi behavior production nếu chưa có bằng chứng.
