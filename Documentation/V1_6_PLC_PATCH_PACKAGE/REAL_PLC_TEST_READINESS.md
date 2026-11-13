# V1.6.1 — Checklist tiếp nhận GXW và điều kiện REAL DATA TEST

Ngày 2026-10-23. Hiện tại **LIVE BLOCKED / AUTO MOTION LOCKED**. Preflight Python không xác nhận Ladder hoặc cấp quyền WRITE. Không thay schema v2 khi người PLC đang triển khai.

## Hồ sơ phải nhận

- GXW mới, revision/ngày/người bàn giao, SHA256; bản backup trước sửa và diff/change list.
- Export toàn bộ MAIN/scan/subroutine/FB/interrupt thành Ladder PDF hoặc Instruction List có step/network; không chỉ chụp phần mailbox.
- CPU/I/O/Network/Intelligent Module parameters, Auto Refresh, device initial values, latch/retention; device use/cross-reference gồm indirect/index/block writes.
- GOT/SoftGOT project hoặc danh sách device/macros/scripts, tất cả writer/reader của D1000..1063, D1100..1115 và scratch.
- Compile/error report, GX simulation trace của các vector/negative cases; routine CRC32/unsigned arithmetic và scan-time budget.

## Gate chặn LIVE (phải có evidence, không chỉ đánh dấu checkbox)

| Gate | Tiêu chí PASS | FAIL/BLOCKED |
|---|---|---|
| Project identity | Hash/revision khớp export và bản operator định thử | Chỉ có file nhị phân chưa đọc Ladder |
| Memory ownership | D1000..1063 PC-owned; ACK PLC-owned; full80word + staging/cache/queue không xung đột | PLC xóa D1063; overlap refresh/HMI/block hoặc audit thiếu |
| RECEIVE | COMMIT-last; hai snapshot ổn định, đủ64word | COMMIT<>0 là tiêu chí duy nhất |
| VALIDATE | Magic/version/TEST/source, seq/copy/token, CRC payload, UUID, flags, epoch/lease, age, dedup/capacity | Chỉ kiểm quality1..4; echo CRC thay tính CRC |
| SNAPSHOT | Queue DATA TEST bất biến; count tăng một lần; duplicate không enqueue | D1010→D200 hoặc SET M201 routing |
| ACK |16word, status đúng, PLC epoch/lease, count, CRC riêng; PC đọc hai bản đồng nhất | Status luôn0, ACKCRC thiếu, epoch/lease echo PC |
| Isolation | TEST_READY độc lập, defaultfalse, mọi TEST path không dẫn tới motion | M26/M200/Y81 hoặc M14/M17/M22/M23/M24 vẫn liên thông TEST |
| Reset/retry | Epoch mới sau restart, lease theo PLC clock, receipt retention/overflow rõ, PC reconcile | Replay cũ có thể tạo tác động lần2 |
| GX verification | Compile PASS + trace negative tests + review isolation | Chỉ Python simulator PASS |
| LIVE authorization | Duyệt map/backup/isolation/transport một owner và kế hoạch thử cụ thể | Chưa có approval hoặc LIVE sender chưa triển khai |

Các lỗi mô tả trong handoff cũ tiếp tục là BLOCKER tới khi export GXW mới chứng minh đã sửa. Không tự đánh dấu chúng đã tồn tại trong binary GXW cũ: trạng thái cũ vẫn GXW_LADDER_NOT_VERIFIED.

## Bài test sau khi mọi gate và quyền thao tác được duyệt riêng

1. Trước hết chạy COPY/GX simulator, không download: 101OK,102MISSING,103BROKEN,104WRONG_MODEL; compare toàn bộ word với vectors. Đó là fixture SIMULATED_TEST, không AI quality thật.
2. Fault tests: UNKNOWN/invalid source, badCRC, seqcopy/token sai, partial/noCOMMIT, oldepoch/lease, duplicate/conflict, multipleUID, lostACK/retry, reset, queuebusy. Không tăng count ngoài accepted mới; không xuất motion.
3. Review trace toàn bộ outputs/commands trước-trong-sau, kể cả direct U8/ZP.PSTRT/FB/HMI và vacuum mapping thực. Không chỉ xem Y81 hoặc snapshot cuối. Không dùng RST output để che đường SET còn tồn tại; không sửa safety circuit.
4. Sau approval download riêng và approval PC WRITE riêng: operator đưa thiết bị vào điều kiện thử không chuyển động đã được người phụ trách máy xác nhận; DATA TEST riêng, Auto Motion khóa. Chạy một TEST transaction, đối chiếu CRC/status/count/snapshot, rồi mới lần lượt4fixture. Chưa có lệnh LIVE để chạy trong gói này.
5. PASS chỉ cho PC→PLC→ACK DATA TEST trong revision đã kiểm tra; không mở quality thật hoặc AUTO Pick & Place.

## Abort / rollback

Sai checksum/epoch, snapshot thay đổi, timeout hoặc count không đúng → dừng gửi mới, giữ journal UNKNOWN để reconcile, lưu packet/log/revision; không tạo sequence mới nhằm ép thành công. Bất kỳ motion trigger từ TEST → FAIL và dừng thử theo quy trình an toàn của máy, không dùng Python để dừng motor. Không tự phục hồi GXW/parameters hoặc ghi zero toàn mailbox. Restore backup chỉ do người PLC thực hiện sau phê duyệt, xác nhận state/epoch và so sánh readback.

## Lệnh preflight offline đã chạy

Windows PowerShell, tự chuyển thư mục:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.plc_integration_preflight
```

Exit0 = local offline checks PASS, **không phải LIVE ready**. JSON/Markdown dưới `.runtime/plc_integration_preflight/run-*`; gate LIVE vẫn BLOCKED. Không có `--live`, socket bị chặn trong khi chạy kiểm tra. Thiếu golden vectors hoặc test fail → exit1. Output folder đã tồn tại bị từ chối, không ghi đè artifact.
