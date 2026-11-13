# ONE_JOB Launcher và Source 2 — offline closeout 2026-11-05

Trạng thái cuối: **FIXED OFFLINE / BLOCKED FOR LIVE JOB**. Không có Camera, PLC,
Launcher hardware, MC WRITE hoặc motion nào được chạy trong lượt này.

## Root cause Launcher

Root cause **PROVEN**. Các lần ONE_JOB trong `system_gui` đều dừng trước khi tạo
session với `LOCAL_REAL_ONE_JOB requires BLISTER_MACHINE_ID`. GUI đã chuyển mode và
`-EnableProductionAuthority`, nhưng không chuyển Machine ID. Vì PowerShell kiểm tra
tham số trước session commit, `active.json` tiếp tục chỉ tới session READ_ONLY
`8f2f0db8-e1d5-4214-a313-2655460e8e05`; đó không phải mode bị hạ xuống.

Đường sau sửa:

`Dropdown LOCAL_REAL_ONE_JOB + Machine ID` → `LifecycleClient.start()` →
`start_request.json` → `START_BLISTER_SYSTEM.ps1 -Mode LOCAL_REAL_ONE_JOB
-EnableProductionAuthority -MachineId ...` → state v3 có
`requested_mode=effective_mode=mode=LOCAL_REAL_ONE_JOB`.

Launcher vẫn khởi tạo `plc_write_enabled=false`, `auto_motion_enabled=false` và
`mailbox_production_enabled=false`. Chế độ local ONE_JOB nay cũng được phép reuse
đúng backend local khỏe mạnh; remote backend/origin vẫn theo kiểm tra cũ.

## Source 2 wire

Trước sửa, encoder chính thức `encode_record()` chỉ chấp nhận TEST `(1,1)`; không có
production encoder. Đây là **CONTRACT_MISMATCH phía PC** với contract mới operator
bàn giao.

`encode_production_record()` nay tạo đúng 64 word, `D1002=2`, `D1003=2`, sequence,
epoch, lease, ba UUID identity đầy đủ, timestamp, sequence copy, executor class đã
map riêng (`OK=1, MISSING=2, WRONG_MODEL=3, BROKEN=4`), signed coordinate/encoder,
CRC32 trên D1000–D1060 và commit cuối D1063. Hàm bắt buộc REAL_LIVE, APPROVED recipe,
quality valid và explicit Source2 approval. Đây chỉ là codec: `MailboxWriter` vẫn từ
chối LIVE và không có sender production nào được nối.

Kết luận PC encoder: **CONTRACT_MATCH OFFLINE** cho các trường được bàn giao và
legacy Mailbox V2 layout. Việc receiver Source2 đã nạp/Check Program PASS là evidence
do operator cung cấp; source tree này không có Online Program Compare hoặc readback
revision mới để xác minh độc lập.

## Authority và eligibility

Grant được gắn thêm với Launcher session, Web auth session, Machine ID, đúng Job ID
và expiry tối đa 10 phút. Grant cũ, sai session hoặc sai Job đều chặn WRITE. UI grant
chỉ ghi PC authority record; single writer vẫn phải revalidate Build, coherent PLC
snapshot, HOLD, epoch/lease, journal và eligibility ngay trước transaction.

HOLD310/recovery thực tế: **NOT VERIFIED trong lượt này**. Không đọc PLC mới và không
ghi M892/M897. Session READ_ONLY cũ chỉ chứng minh trạng thái đã STOP và safety flags
false; không chứng minh recovery hiện tại.

Không có REAL_LIVE production Job eligible. Evidence hiện lưu vẫn cho recipe
`PROPOSED`, calibration `UNVALIDATED`, target invalid, encoder/capture sync chưa hợp
lệ và chưa có fresh coherent Build 20261105/readiness/source2 readback. Vì vậy
authority phải trả BLOCKED dù Launcher ONE_JOB có thể khởi động.

## Verification

- 85 Python focused tests PASS: Launcher, PowerShell lifecycle, Source2 codec,
  Mailbox TEST regression, authority/backend, Executor v3 và Gateway.
- 15 auth tests PASS.
- 97 Dashboard tests PASS.
- PowerShell parser PASS; Python in-memory compile PASS.
- Một lệnh `node --test` bị sandbox `spawn EPERM`; chạy cùng file trực tiếp bằng
  `node tests/dashboard.test.cjs` PASS 97/97.
- Một lần chạy thêm Motion Job suite cho thấy 3 failure cũ do fixture hiện bị
  fail-closed thành REJECTED; các file đó không bị sửa trong lượt này và kết quả đó
  không được tính PASS.

## Thao tác UI hiện hữu

1. Mở `RUN_BLISTER_SYSTEM.py`, chọn `LOCAL_REAL_ONE_JOB`, nhập `Machine ID`, đánh dấu
   xác nhận camera, nhấn `START SYSTEM`.
2. Trên Web SCADA đăng nhập Manager, nhập `Machine ID`, confirmation chính xác
   `AUTHORIZE ONE PRODUCTION JOB`, chọn `Motion permitted` chỉ khi quy trình vật lý
   cho phép, rồi nhấn `Authorize one Job`. Nút hủy là `Revoke`.

Các thao tác này chưa đủ để gửi: writer còn phải có một Job ID eligible và mọi gate
runtime PASS. Verdict hiện tại: **BLOCKED**, chưa `READY_FOR_ONE_LIVE_JOB`.
