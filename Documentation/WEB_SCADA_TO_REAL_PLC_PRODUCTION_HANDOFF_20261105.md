# Web SCADA → PLC Executor v3 production handoff — 2026-11-05

Status: **BLOCKED**. Source PC đã có authority/readback/reconciliation gates mặc định
NO_WRITE/NO_MOTION và encoder Source2 offline. Operator báo receiver Source2 đã được
nạp và Check Program PASS, nhưng source tree này chưa có Online Compare/readback để
xác minh độc lập; vẫn chưa có một Job production hợp lệ.

## Source đã tích hợp

- `gateway/plc/auto_executor_v3.py`: target Build `20261105`; decode D3701/D3702
  little-word đúng `DMOV K20261105 D3701`; phân biệt SENT, ACKNOWLEDGED,
  ACCEPTED, EXECUTING, MOTION_ONLY_HOLD_125, FAULT, UNCERTAIN, PHYSICAL_DONE.
- `gateway/plc/production_authority.py`: READ/WRITE_AUTHORIZED/MOTION_PERMITTED
  độc lập; machine identity, manager grant, single-writer, epoch/lease, HOLD310,
  build, recipe/calibration/source2 và durable-journal gates; audit hash-chain;
  coherent read-only snapshot D3180/D3000/D3100/D3700/D3720/D4000.
- `backend/production_control.py`: control tối thiểu qua backend session Manager +
  CSRF + loopback; authorize/revoke chỉ ghi PC-side authority, không MC WRITE.
- `START_BLISTER_SYSTEM.ps1` / `RUN_BLISTER_SYSTEM.py`: mode
  `LOCAL_REAL_ONE_JOB` cần explicit capability và `BLISTER_MACHINE_ID`; mặc định
  vẫn `LOCAL_REAL_READ_ONLY`. Remote mode không có production authority.
- Dashboard hiện hữu hiển thị capability/grant/write/motion và có hai thao tác
  Manager `Authorize one Job` / `Revoke`; browser không có MC transport.

## Writer và quyền

Transport live duy nhất hiện có là `gateway.plc.mc_udp.MCMailboxUDPExchange`, chỉ
allowlist Mailbox D1000-D1063 và các block read-only đã duyệt. Lock owner hiện hữu
là `gateway.job_gateway.MailboxWriterOwner`. Một writer chỉ được tạo sau khi chính
writer revalidate launcher state, manager grant, machine ID, Build/status snapshot,
epoch/lease, journal và eligibility ngay trước transaction. UI grant tự nó không
đặt `write_authorized=true`.

## Blocker có bằng chứng

1. `gateway/plc/result_mailbox.py` đã có pure encoder Source2 `(2,2)` với 64 word,
   identity, class mapping và CRC; LIVE transport vẫn bị khóa. PLC Source2 loaded là
   operator evidence, chưa có Online Compare/readback revision mới trong workspace.
2. Hai recipe trong `vision/config/product_recipes` đều `PROPOSED`; canonical runtime
   công bố `production_allowed=false`.
3. Machine/TCP calibration và pick target production vẫn invalid; không có Job
   Vision production đủ eligibility để authorize.
4. Chưa có live coherent readback chứng minh PLC thật đang chạy Build 20261105.
5. HOLD310 recovery write M892/M897 chưa chạy và chưa được mở; source hiện chỉ hoàn
   thiện read-only reconciliation/audit. Không có Force, D200 write hoặc M894 giả DONE.

## Verification offline

- 11/11 focused authority/backend tests PASS plus 15/15 auth and 11/11 MC
  transport tests PASS: build word order, wrong build, State125 != DONE,
  class mapping, independent authority gates, HOLD/epoch/source2/UNCERTAIN blocks,
  durable empty reconciliation và audit tamper detection.
- 97/97 dashboard tests PASS.
- Python AST (6 file) PASS; PowerShell parser PASS.
- Không socket, PLC, Camera, Launcher, QD75 hoặc servo được gọi.
- Một số suite legacy ghi trực tiếp `.runtime` trong project không chạy được do
  Windows ACL của execution context (`WinError 5`); không được báo PASS.

## Thao tác ngắn nhất để gỡ blocker

PLC specialist phải phê duyệt và native-compile contract Mailbox production source 2
(bao gồm numeric conversion Quality→Executor), sau đó GX/real read-only xác nhận
D3700=3 và D3701/D3702=20261105. Song song, operator phải phê duyệt recipe thật và
machine/TCP calibration. Chỉ khi canonical runtime tạo một Motion Job valid mới chạy
Launcher local one-job, đăng nhập Manager, authorize đúng Job ID; writer vẫn phải
revalidate mọi gate trước khi có thể gửi.

Verdict: **BLOCKED**.
