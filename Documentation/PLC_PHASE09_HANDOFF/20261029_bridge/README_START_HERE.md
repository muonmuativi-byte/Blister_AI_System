# BÀN GIAO PC VISION → PLC PHASE 12 — ĐỌC FILE NÀY TRƯỚC

Bản bàn giao ngày 29/10/2026. **Đây là source và thiết kế bridge OFFLINE, không phải GXW đã patch, không phải nghiệm thu servo thật.**

## Nhóm A — có 5 file gửi Codex

1. `phase09a_build_jobs.py` — **source gốc** adapter detection → JSON Job Phase09A.
2. `phase09a_detections_demo.json` — **input gốc**.
3. `phase09a_jobs.json` — **output chạy lại từ source gốc**, `generated_utc` thay đổi theo lần chạy (không phải bản gốc nguyên-byte).
4. `MAILBOX_PROTOCOL.md` — **protocol V1.6 DATA TEST gốc**.
5. `MAILBOX_V1_6.csv` — **register layout và 4 test vectors gốc**.

Ngoài ra có `PHASE09A_OFFICIAL_SOURCE_SCHEMA_AND_TESTVECTORS.md` mô tả từng field/kiểu/đơn vị/nguồn; `phase09a_jobs_legacy.DERIVED.schema.json` là **JSON Schema mới suy ra từ source** để kiểm tra output, không phải artifact gốc và không phải schema LIVE.

## Nhóm B — review offline, chưa sửa GXW

- `PHASE12_BRIDGE_DESIGN_REVIEW_OFFLINE.md`: mapping TX/ACK, owner, điểm móc vào Ladder cũ, các block network đề xuất dạng **symbolic** và test acceptance. Review các bước M306, D1328..1391, receiver ACK; giữ nguyên Phase08–12 đã pass.
- `bridge_reference_model.py`, `test_bridge_reference_model.py`: **Python model offline** của ACK/queue/busy/dedup/timeout/reset, tuyệt đối không có socket hoặc write PLC. Mọi test output đều **không tương đương GX Simulator2**.
- `test_phase09a_contract.py`: test đúng source Phase09A.
- `SHA256SUMS.txt`: fingerprints file trong package.

### ĐÃ XÁC MINH

- Chạy lại source Phase09A: 1 job `DEMO_FRAME_001:0`, center `[170.0,165.0]`, no PLC write / no motion.
- CRC32 TX + ACK cho Seq101..104 từ CSV: 4/4 đúng bằng Python.
- Python offline regression: **22/22 PASS** (5 Phase09A + 17 bridge reference model).
- Operator đã báo Job108 class2 Phase12 mô phỏng Motion Request→SIM DONE→READY PASS ở phiên trước.

### CHƯA XÁC MINH

- Chưa có trong session: `Documentation/PHASE12_BRIDGE_PATCH_SPEC.md`, `pr_29_Phase12.gxw`, PDF tương ứng.
- Không có patch GXW, compile/GX Simulator2 cho **bridge mới**. Không có proof Mailbox V2→AUTO multi-job end-to-end.
- Source2 AI LIVE của giao thức TEST hiện **reserved/rejected**. Không được sửa CSV chỉ để bỏ qua validator, và không coi `ACCEPTED_TEST` là `Motion DONE` hoặc `Job DONE`.
- Không nghiệm thu QD75MH4 DONE thực, servo XYZ hoặc an toàn.

## CÁCH CHẠY Ở MÁY CODEx / WINDOWS

Trong PowerShell ở thư mục giải nén:

```powershell
py .\phase09a_build_jobs.py --input .\phase09a_detections_demo.json --output .\phase09a_jobs.regenerated.json
py -m unittest -v test_phase09a_contract.py test_bridge_reference_model.py
```

Chỉ tạo file JSON và chạy test **offline**. Không cần PLC, không mở mạng. Không chạy script legacy `phase09c4_* --send-demo` để tích hợp Vision.

## HÀNH ĐỘNG CẦN TỪ CODEX & PLC SPECIALIST

1. Đặt nhóm A vào đường dẫn project được **Codex phê duyệt**, giữ nguyên source gốc/commit hash; không tự giả định đó là đường dẫn đã tồn tại trong `D:\Blister_AI_System`.
2. Đọc `PHASE12_BRIDGE_PATCH_SPEC.md` đang có ở máy của Codex, so sánh với review này; báo chỗ bất đồng về source2, ACK, queue, motion policy.
3. Đưa bản `pr_29_Phase12.gxw` và PDF Ladder xuất **cùng bản** tới cuộc trao đổi PLC; chạy Xref trước khi quyết định cấp địa chỉ mới và sửa network.
4. Lưu phiên bản GXW mới trên bản sao, compile/rebuild và chạy GX Simulator2 để tạo bảng test **mới** cho bridge; không ghi “PASS GX Simulator” nếu chưa có ảnh/log tương ứng.
5. Duy trì vùng `D1000..1063` chỉ PC gateway ghi, `D1100..1115` chỉ PLC ghi; dùng bridge **PLC-owned** để dispatch job nội bộ khi được phê duyệt.

**Điều kiện bàn giao đạt:** Codex có source/schema legacy chính xác và review bridge tái lập được OFFLINE. **Chưa đạt:** bridge trong Ladder Phase12 được build + Simulator PASS.
