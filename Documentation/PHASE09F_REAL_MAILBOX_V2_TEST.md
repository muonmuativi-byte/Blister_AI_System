# PHASE 09F — ONE REAL MAILBOX V2 TEST / RevD readiness

Trạng thái ngày 2026-10-31: **PREPARED, PHYSICAL LIVE WRITE BLOCKED**.

## RevD evidence đã đọc

- `D:\PLC\phase30_revD_clean\RevD_CLEAN.gxw`: SHA-256 `0812EB598F943324693FE24D97DB8C0B1EF7212940B4C43A74EA969BF4456819`.
- `MAIN_GX_EXPORTED.csv`: SHA-256 `B201B7762507B93CFC33CCD9679AB8FC8167AE1C37DE58CB78278CB770BED084`.
- Native normalized opcode/operand 1488/1488 match.
- `RUNTIME_TRACE.jsonl` run `692058e0eeb54bfda285773d16a10845`: GS02, GS06, GS07, GS08 và GS16 PASS trong GX Simulator only.
- Các kết quả cũ NOT_RUN/failed vẫn là lịch sử; không được đổi thành PASS. Không có GS01–GS16 toàn bộ PASS.

Simulator evidence không chứng minh RevD đang MATCH CPU vật lý. Chưa có physical CPU RevD Online Compare acceptance, receiver READY thật, epoch/lease hợp lệ và motion/output isolation acceptance. Thông tin pin đã thay/Error1600 không còn xuất hiện hiện chỉ là operator report; bằng chứng này chưa tự mở write gate.

## Runner

`scripts/phase09f_mailbox_v2_test.py` dùng codec chính thức, source1 `SIMULATED_TEST`, TEST mode1, D1063 invalidate → D1000..D1062 stage → D1063 commit cuối; ACK D1100..D1115 phải ổn định/CRC/full correlation/count. Timeout hoặc response mơ hồ => `UNCERTAIN`, không resend.

Live approval hiện bind vào exact `RevD_CLEAN.gxw` hash và chỉ ghi nhận năm GS đã chứng minh. Approval còn bắt buộc physical CPU RevD compare, receiver READY, recovery, nonzero epoch/lease, battery clear và physical motion/output isolation. `writer.lock` được enforce cho toàn bộ attempt; một writer thứ hai bị từ chối trước journal/network.

Launcher `RUN_BLISTER_SYSTEM.py` không gọi runner này và không có PLC WRITE path.

## Lệnh tương lai sau approval

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B -m scripts.phase09f_mailbox_v2_test --live --sequence <SEQUENCE_DA_DUYET> --approval-package 'D:\PLC\phase30_revD_clean\RevD_CLEAN.gxw' --approval-record 'Documentation\PLC_PHASE30_REVD_LIVE_MAILBOX_V2_APPROVAL.json' --confirm 'I APPROVE ONE MAILBOX V2 TEST WRITE'
```

Không chạy lại khi kết quả `UNCERTAIN`; thực hiện reconciliation read-only với PLC specialist. Hiện chưa có approval record nên lệnh vẫn trả `BLOCKED — NO PLC WRITE`.
