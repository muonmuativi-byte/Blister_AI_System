# Current schema notice — 2026-10-22

This document preserves the original v1 implementation evidence. Current codec is v2;
use [the complete v2 map and Ladder review](VISION_V1_6_FINAL_MAILBOX_LADDER.md).
Existing used offsets are unchanged; old reserved words46..59 now carry explicit
counts/status/invalid geometry fields. Do not replay old v1 journals into v2.

# V1.6 — PC→PLC RESULT HANDOFF OFFLINE RUNNABLE

2026-10-22. Chỉ TEST/SIMULATED, không PLC connection/write, không download Ladder,
không đổi Enable Online Change, Auto Refresh, parameter hoặc motion. Không nối vào Vision GUI.

## 1. Audit và mailbox PROPOSED

Đọc AGENTS/context, báo cáoV1.5.1, object_contract, MCreader, PLC_DEVICE_MAP và
AXIS4_MC_ENCODER_AUDIT. Không tìm thấy GXW/GX3/GXP, Ladder/device-comments export
hoặc GT SoftGOT project trong các file project đã khảo sát. Không thể xác minh
current AUTO, nguồn ghi hoặc vùng free chỉ từ tài liệu. File map cũ ghi nhiều TBD;
D400/401 nay có evidence mới từ operator/log đọc, không suy ra vùng lân cận free.

| Vùng/chức năng | Evidence hiện có | Quyết định lượt này |
|---|---|---|
|D400–401|USER mirror Md.101 và log MC|Không viết/đổi|
|D30–31, D570–571|Được nhắc trong handoff Auto Refresh, thiếu export|TBD ownership, không dùng|
|D100–101, D104–105|Tương quan vị trí đã điều tra; semantic chưa chốt|Không dùng|
|ZP.PSTRT4 / positioning No.3|Theo USER về conveyor speed mode|Rung thực TBD, không gọi|
|JOG/M20/M21/Y8E/Y8F, RUN/STOP, Vacuum|Lịch sử tham chiếu, thiếu current cross-reference|Không gửi bất kỳ request tới M/Y, không gán địa chỉ mới|
|D1000–1063 PC→PLC|**PROPOSED, SIMULATOR ONLY**|Chưa xác minh free/retentive/configured range|
|D1100–1115 PLC→PC|**PROPOSED, SIMULATOR ONLY**|PC chỉ đọc; PLC-owned|
|Scratch, queue, TEST enable, boot epoch/timer|Symbolic, chưa cấp D/M/T|TBD, không phân bổ ngầm|

Không sửa PLC_DEVICE_MAP thành approved. Địa chỉ đề xuất không đè trực tiếp các
vùng đã biết, nhưng **không phải kết quả cross-reference đạt**. Write allowlist LIVE
vẫn NONE APPROVED. Các địa chỉ trên chỉ phục vụ simulator/packet preview.

## 2. MC và giới hạn implementation

[Mitsubishi SH-080811ENG-Y §5.1.1–5.1.3](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080811eng/sh080811engy.pdf)
liệt kê Batch Write1401/0000 và Batch Read0401/0000; quyền ghi khi CPU RUN phụ thuộc
Enable online change (FTP, MC Protocol). MC response endcode0 chỉ xác nhận giao thức,
không chứng minh Ladder nhận kết quả hoặc cơ cấu đã xử lý. Không thay setting đó.

Mở rộng **pure codec** trong gateway/plc/mc_udp.py: D-word read/write frame và
response parser, dùng route Binary3E hiện có; giữ nguyên reader/socket/readconfig.
Word little-endian; DWORD low-word trước; headerlength/payload/endcode được kiểm tra.
Response write bình thường không có data payload. Các lỗi mạng/timeout được test
bằng simulator, không tạo MCnetworkclient thứ hai.

MailboxWriter mặc định DRY_RUN chỉ trả bytes. Chỉ modeSIMULATED cho phép gọi exchange
in-memory; modeLIVE bị từ chối, CLI không có --live. **Chưa có live writer transport**:
sau operator duyệt cần nối qua transport hiện có với endpoint/sender validation,
allowlist đã review, timeout0.5s và operator gate riêng. Một thuộc tính simulation_only
không phải security boundary trước code tùy ý; CLI phát hành không có socket path.
Không tự bật khả năng live chỉ từ chữ approved trong config.

## 3. Wire contract v1 — fixed64 words

PC→PLC tại TX+offset. ProposedTX=D1000. Bản ghi không chứa motion command/target.

| Offset | Width | Ý nghĩa |
|---|---:|---|
|0|1|Magic0xB116|
|1|1|Protocol version1|
|2 /3|1+1|test_mode=1 / source_mode=1 SIMULATED_TEST|
|4–5|2|transaction_sequence uint32, >0, không wrap tự động|
|6–7|2|PLC boot_epoch echo|
|8–9|2|PLC-issued lease token echo|
|10|1|quality_code0UNKNOWN/1OK/2MISSING/3BROKEN/4WRONG_MODEL|
|11|1|validity=1 TEST_DATA_ONLY, KHÔNG AI_VERIFIED|
|12|1|reason0=test fixture,1=UNKNOWN fixture|
|13|1|encoder validity=0 INVALID|
|14–15|2|encoder raw storage0 khi invalid, semantic NULL chứ không phải position0|
|16–23|8|vision_session_id UUID128|
|24–31|8|tracking_generation UUID128|
|32–39|8|object_uid UUID128|
|40–43|4|host handoff timestamp uint64 ns, metadata only|
|44–45|2|sequence copy, phải bằng4–5|
|46–60|15|Reserved0|
|61–62|2|CRC32 của byte little-endian words0..60|
|63|1|result_ready/commit token:0=incomplete; seq%65535+1=published|

UUID dùng16canonical UUID bytes, từng cặp byte thành LEword; không dùng Python
UUID.bytes_le. Timestamp domain trong PC journal (`SIMULATED_HOST_TEST_CLOCK`
cho fixture); PLC không dùng timestamp PC để kiểm tra stale. CRC dùng CRC32/ISO-HDLC
(reflected0xEDB88320, init/final xorFFFFFFFF, tương thích zlib.crc32), không phải MAC.
CRC giảm rủi ro incomplete/corruption, không chống malicious writers hoặc chứng minh atomicity thật.

ACK16words tại ProposedD1100:
0magic,1version,2TEST_ready,3status,4–5boot_epoch,6–7current lease,
8–9ack_sequence,10–11payloadCRC echo,12–13acceptedTESTcount,14–15ACKCRC(words0..13).
PC đọc hai snapshot giống nhau và CRC hợp lệ; chưa có bằng chứng atomicity thực PLC scan.
ACKstatus:0IDLE,1ACCEPTED_TEST,2DUPLICATE_ACCEPTED,3UNKNOWN_REJECTED,4STALE,
5NOT_READY,6INCOMPLETE,7QUEUE_FULL,8EPOCH_MISMATCH,9SEQUENCE_CONFLICT,
10INVALID_TEST_RECORD,11DUPLICATE_OBJECT. Tất cả PROPOSED; chưa áp dụng motion.

## 4. Handshake và recovery

1. PC queue bounded8 (test policy), kiểm tuổi queue tối đa2s bằng localclock.
2. Đọc ACK stable để lấy TESTready/epoch/lease. Ghi journal PREPARED + fullUUIDs,
   seq, bodywords và source **fsync trước mọi write frame**.
3. Ghi commitWORD=0, chờ MC response; ghi63payloadwords, chờ response; ghi commitWORD
   cuối. Không dựa vào atomic DWORDcommit. Chỉ một giao dịch in-flight.
4. PLC scan snapshot hai lần ổn định, verify CRC/seq/schema/epoch/lease/TEST/state,
   reject UNKNOWN, duplicateobject, queuefull; không kích hoạt output.
5. PC chỉ DELIVERED khi ACK đúngepoch+seq+payloadCRC và accepted/duplicateaccepted.
   DELIVERED nghĩa PLC mailbox TEST nhận, không phải sản phẩm đã gắp/phân loại.

UDP timeout: tối đa3attempt, luôn kiểm ACK trước retry, giữ nguyên seq/body. Mất
response sau commit nhưng PLC đã nhận → ACK đúng kết thúc, count không tăng lần2.
Không ACK → UNKNOWN, chặn giao dịch mới cho tới reconciliation. Network/endcode
failure không nâng thành DELIVERED. Default simulator không retry qua socket.

PLC reset: epoch khác → UNKNOWN_PLC_RESET, không tự resend. PLC phải cung cấp epoch
không tái sử dụng qua powercycle/download; cơ chế retentive/boot counter cần duyệt.
PC restart: journal đọc lại, nextsequence tăng, recover chỉ đọc/đối chiếu ACK, không
blind replay; journal hỏng/truncated → refuse startup, không truncate tự sửa.
Queue in-memory chưa PREPARED không được hứa bền qua PC crash; không ghi DELIVERED
cho những record đó. Caller phải dùng journal/upstream để quyết định gửi lại.
Vision Reset: generation mới tạo identity khác; TrackID T00001 không là globalID.
Sameobject/session/generation với seq mới bị duplicateobject rejection. Generation
mới không chứng minh đó là vỉ vật lý mới, nhất là tracking hiện còn phân mảnh.

Lease token PLC cấp/rotate theo timer riêng2s (TEST policy, không productiontolerance)
để chặn UDP cũ; freshness này chỉ là mailbox transaction age, không age của AI evidence.
ACK đọc/scan timer simulator cập nhật lease khi hết hạn. Sau terminalreceipt đổilease.
Duplicate cùngseq/body được trả receipt cũ, không bị đếm lại dù lease đã đổi.
Seqcũ khácpayload/reorder/staleepoch bị từ chối. Không tự wrapseq/epoch/counter.

Simulator giữ receipt/UID sets trong RAM cho test ngắn. PLC thật cần review bounded
receipt/dedup retention, high-watermark, queuecapacity, restart và single-PC-owner.
Không tuyên bố exactly-once qua mất điện hoặc multiple senders khi chưa chốt các phần này.

## 5. Ladder/HMI thiết kế offline (KHÔNG download-ready)

Chỉ ký hiệu symbolic; không gán M/Y/T/scratch chưa duyệt:

```text
R0 BOOT:
  TEST_RECEIVE_ENABLE := FALSE until reviewed test setup is enabled locally
  establish new persistent BOOT_EPOCH; invalidate STAGING_COMMIT / ACK / scratch
  if epoch provenance unknown -> TEST_READY := FALSE
R1 TEST_READY:
  := CPU_RUN AND TEST_RECEIVE_ENABLE AND mailbox_configuration_reviewed
  (NOT an input to motion-permit, servo, vacuum or AUTO_PICK)
R2 LEASE_TIMER:
  on expiry rotate LEASE_TOKEN, restart TEST timer, publish ACK snapshot/CRC
R3 STAGING:
  if COMMIT=0 -> discard pending snapshot
  otherwise copy fixed64words to SCRATCH_A; next scan copy SCRATCH_B
  require A=B, same nonzero COMMIT, valid CRC and sequence copy
R4 VALIDATE:
  require protocol/test/source, epoch, fresh lease and TEST_READY
  check receipt/high-watermark, object identity, reserved/encoder-invalid fields
  UNKNOWN -> REJECT; queue full -> REJECT; otherwise enqueue TEST display record
R5 ACK:
  publish epoch + sequence + payloadCRC + status + TEST accepted count + ACKCRC
  ACK is receipt only; retain dedup evidence through allowed retry window
R6 HMI_CONSUME_TEST:
  display TEST record; retire TEST queue item only under reviewed display policy
  NO ZP.PSTRT / JOG / Y coil / servo / conveyor / vacuum / AutoPick branch
```

Q04-specific CRC routine, scratch/BMOV behavior vs MC concurrent update, scanbudget,
retention and buffer allocation are **TBD for GX implementation/review**. Python
simulator invokes two logical scans; it does not emulate firmware scheduling or
validate Ladder compilation. No current AUTO Ladder modified or project copy fabricated.

HMI read-only display of sequence, qualitycode, TEST source, TEST_DATA_ONLY,
encoderINVALID/calibrationPROVISIONAL/syncUNSYNCHRONIZED, READY/ACK/REJECT,
status/error and acceptedTESTcount. Never label count as actual products sorted.
Do not bind TEST qualitycode to any existing routing or physical output rung.

## 6. Offline test evidence

Source: extended mc_udp.py codecs; new result_mailbox.py, result_mailbox_sim.py,
scripts/result_handoff_demo.py and tests/test_result_mailbox.py. Vision object contract,
tracker, model, calibration, BaslerBridge and encoder transport unmodified this turn.

104 PASS/0FAIL/0SKIP =32MC +21Axis4 +15sync +22mailbox +14V1.4.
Mailbox tests cover4codes,UNKNOWN, multipleUID/generation, duplicates/conflict,
stalePC/PLClease,missingACK/restart, lostcommitresponse,PLCnotready/reset,
incomplete/unstablemultiword,noCOMMIT,PC/PLCqueuefull,writepermissiondisabled,
nonallowlistedaddress,endian/endcode,tornACK,networkerror,journalcorruption.
Socket blocked in tests; simulator not PLC hardware. Negative MC permission code
0xC000 used as synthetic error only; not a claimed hardware permission error number.

Verified command in Windows PowerShell, self-contained:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.result_handoff_demo --simulate
```

Actual output: `.runtime/result_handoff/SIMULATED-20261022T061910685926Z/`:
result.json contains4SIMULATEDfixtures and4DELIVERED receipts; journal.jsonl stores
PREPARED/DELIVERED, fullUUID associations; mc-packets.json stores exact requestframes.
acceptedTESTcount=4. Without --simulate CLI is DRY_RUN packet preview. No LIVE flag.

## 7. Operator approvals trước mọi live test

1. Supply current GXbackup/project, all-device cross-reference incl indexed/indirect
   access and blockMOV ranges, devicecomments, moduleAutoRefresh and GOT device list.
   Confirm D1000..1063 / D1100..1115 truly free or choose reviewed alternatives;
   configuredrange/retention and every reader/writer must be checked.
2. Approve wire layout/code meanings/TTL/epoch/queue/dedup and a dedicated DATA TEST
   enable/state path. Reserve scratch/queue/timer addresses separately. Prove no
   reference from testmailbox to current AUTO/motion outputs.
3. Review/compile isolated Ladder design and HMI on project copy; baselinebackup,
   PLC/HMI compare, CRC testvectors and online-write-setting review. **No automatic
   setting change or download authorized by this document.**
4. Explicitly approve exactendpoint/mailbox/scope/number ofwrites and gated live
   transport integration. Start with stationary machine, fixtureUNKNOWN reject then
   each of4TESTcodes; observe ACKsequence/count/HMI and confirm outputs unaffected.
   Timeout means stop/reconcile, not create newsequence and resend blindly.

No hardware command supplied now because mailbox allocation/Ladder/writepermission
are not approved. Next operator action: provide GX/GOT cross-reference package and
approve or replace PROPOSEDmailbox addresses. No need to rerun Vision or motor.

HEAD705ecff; changes remain unstaged/uncommitted. git diff --check PASS.
**VISION V1.6 — PC→PLC RESULT HANDOFF OFFLINE RUNNABLE.**
