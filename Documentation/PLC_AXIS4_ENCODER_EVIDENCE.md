# Hồ sơ Axis 4 — evidence và bàn giao encoder cho Vision

Ngày 2026-10-17. **OFFLINE REVIEW / AXIS 4 DATA NOT VERIFIED.** Không đọc/ghi PLC, sửa Ladder/Device Map, thay parameter hoặc chạy motion. Đây là hồ sơ bằng chứng, không phải device map mới hay cấu hình adapter.

## 1. Phạm vi đã kiểm tra và mức xác minh

Đọc `AGENTS.md`, `PROJECT_CONTEXT.md`, `PLC_DEVICE_MAP.md`, `HARDWARE_INTEGRATION_HANDOFF.md`, `HARDWARE_BOM_STATUS.md`, các phần liên quan trong `ELECTRICAL_ARCHITECTURE.md`, `WIRING_CHECKLIST.md`, `COMMISSIONING_CHECKLIST.md`, draft `VISION_PLC_ENCODER_HANDOFF_DRAFT.md`, source `gateway/plc/interface.py`.

Tìm cả file ignored trong repo/.runtime: chưa thấy project GX Works2 (.gxw/.gx2/.gxp/.gpj…), Ladder export hoặc parameter QD75MH4 để truy vết Axis 4. Kết luận chỉ trong phạm vi project này; không có nghĩa operator không có file ở thư mục khác. Chưa review được rung thực hoặc cấu hình đang nạp. Cần operator cung cấp bản sao/export, không tự kết nối để lấy.

Quy ước: **VERIFIED — USER** = người dùng xác nhận thiết kế/phần cứng; **VERIFIED — SOURCE** = kiểm tra được file/code; **VERIFIED — MACHINE** chỉ khi có cấu hình thực + phép kiểm chứng phù hợp. **TBD** = chưa đủ evidence cho máy. Manual xác nhận ý nghĩa field của thiết bị, không chứng minh giá trị/mapping của máy này.

| Evidence | Kết luận được phép |
|---|---|
| User hiện tại: Q04UDEHCPU, QD75MH4, Axis1/2/3 XYZ, Axis4 conveyor | VERIFIED — USER cho phân công thiết kế; chưa kiểm chứng tham số/station/cáp từng axis. |
| User: conveyor chạy liên tục, mục tiêu gắp NG đang chuyển động, sensor hoãn | Yêu cầu vận hành/thiết kế được xác nhận; chưa chứng minh rung chạy liên tục hoặc khả năng flying pick. |
| Device Map: QD75MH4 Start XY `0080H`, QY42P `0000H`, QX42 `0040H` theo bàn giao SW-MC-01 | Giá trị lịch sử cần đối chiếu I/O Assignment hiện tại; chưa xác nhận slot/index/địa chỉ tín hiệu Axis4. Không suy ra buffer/device từ Start XY. |
| Device Map: MC đọc D100=833, so GX cùng giá trị theo user | Evidence giao tiếp một word được bàn giao; không chứng minh actual Axis4, scaling hoặc đồng bộ. |
| D100:D101 và D104:D105 từng đối chiếu current feed Axis1/2 | Chỉ tương quan số học; không nhân rộng stride địa chỉ sang Axis3/4. Không gán lại ý nghĩa D100/D104. |
| Source PLCInterface | Có7field normalized tổng quát, không có actual Axis4/timestamp sample/encoder epoch. Không dùng position_x/speed thay Axis4. |
| Vision P1/P4/V1.2 logs và báo cáo | Có pixel/BOARD PROVISIONAL, camera clock và tracking. Chưa encoder/clock PLC/BOARD→MACHINE/TCP. User báo V1.2 đã hoàn thành; chưa có evidence hardware mới để nâng calibration/machine flags. |

Sai lệch tài liệu: BOM2026-09-28 còn QD77MS4 và Y=HG-KR13; HW-R02/Device Map mới hơn ghi QD75MH4 và Y=`HG-KRO53B`. Một số đoạn hardware handoff còn Vision chưa integrated/sensor-trigger concept, đã cũ so với Vision LIVE và sensor DEFERRED hiện tại. Giữ nguyên tài liệu gốc, không dùng các dòng cũ làm cấu hình máy; tên motor Y cần ảnh nhãn thật, không tự sửa ký tự O/0.

## 2. Chọn đúng đại lượng vị trí

Không gộp: đích/vận tốc được ra lệnh, vị trí theo lệnh module, vị trí feedback motor, và dịch chuyển thật của mặt băng/vỉ. Motor feedback vẫn không tự chứng minh belt không trượt hoặc vỉ không trượt.

Đối chiếu [manual Mitsubishi QD75MH, IB(NA)-0300117-B](https://dl.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300117/ib0300117b.pdf):

- Trang5-142: `Md.101 Real current value` liên hệ current feed và deviation; manual ghi cập nhật1,7ms. Đây không phải chu kỳ PC đọc được.
- Trang9-70: khi speed control, `Pr.21` quyết định cập nhật, giữ hoặc zero Current feed value (`Md.20`). Chưa biết setting Axis4.
- Trang5-24…5-25: cần đối chiếu `Pr.1 Unit setting`, `Pr.2 AP`, `Pr.3 AL`, `Pr.4 AM` của đúng axis.

Đây là các tên mục cần xem, **không phải địa chỉ đã duyệt**. Chưa chọn Md.101 làm nguồn runtime: cần đúng revision/module, semantics theo chế độ hiện tại, parameter, rung/refresh và bằng chứng đọc. Không trừ trực tiếp droop pulses khỏi engineering units bằng code nếu chưa hiểu conversion. Encoder resolution vật lý và pulse unit sau quy đổi có thể là hai đại lượng khác; không lấy số encoder catalog làm pulse/mm.

## 3. Bảng bàn giao hiện tại

Địa chỉ cột dưới là **địa chỉ máy đã xác minh**, không điền số tra manual thay thế. Kiểu/unit là kiểu của dữ liệu gốc cần chứng minh; khi chưa có để TBD. Không phân bổ D/M/Y mới.

| Tên dữ liệu | Nguồn PLC/QD75 hoặc evidence cần có | Địa chỉ đã xác minh | Kiểu | Đơn vị | Ý nghĩa | Chu kỳ đã biết | Trạng thái |
|---|---|---|---|---|---|---|---|
| CPU/module/axis binding | User + I/O Assignment + system/station setting | Không áp dụng | Model/axis index | — | Q04UDEHCPU/QD75MH4; Axis4 conveyor | Cấu hình | VERIFIED—USER; MACHINE TBD |
| Slot / Start I/O No. | PLC Parameter → I/O Assignment, module tree | Chưa; lịch sử `0080H` | Slot/hex | — | Định danh module; không phải địa chỉ encoder | Cấu hình | TBD |
| Positioning unit | Axis4 Basic parameters | TBD | Enum gốc TBD | mm/inch/degree/pulse: chưa chọn | Quy ước engineering unit | Cấu hình | TBD |
| Mode chạy liên tục | Rung Start/Stop + data No./control system đang dùng | TBD | Enum/logic TBD | — | Speed/JOG/lặp positioning hay cơ chế khác: chưa biết | Scan/task TBD | TBD |
| Commanded position/speed | Nguồn lệnh trong rung/positioning data | TBD | TBD | TBD | Setpoint; không phải feedback đo | TBD | TBD |
| Current feed value | Axis4 module monitor + rung/refresh | TBD | TBD | TBD | Giá trị theo semantics module/mode; cần kiểm tra cập nhật | TBD tại PLC/PC | TBD |
| Actual feedback position | Candidate Real current value/servo feedback; cần truy vết | TBD | Width/sign/order TBD | TBD | Vị trí feedback motor, chưa phải belt mm | Manual candidate1,7ms; hệ thống TBD | TBD |
| Encoder count/resolution | Nhãn motor + servo parameter/document đúng model | TBD | Width/sign TBD | count; count/rev TBD | Count thô hay đã quy đổi phải phân biệt | TBD | TBD |
| Electronic gear/scaling | Axis4 AP/AL/AM + servo settings + truyền động | TBD | Numerator/denominator/type TBD | mm/count TBD | Liên hệ count→motor→pulley→belt | Cấu hình | TBD |
| Direction/sign | Parameter chiều + định hướng cơ khí + evidence đã có | TBD | Quy ước dấu TBD | +/− | Chiều đi từ camera tới pick có làm count tăng không | Cấu hình/evidence | TBD |
| Reset/rollover/epoch | Rung current-value change/HOME/powerup + datatype | TBD | TBD | count/unit gốc | Nhận biết bước nhảy do reset, không nhầm chuyển động | Theo sự kiện TBD | TBD |
| Position sample timestamp/sequence | Task lấy mẫu/latch/refresh hiện hữu nếu có | TBD | Clock/tick/type TBD | s hoặc ticks TBD | Thời điểm nguồn lấy vị trí, không phải inference time | TBD | TBD |
| Module READY / servo READY | Monitor/status và rung decode riêng | TBD | Bit/word mask TBD | — | Module sẵn sàng khác từng servo sẵn sàng | TBD | TBD |
| Axis4 RUN/BUSY/in-speed | Monitor/control status + rung hiện hữu | TBD | Bit/enum TBD | — | Lệnh chạy/BUSY/vận tốc thực phải phân biệt | TBD | TBD |
| Axis4 alarm/warning/error | Module/servo monitor + codebook/rung | TBD | Bit/code TBD | — | Báo nguồn, mã, latch/reset; thiếu dữ liệu=UNKNOWN | TBD | TBD |
| Actual velocity | Feedback vận tốc hoặc đạo hàm vị trí đã xác minh | TBD | TBD | mm/s hoặc rpm TBD | Không sử dụng tốc độ đặt làm tốc độ thực | TBD | TBD |
| Feedback age/quality | Sample time + transport time + disconnect policy | Chưa implement | TBD | ms/TBD | Fresh/stale/missing; TTL chưa duyệt | TBD | TBD |
| BOARD→MACHINE/TCP | Mốc đo hai hệ + hồ sơ đầu hút | Không áp dụng | Transform/offset TBD | mm | Biến đổi geometry; bbox center chưa phải PICK | Theo calibration | TBD |
| Camera→pick và pick window | Đo cùng hệ MACHINE, mép vùng reachable | Không áp dụng | Geometry TBD | mm | Khoảng dọc conveyor và vùng XYZ tiếp cận được | Theo setup | TBD |

Không field telemetry Axis4 nào hiện đạt VERIFIED—MACHINE. Mỗi dòng khi chốt phải đính kèm file/ảnh, revision, axis, rung/parameter, người kiểm tra và ngày. Nếu source chưa có trong Ladder, ghi **chưa có**, không tự bổ sung mapping.

## 4. Rà soát XYZ và điều kiện hình học

| Hạng mục | Hiện biết | Còn thiếu để kiểm tra offline |
|---|---|---|
| Hướng X/Y/Z | Concept X song song conveyor, Y ngang, Z thẳng đứng | Ảnh/sơ đồ gốc MACHINE và mũi tên +X/+Y/+Z thực; không suy dấu từ ảnh camera |
| Cơ khí/hành trình | XYZ gantry + vacuum được user chốt | Lead vít me/gear, usable stroke X/Y/Z, giới hạn mềm/cứng, kích thước reach và vùng cấm |
| HOME/OPR | Chưa có rung/parameter | Method/direction/speed/creep/DOG/offset/OP address và điều kiện HOME complete; không thực hiện HOME để thu bằng chứng lượt này |
| Interlock | Hồ sơ checklist chưa chứng minh nghiệm thu | Sơ đồ FLS/RLS/DOG/E-stop/STO/brake Z/vacuum; polarity, rung xử lý và safe-state hiện có |
| Đầu hút | Z mang vacuum | TCP so với trục Z, đường kính/capture envelope, offset, Z tiếp xúc và Z tránh va chạm |
| Vị trí camera/pick | Camera cố định đầu conveyor; lens→mặt đo155mm theo user | 155mm không phải camera→pick. Cần tọa độ mốc mặt đo, vùng gắp và conveyor vector trong cùng hệ |
| Calibration | P1 diagnostic RMS0,640585/max0,886487mm bằng thước1mm, PROVISIONAL | Dung sai được duyệt, uncertainty, BOARD→MACHINE ít nhất3mốc không thẳng hàng + điểm độc lập; chưa machine-ready |

Hoàn thiện Vision feature không tự nghiệm thu sai số máy. Encoder đúng vẫn chưa đủ flying pick: cần hình học/TCP, clock alignment, độ trễ, trượt, chất lượng và interlock/commissioning riêng. V0 vẫn NOT_EVALUATED, chưa quyết định OK/NG thực.

## 5. Operator cung cấp theo từng bước — chỉ bản sao offline

**Bước1 — xác định đúng project.** Mở bản sao GX Works2 đã lưu, không Online/Read/Write/Test Operation. Gửi (a) tên project, CPU type, revision/ngày backup và ngày nạp PLC gần nhất nếu có; (b) toàn trang `PLC Parameter → I/O Assignment` có slot/type/model/points/Start XY; (c) cây `Intelligent Function Module` hiển thị QD75MH4/Start I/O No. Nếu file cũ, ghi rõ chưa xác nhận khớp PLC. Không bấm Save/Apply parameter vào project gốc.

**Bước2 — riêng Axis4.** Gửi các trang Axis4 Basic parameters (unit/AP/AL/AM), Detailed parameters (đặc biệt mục current feed trong speed control), OPR, servo/system setting và station/axis assignment. Kèm toàn bảng positioning data/starting data mà rung conveyor gọi. Tên menu tùy version/công cụ positioning; giữ tiêu đề cửa sổ, số axis và cột đơn vị. Có thể export parameter/report từ bản sao nếu ảnh không đủ.

**Bước3 — truy rung hiện hữu.** Gửi PDF/Ladder export có rung số và comment cho: khởi tạo module; conveyor Start/Stop/direction/speed; chọn positioning data; servo ready/alarm; copy/refresh position về CPU; HOME/current-value change/reset/powerup. Kèm cross-reference của các thanh ghi được đọc/ghi và module auto-refresh nếu dùng. Cần nhìn cả điều kiện trước/sau rung, không chỉ một con số monitor. Không dùng D100/D104 suy ra Axis4.

**Bước4 — chứng minh actual và timestamp.** Nếu đã có screenshot/trace monitor từ lần vận hành trước, gửi current feed, actual/real current value, deviation, mode, READY/RUN/alarm cùng cột Axis4 và đơn vị; kèm thời gian/chu kỳ nếu trace ghi được. Screenshot đồng thời hai giá trị không chứng minh sample đồng bộ camera. Nếu chưa có trace, đánh dấu thiếu; chưa yêu cầu chạy motor hay tạo kết nối mới. Cần xem task/scan/refresh có lấy snapshot nhất quán nhiều word và timestamp tại nguồn không. PC receive time chỉ là thời gian nhận.

**Bước5 — cơ khí và XYZ.** Gửi ảnh nhãn amplifier/motor conveyor, gearbox ratio, roller/pulley effective diameter hoặc pitch/số răng; sơ đồ truyền động. Gửi bảng XYZ theo mục4, trang OPR/limits của cả3axis và bản vẽ camera→pick có gốc/đơn vị. Số đo chưa có ghi TBD; không lấy từ hình phối cảnh để tính mm.

Trước mắt chỉ cần **ba ảnh của Bước1 và hai trang Axis4 Basic/Detailed ở Bước2**. Sau đó mới xác định chính xác rung/parameter tiếp theo cần xem, tránh chụp toàn bộ GX Works2 không có mục tiêu.

## 6. Điều kiện chuyển sang thiết kế tích hợp

Phải biết nguồn feedback thực, datatype/unit/scale/sign, reset/wrap/epoch, binding đúng Axis4, chu kỳ nguồn/PLC/PC và clock uncertainty. Muốn ghép ảnh cần vị trí ở thời điểm capture trong cùng timebase, không dùng tốc độ đặt × thời gian inference. Readback motor chỉ đại diện belt/vỉ trong giới hạn trượt đã kiểm chứng. Deadline/TTL và sai số cho phép cần user duyệt; chưa tự đặt giá trị.

Bản draft giao tiếp Vision trước đó giữ nguyên; hồ sơ này bổ sung evidence, không tạo API/địa chỉ mới. Chỉ sau khi kiểm tra offline xong mới đề xuất riêng phạm vi read-only; flying pick/PLC AUTO/motion chưa mở.

## 7. Kết quả lượt này

HEAD705ecff, toàn bộ thay đổi trước đó giữ nguyên. Chỉ thêm hồ sơ này và cập nhật context/progress. Không có source thay đổi nên không chạy lại101tests (đó là checkpoint V1.2, không phải test PLC). Kiểm tra diff và hash Device Map/tài liệu gốc/source PLC để xác nhận bảo toàn. **AXIS 4 HANDOFF — PENDING GX WORKS2 EVIDENCE.**
