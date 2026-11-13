# PLC → Web SCADA: cập nhật mới sau GX Works2 native

## Thay đổi so với gói gửi trước

- GX import MAIN đã được người vận hành hoàn thành trên bản sao offline, báo Rebuild All/Compile không lỗi.
- Có GX-export CSV `MAIN_Phase30_revC_GX_EXPORTED.csv`, PDF Ladder 174 trang, Cross Reference 70 trang (Entire project); file GXW thực tế **chưa được gửi**.
- Bộ so sánh chính thức in `normalized_equal=False` do địa chỉ Step khác (END 3445 so với 3448). Kiểm tra độc lập xác minh **1471/1471 lệnh opcode/toán hạng/trình tự trùng khớp**; bảng offset kèm theo.
- Đối với Web SCADA, điều này nâng bằng chứng của source native nhưng **không mở quyền ghi PLC thật hay gán terminal DONE production**.

## Device ownership ở mức hiện có

| Vùng | Trách nhiệm | Web SCADA được làm gì |
|---|---|---|
| D1000..D1063 | PC→PLC Mailbox V2 transport (nguồn hợp đồng Mailbox riêng) | mock/codec/test; không write live |
| D1100..D1115 | PLC→PC ACK transport | giải mã, kiểm tra CRC, status, identity; chưa coi là DONE |
| D1470 | PLC receipt/history used | diagnostic read-only |
| D1472..D1473 | PLC highwater seq32 | diagnostic read-only |
| D1474..D1475 | PLC accepted count32 | diagnostic read-only |
| D1480..D1483 | PLC epoch/lease32 | diagnostic read-only |
| D3184 | PLC execution queue used | diagnostic read-only |
| D3461..D3466 | PLC bridge diagnostic | read-only mock; không command |
| D3472..D3535 | active full-identity snapshot | diagnostic only; không atomic |
| D3540..D3603 | latest terminal identity snapshot | diagnostic only; có thể bị ghi đè/mất event |

## Blocker chung

Giao thức terminal journal retained + generation/sequence + publish_commit + PC durable ACK vẫn chưa có địa chỉ được phê duyệt. Native Cross Reference mới chỉ xác nhận phạm vi source project; chưa kiểm toán tags HMI/GOT, đường ghi MC, retained memory. Vì vậy chỉ làm PC offline/mock đến khi PLC simulator và production gates đạt.

Ngoài ra Ladder còn rung TEST simulation `M400/M401` ở Step 467; **không nạp bản này lên PLC thật để coi đó là isolation proof.**
