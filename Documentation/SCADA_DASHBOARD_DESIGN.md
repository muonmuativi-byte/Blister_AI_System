# Thiết kế Dashboard / Web SCADA — Blister AI System

Ngày: 2026-09-07 · Trạng thái: **bản thiết kế để thống nhất trước khi triển khai**.

## 1. Mục tiêu, phạm vi và cơ sở thiết kế

Xây dựng giao diện giám sát công nghiệp desktop-first cho hệ thống kiểm tra và phân loại vỉ thuốc. Giai đoạn hiện tại dùng mô phỏng để hoàn thiện luồng dữ liệu; PLC, VisionPro và thiết bị thật được tích hợp sau. PLC giữ điều khiển thời gian thực, chuyển động và an toàn. Web và AI không có đường ghi PLC trong phạm vi thiết kế này.

Tài liệu chỉ đề xuất kiến trúc, hợp đồng dữ liệu và lộ trình. **Chưa triển khai giao diện, xác thực, migration, xuất Excel hoặc gửi email.** Không có trang Cửa 1, Cửa 2 hay cấu trúc thiết bị không thuộc máy phân loại vỉ.

Các nhãn sử dụng:

- **Có trong code:** đã thấy mã nguồn, không đồng nghĩa đã chạy thành công với database.
- **Cần bổ sung:** đề xuất cho Web SCADA, chưa được triển khai.
- **Tích hợp sau:** cần thiết bị hoặc thông số máy được xác minh.

Cơ sở đọc: `backend/main.py`, `database/service.py`, `database/repository.py`, `database/migrations/001_runtime.sql`, `core/models.py`, `core/alarms.py`, `gateway/main.py`, `gateway/plc/fake_plc.py`, `vision/interface.py`, `vision/simulator.py`, `ai_agent/`, `dashboard/`.

### 1.1. Hiện trạng cần biết trước khi triển khai

Code đang ở giữa quá trình chuyển từ bảng legacy trong `public` sang schema `blister`. Backend mới có snapshot theo phiên; gateway mới tạo sample, sản phẩm và chuyển trạng thái alarm trong cùng transaction. Dashboard và một số test vẫn theo hợp đồng cũ.

Ở lần kiểm tra chỉ đọc ngay trước yêu cầu thiết kế: schema `blister` chưa được tạo; API mới trả 503; tiến trình cũ còn ghi bảng legacy. Bộ test Python lỗi import các hàm đã bị thay thế. Kết quả 35 test đạt trong tài liệu đợt 2 là **mốc cũ**, không xác nhận code hiện tại. Đây là kết quả kiểm tra trước đó, không phải kiểm tra runtime mới trong lần viết tài liệu này.

Các sai lệch đã thấy trong code cần xử lý trước giao diện mới:

| Sai lệch | Hệ quả / yêu cầu thiết kế |
|---|---|
| UI kiểm tra `OK + NG == total_checked`; backend còn tính ERROR/TIMEOUT | UI có thể từ chối thống kê hợp lệ; dùng công thức mục 6 |
| UI chưa nhận ENDED/DISCONNECTED | Không thể hiện đúng phiên đã kết thúc hoặc thiết bị mất kết nối |
| UI gọi API riêng theo nhiều chu kỳ | Trạng thái, tổng sản lượng và alarm có thể thuộc các thời điểm khác nhau |
| `/latest-alarm` là sự kiện cuối, có thể là CLEARED | Không dùng endpoint này để quyết định còn alarm hay không |
| Backend phục vụ `/dashboard/`; UI còn URL localhost cố định | Chuyển frontend sang URL tương đối cùng origin; xem lại nhu cầu Live Server riêng |
| `/machine-data` hiện chỉ trả tối đa một mẫu; một số summary đổi trường | Cần kiểm thử tương thích, không chỉ giữ tên route |
| AI lấy snapshot lần nữa với `run_id` tùy chọn | Phải khóa ID phiên đã chọn để tránh trả mức đánh giá của phiên khác |

## 2. Kiến trúc tổng thể

```text
FakePLC / PLC adapter ──> Gateway ──> PostgreSQL
Vision simulator / VisionPro adapter ──┘      │
                                            ├─> FastAPI: snapshot, lịch sử, quyền
                                            │       ├─> Web SCADA cùng origin
                                            │       └─> AI service ──> Ollama local
                                            └─> Worker: watchdog, Excel, email outbox
```

Giữ FastAPI, PostgreSQL, HTML/CSS/JavaScript hiện có; không cần đổi framework hoặc thêm hệ thống hàng đợi ngoài ngay. Worker là tiến trình phụ trách việc nền, không nằm trong vòng điều khiển PLC. Mọi giao dịch nghiệp vụ đi qua service/repository; frontend và AI không truy cập database trực tiếp.

Một bộ quy tắc dữ liệu dùng chung cho snapshot, bảng, biểu đồ, Excel và AI. Quyền kiểm tra phía server. Các task chậm không giữ request giám sát hoặc transaction ghi dữ liệu mở lâu.

### 2.1. Ràng buộc simulation-first và adapter

Đây là yêu cầu kiến trúc của người dùng, áp dụng cho mọi bước triển khai tiếp theo. Dashboard, backend nghiệp vụ, database nghiệp vụ, event, alarm, AI và reporting phải phát triển độc lập với PLC device addresses.

```text
FakePLC ───────────┐
                  ├─ PLCInterface → normalized machine model ─┐
MitsubishiPLC ─────┘                                          │
  [mapping/decode/scaling chỉ trong adapter phía server]       ├─ Domain services → API → Web/AI/Report
Vision Simulator ─┐                                          │
                  ├─ VisionInterface → normalized result ────┘
VisionPro adapter ┘
```

- Frontend không nhận/đọc/ghi địa chỉ Mitsubishi; không có form nhập device address hoặc API đọc/ghi raw address dành cho dashboard. Widget bind vào tên nghiệp vụ như `running`, `speed`, `servo_ready`, `product_id`, `result`.
- Mapping địa chỉ, giao thức, kiểu word/bit, byte order và scaling thuộc adapter/cấu hình thiết bị phía server. Thay mapping không đổi frontend, schema nghiệp vụ, luật alarm hoặc báo cáo; chỉ thay cấu hình/adapter và kiểm thử chuyển đổi.
- FakePLC và MitsubishiPLC phải thực thi cùng PLC interface và trả cùng model chuẩn hóa. Vision Simulator và VisionPro adapter phải trả cùng contract kết quả Vision. Không để adapter thật rò kiểu dữ liệu hoặc mã lỗi riêng của SDK vào hợp đồng UI.
- Domain service ghi event/alarm theo ý nghĩa nghiệp vụ, không theo địa chỉ thanh ghi. Database có thể lưu tham chiếu phiên bản cấu hình adapter để truy vết, nhưng không dùng địa chỉ PLC làm khóa nghiệp vụ cho widget/alarm/product.
- Khi đổi SIMULATION sang REAL, giữ layout/API/domain contract; chỉ chọn adapter, mapping đã xác minh và capability metadata. Chức năng chưa được adapter hỗ trợ hiển thị NOT_AVAILABLE thay vì viết một frontend riêng.

### 2.2. Nguồn, chất lượng và giới hạn code hiện có

SIMULATION là **nguồn dữ liệu**, UNKNOWN/NOT_AVAILABLE là **chất lượng hoặc khả năng cung cấp**, không phải ba trạng thái loại trừ lẫn nhau. Một tốc độ mô phỏng có thể fresh nhưng vẫn phải mang source=SIMULATION. UNKNOWN dùng khi chưa xác định được; NOT_AVAILABLE dùng khi trường/chức năng chưa được cung cấp hoặc chưa được xác minh để sử dụng. Giá trị chưa có là null kèm lý do, không tự đổi thành 0, STOP, false hoặc NO_ALARM.

Contract đích cần có source, timestamp/received_at, quality/reason, schema/config version và đơn vị đã xác minh cho dữ liệu liên quan. REAL chỉ được gắn khi có nguồn adapter thiết bị thật; từng tag vẫn có quality riêng. Ngưỡng, tốc độ, vị trí, confidence, thời gian xử lý và xác nhận phân loại trong mô phỏng không phải thông số nghiệm thu máy thật.

Đối chiếu code hiện có:

- `gateway/plc/interface.py` mới có `read_data()` chưa khai báo kiểu trả về. `core.models.Machine` là nền model chuẩn hóa nhưng nhiều trường số/bool bắt buộc, chưa biểu đạt đầy đủ null/quality/NOT_AVAILABLE. Cần hoàn thiện contract và kiểm thử adapter; chưa thể tuyên bố đã tuân thủ đầy đủ.
- `vision/interface.py` đã trả `Inspection`; đây là điểm chung để VisionPro adapter tuân thủ. Các mặc định camera/model/thời gian của mô phỏng phải được adapter thật cung cấp đúng hoặc đánh dấu chưa có, không kế thừa như dữ liệu xác minh.
- Chưa thay model/API trong bước tài liệu này. Khi triển khai quality/capabilities phải đồng bộ schema, service, frontend và contract tests, bảo toàn route cũ khi có thể.

### 2.3. Supervisory control và kiểm chứng ranh giới

Web SCADA thực hiện supervisory monitoring/control; PLC giữ realtime, interlock và safety. Nếu mở rộng control ở bước sau, web chỉ gửi **ý định nghiệp vụ** qua API được phân quyền → command service → adapter. PLC có quyền từ chối theo trạng thái/interlock; UI phải phân biệt yêu cầu đã nhận, đã được thiết bị xác nhận, bị từ chối và timeout/không rõ kết quả. HTTP thành công không chứng minh máy đã thực hiện lệnh. Retry không được tự gây lệnh chuyển động lặp.

Không chuyển vòng điều khiển, timing phân loại hoặc interlock sang JavaScript/backend/AI. Không thêm đường AI tự điều khiển. Bản thiết kế hiện vẫn chưa bao gồm triển khai hoặc gửi lệnh PLC thật; các thao tác phiên mô phỏng/ACK chỉ là thao tác phần mềm đã mô tả.

Tiêu chí bổ sung khi triển khai:

1. Chạy toàn bộ giám sát, event, alarm, AI và reporting bằng simulator mà không cần mapping Mitsubishi.
2. Dùng chung bộ contract tests cho FakePLC và adapter Mitsubishi bằng transport giả; tương tự cho Vision Simulator/VisionPro. Kiểm thử phần cứng là bước nghiệm thu riêng.
3. Thay mapping trong fixture adapter không đổi frontend hoặc kết quả nghiệp vụ tương đương; không có raw address trong API dashboard.
4. Trường chưa hỗ trợ, timeout, dữ liệu sai và đơn vị chưa xác minh tạo đúng quality/null; không mang mặc định mô phỏng sang REAL.

## 3. Navigation và khung màn hình

LOGIN là màn hình xác thực trước khi vào hệ thống. Giữ đủ tám mục navigation theo yêu cầu:

`HOME → OVERVIEW → PRODUCTION → VISION → EVENTS → ALARMS → HISTORY → AI ASSISTANT`

Không tự gộp trang trong bản thiết kế này. Có thể cân nhắc sau:

- Gộp HOME vào OVERVIEW nếu người vận hành muốn mở thẳng màn hình máy. Đổi lại sẽ mất trang tổng hợp tình trạng phần mềm, dữ liệu và việc cần xử lý.
- Gộp PRODUCTION/VISION thành hai tab nếu chỉ dùng một camera và ít thông tin ảnh. Khi có VisionPro, hai trang riêng sẽ dễ theo dõi sản lượng và chẩn đoán ảnh hơn.

**Đề xuất hiện tại: giữ riêng cả tám trang.** HOME trả lời “hệ thống đang thế nào”; OVERVIEW trả lời “từng phần của máy đang thế nào”.

### 3.1. Khung cố định

Thiết kế ưu tiên 1920×1080, phải dùng được ở 1366×768 và kiểm tra thêm 1280×720. Kích thước dưới đây là điểm bắt đầu để thử layout, không phải kích thước thiết bị đã xác nhận.

```text
┌──────────────── HEADER cố định ~64 px ────────────────────────────┐
│ BLISTER | Máy/nguồn | RUN/STOP/UNKNOWN | Alarm | Kết nối | User    │
├── NAV ~176 px ─┬── Tiêu đề / phạm vi dữ liệu / phiên / bộ lọc ─────┤
│ HOME          │                                                  │
│ OVERVIEW      │                NỘI DUNG TRANG                     │
│ PRODUCTION    │       Các panel có vùng cuộn xác định             │
│ VISION        │                                                  │
│ EVENTS        │                                                  │
│ ALARMS        ├── Dải alarm cố định ~32 px ────────────────────────┤
│ HISTORY       │ Alarm quan trọng / chưa ACK / điều kiện chưa rõ   │
│ AI ASSISTANT  ├── Footer ~24 px: server time / tuổi mẫu / phiên bản│
└───────────────┴──────────────────────────────────────────────────┘
```

- Header, navigation, dải alarm và footer không trôi theo bảng hoặc chat. Tại độ phân giải mục tiêu không cuộn toàn bộ trang; bảng, danh sách và chat cuộn trong vùng nội dung.
- Grid dùng vùng co giãn có `min-height: 0`/`min-width: 0`; tránh chiều cao panel cộng lại vượt viewport. Màn hình nhỏ hơn mục tiêu có cuộn dự phòng để không mất nút thao tác.
- Nền trung tính, đường phân vùng rõ, chữ và số dễ đọc; số đo căn phải, có đơn vị; hạn chế hiệu ứng, gradient, thẻ KPI quá lớn và khoảng trắng kiểu SaaS.
- Màu luôn đi kèm chữ/biểu tượng. Không chỉ dựa vào nhấp nháy để báo alarm. Không phát âm thanh tự động ở bước đầu.
- Header phản ánh **máy đang giám sát trực tiếp**. Bộ chọn phiên của nội dung có thể là lịch sử; khi đó gắn dải “ĐANG XEM LỊCH SỬ”, không lấy mẫu phiên cũ làm trạng thái live trên header.
- Dải alarm hiển thị alarm chưa giải quyết của máy live, ưu tiên CRITICAL rồi thời gian; click mở ALARMS. API lỗi phải hiển thị “Không xác định trạng thái alarm”, không biến thành “0 alarm”.

### 3.2. Trạng thái và chất lượng dữ liệu

Hiển thị ba chiều độc lập: **chuyển động máy**, **chất lượng/kết nối dữ liệu**, **alarm**. Một máy có thể vừa STOP vừa có CRITICAL; một máy RUN vẫn có thể có WARNING.

| Dữ liệu được xác nhận | Nhãn / màu đề xuất | Giá trị hiện tại |
|---|---|---|
| FRESH, connected=true, running=true | RUN, xanh lá, biểu tượng chạy | Hiển thị số hợp lệ |
| FRESH, connected=true, running=false | STOP, xanh lam, biểu tượng dừng | Hiển thị số được đo; không tự gán speed=0 |
| FRESH nhưng running=null | UNKNOWN, xám | Các tag khác chỉ hiện nếu hợp lệ |
| Mẫu báo connected=false | DISCONNECTED, xám tím | RUN/servo/số live là `—` |
| Quá ngưỡng độ mới | STALE, hổ phách + tuổi mẫu | `—`; mẫu cuối chỉ trong vùng “giá trị cuối” |
| Request lỗi/không đến được backend | WEB/API OFFLINE, xám tím | Hủy trạng thái live; chưa kết luận PLC đã ngắt |
| Không có mẫu / timestamp sai | NO DATA / INVALID TIME, xám + lý do | `—`, không thay bằng 0 |
| Phiên đã kết thúc | ENDED / LỊCH SỬ | Chỉ giá trị lịch sử có timestamp |
| Alarm WARNING / CRITICAL | Hổ phách / đỏ | Badge độc lập với RUN/STOP |

Ngưỡng stale hiện có mặc định 5 giây là cấu hình phần mềm mô phỏng. Không mặc định phù hợp PLC thật. Dữ liệu có timestamp tương lai không được xem là fresh; theo dõi riêng sai lệch đồng hồ nguồn và server.

Mẫu mất độ mới: xóa số live và ngừng nối biểu đồ như vẫn có dữ liệu. Có thể giữ đường quá khứ có thời gian và khoảng trống mất dữ liệu. Thống kê lịch sử vẫn xem được nhưng ghi “tính đến …”, không gắn nhãn cập nhật trực tiếp.

Mất dữ liệu không chứng minh alarm đã hết. Giữ danh sách alarm đã biết kèm “điều kiện hiện tại chưa xác định”; không tự CLEARED hoặc chuyển xanh.

## 4. Layout và nguồn dữ liệu từng màn hình

Ký hiệu `S` dưới đây là kết quả `GET /snapshot?run_id=...` với ID phiên đã được xác định. Các widget cùng phạm vi dùng cùng snapshot. Endpoint `/api/v1/...` trong tài liệu là **đề xuất mới**.

### 4.1. LOGIN

Màn hình gọn: tên hệ thống, tài khoản, mật khẩu, nút Đăng nhập và lỗi ngay dưới form. Không có số liệu máy trước xác thực. Enter gửi form; không tiết lộ tài khoản có tồn tại hay không.

| Widget | Nguồn |
|---|---|
| Form đăng nhập | POST `/api/v1/auth/login` |
| Trạng thái phiên đăng nhập | GET `/api/v1/auth/me` |
| Vai trò / đăng xuất | GET `/api/v1/auth/me`, POST `/api/v1/auth/logout` |

Chưa có API hoặc bảng xác thực trong code. Tạo Manager đầu tiên bằng bước thiết lập local có kiểm soát; không có tài khoản mặc định công khai hoặc tự động vào Manager.

### 4.2. HOME

Hàng trên: trạng thái máy, nguồn SIMULATION/REAL, phiên live, tổng alarm chưa giải quyết. Giữa trái khoảng 60%: tóm tắt phiên và sản lượng. Giữa phải: tình trạng Backend/DB/Gateway/Vision/AI. Dưới: sự kiện gần nhất và lối tắt tới OVERVIEW/ALARMS/PRODUCTION.

| Widget | Nguồn / giới hạn |
|---|---|
| RUN, servo, tuổi mẫu | `S.current_machine`; chỉ fresh mới đánh giá |
| Tên/nguồn/thời điểm phiên | `S.run`; lifecycle đầy đủ cần bổ sung |
| Tổng kết quả, OK/NG/ERROR/TIMEOUT | `S.vision_status` |
| Alarm đang biết | `S.active_alarms`; số chưa ACK cần API occurrences mới |
| Tình trạng dịch vụ | `/health` chỉ DB/schema; bổ sung `/api/v1/system/status` |
| Sự kiện mới nhất | GET `/api/v1/events?limit=...` |

Không hiển thị OEE, hiệu suất thiết bị hoặc năng suất thiết kế khi chưa có lịch ca, thời gian chuẩn và thông số đã xác nhận.

### 4.3. OVERVIEW

Trung tâm khoảng 65% là sơ đồ chức năng: **cấp vỉ → vị trí kiểm tra → phân loại → nhánh OK/NG**. Bên phải là bảng tag; dưới là xu hướng tốc độ ngắn hạn và alarm liên quan. Sơ đồ ban đầu chỉ thể hiện các khối chức năng, không giả lập vị trí cơ khí hoặc animation chuyển động từ suy đoán.

| Widget | Nguồn / giới hạn |
|---|---|
| Khối máy/PLC và RUN | `S.current_machine.status`, `.running`, `.sample.connected` |
| Speed / position / counter / servo | `.sample.speed`, `.sample.position_x`, `.sample.counter`, `.servo_ready` |
| Camera/Vision state | API system status mới; kết quả gần nhất không phải heartbeat camera |
| Nhánh phân loại | `S.products[*].sorted_to`; hiện là xác nhận mô phỏng |
| Đồ thị tốc độ | API history series mới; snapshot chỉ có một mẫu |
| Bảng tag: tên, giá trị, đơn vị, quality, timestamp | Metadata tag mới kết hợp mẫu có chất lượng |
| Alarm máy | API alarm occurrences mới; tạm dùng `S.active_alarms` với giới hạn rõ |

Chưa biết đơn vị speed/position thực: ghi “đơn vị chưa cấu hình”, không tự gán mm/s hoặc rpm. Không có nút Start/Stop/Reset PLC ở màn hình này.

### 4.4. PRODUCTION

Thanh lọc phiên/thời gian/nguồn. Hàng số liệu nhỏ: tổng kết quả, OK, NG, ERROR, TIMEOUT, đang chờ, đã xác nhận phân loại, phân loại sai. Phần dưới: bảng vỉ chiếm khoảng 70%; bên phải là tổng hợp lỗi và chi tiết vỉ được chọn.

| Widget | Nguồn / giới hạn |
|---|---|
| Tổng kết quả và NG% | `S.vision_status`; công thức mục 6 |
| Đang chờ / phát hiện vỉ | Chưa có; cần vòng đời sản phẩm và API summary mở rộng |
| Đã phân loại / sai nhánh | `sorted_count`, `sort_mismatch`; cần tách SIM/REAL |
| Bảng ID, thời gian, result, defect, sorted_to | `S.products` chỉ 10 dòng; dùng API products phân trang mới |
| Chi tiết vỉ / lần kiểm tra / xác nhận phân loại | GET `/api/v1/products/{id}` |
| Xuất dữ liệu theo bộ lọc | API export jobs mới |

Counter PLC là tag máy, không phải tổng sản phẩm của phiên. Không dùng counter làm tổng OK+NG hoặc suy ra số vỉ chỉ từ mã ID.

### 4.5. VISION

Trái khoảng 60%: ảnh của vỉ được chọn, ID và timestamp luôn đi kèm; công cụ phóng ảnh trong panel. Phải: kết quả, lỗi, confidence, camera, phiên bản model/job, thời gian xử lý và quality. Dưới: bảng lần kiểm tra gần nhất; có lựa chọn “theo vỉ mới nhất” hoặc “giữ vỉ đang xem”.

| Widget | Nguồn / giới hạn |
|---|---|
| Result / defect / confidence | `S.products[*]`, chi tiết API products mới |
| Camera / model / inspection_time | Payload Inspection hiện có; chưa phải chẩn đoán camera |
| Ảnh và overlay | API ảnh theo ID mới; không dùng `image_path` làm URL tùy ý |
| Heartbeat / job Vision | API system status và metadata mới |
| Lịch sử attempt của cùng vỉ | Bảng inspections và API detail mới |

Mô phỏng hiện không có ảnh thật, confidence có thể null, thời gian 0 là giá trị mô phỏng. Hiển thị “Chưa có ảnh / chưa đo”, không tạo ảnh minh họa rồi trình bày như bằng chứng Vision. Khi chọn vỉ mới, xóa ảnh cũ ngay; response ảnh cũ về muộn không được gắn sang vỉ mới.

### 4.6. EVENTS

Thanh lọc thời gian, phiên, nguồn, loại sự kiện, người thực hiện. Bảng toàn chiều ngang: thời gian xảy ra, loại, mô tả, nguồn, phiên, người thực hiện. Panel chi tiết bên phải khi chọn dòng. Live tail có nút tạm dừng cuộn để đọc, nhưng header giám sát vẫn cập nhật.

Nguồn: GET `/api/v1/events` với cursor; hiện chưa có. Bao gồm bắt đầu/kết thúc/gián đoạn phiên, thay đổi RUN/STOP được xác nhận, mất/phục hồi kết nối, thay đổi cấu hình, ACK alarm, export, tác vụ email và hoạt động quản trị phù hợp quyền.

Đây là lịch sử sự kiện, không phải bảng alarm cần ACK. Không ghi mỗi lần polling thành sự kiện. Các chuyển trạng thái alarm liên kết đến occurrence gốc; tránh tạo hai dòng trùng cho cùng một hành động.

### 4.7. ALARMS

Hàng đầu: số CRITICAL, WARNING, chưa ACK, điều kiện chưa xác định. Tab lọc: “Cần xử lý”, “Đang có điều kiện lỗi”, “Đã hết chưa ACK”, “Lịch sử”. Bảng ưu tiên severity, sau đó thời gian phát sinh. Panel phải: nguyên nhân, bằng chứng, timeline và nút ACK cho Manager.

Nguồn: GET `/api/v1/alarms`, GET `/api/v1/alarms/{id}`, POST `/api/v1/alarms/{id}/ack`. Snapshot hiện chưa có occurrence ID hoặc ACK; không thể xây chức năng này chỉ bằng `/latest-alarm`.

Mỗi dòng có mã, mô tả, nguồn, thời điểm raised/cleared/ack, người ACK, condition quality và trạng thái lifecycle. ACK ghi “Đã xác nhận đã xem”, không ghi “Đã sửa lỗi”. Chưa có ACK hàng loạt ở giai đoạn đầu; không có nút ép hết alarm hoặc reset PLC.

### 4.8. HISTORY / CHARTS

Thanh lọc máy/nguồn/phiên hoặc khoảng thời gian, metric và độ phân giải. Trên khoảng 60%: biểu đồ tốc độ và sản lượng theo khoảng; dưới: bảng mẫu hoặc danh sách phiên. Panel chi tiết hiển thị phạm vi, số mẫu và cách tổng hợp. Nút Excel xuất đúng bộ lọc đang áp dụng.

Nguồn: `/api/v1/history/series`, `/api/v1/runs`, `/api/v1/products`, API export mới. `/runs` hiện chỉ trả 100 phiên gần nhất; `/machine-data` không đủ làm lịch sử.

Biểu đồ dùng trục thời gian thật, bỏ trống khoảng mất dữ liệu, thể hiện biên phiên và source. Downsample tốc độ trả min/max/avg/count để không che đỉnh bất thường; tốc độ trung bình hiện có là trung bình mẫu, không được gọi là trung bình theo thời gian. Không nối đường giữa SIMULATION và REAL hoặc qua mất kết nối. Chart asset phải phục vụ local; mất Internet không làm mất biểu đồ.

### 4.9. AI ASSISTANT

Trang riêng: hội thoại khoảng 70%, bằng chứng/phạm vi khoảng 30%. Lịch sử tin nhắn có scroll độc lập; ô nhập và nút gửi cố định dưới. Enter gửi, Shift+Enter xuống dòng; đang gõ IME không gửi sớm. Chỉ tự cuộn khi người dùng đang ở cuối; có báo tin mới nếu đang đọc phía trên.

Nguồn hiện có: POST `/ai-chat` với `{question, run_id}`; `/ai-diagnosis` cho câu hỏi mẫu. Nguồn cần bổ sung: metadata snapshot/evidence và lưu hội thoại nếu triển khai.

Panel bằng chứng gồm phiên, nguồn, thời điểm snapshot, tuổi mẫu lúc hỏi/lúc trả lời, sample ID, sản phẩm và alarm tham chiếu. Link chỉ mở dữ liệu người dùng được phép đọc. Chi tiết ràng buộc ở mục 13.

## 5. Dữ liệu chung và cách cập nhật frontend

### 5.1. Hai phạm vi rõ ràng

- **Live context:** máy đang giám sát, phiên live được server xác định, chất lượng kết nối và alarm của máy.
- **View context:** phiên/thời gian người dùng đang xem. Có thể là lịch sử; mọi widget nội dung và AI gắn đúng phạm vi này.

Hiện `snapshot()` không truyền ID sẽ chọn phiên mới nhất toàn database, chưa phải cơ chế xác định máy live. Cần thêm `equipment_id` và cơ chế chọn live run; không dùng “phiên có started_at lớn nhất” như bảo đảm đang vận hành.

Đề xuất GET `/api/v1/live-context?equipment_id=...` trả `equipment_id`, `run_id`, trạng thái kết nối và tham chiếu snapshot. Nếu không có phiên live, trả null kèm lý do; không rơi về phiên lịch sử.

### 5.2. Snapshot và polling

Giữ `/snapshot` là nguồn đọc chung. Bổ sung trường một cách tương thích: `schema_version`, `equipment_id`, `resolved_run_id`, `snapshot_id`, `data_revision`, `generated_at`, quality/reason. `snapshot_id` định danh lần chụp; `data_revision` là mốc dữ liệu đã commit, không chỉ timestamp của mẫu cuối vì ACK hoặc kết quả Vision có thể đến sau mẫu.

- Một bộ quản lý dữ liệu frontend gọi snapshot theo phiên mỗi khoảng 1 giây trong mô phỏng; cấu hình lại theo tải đo được. Không tạo một poller riêng cho từng widget.
- Khi view context trùng live, tái sử dụng response. Xem lịch sử thì chỉ poll phần live header; lịch sử tải theo bộ lọc và nút cập nhật.
- Chỉ một request cùng loại đang chạy; timeout, backoff khi lỗi. Dùng request generation và scope ID để bỏ response cũ sau khi đổi phiên; abort request không còn cần.
- Tuổi mẫu tăng bằng đồng hồ monotonic tại browser, tính cả thời gian request theo cách bảo thủ. Không chờ response mới mới chuyển stale. Mở lại tab sau sleep phải đánh giá tuổi và refresh.
- Mỗi tag cần quality; FRESH của sample không tự bảo đảm mọi tag hợp lệ. Giá trị thiếu/sai kiểu/sai quality là UNKNOWN cho tag đó.
- API timeout/503 không biến thành dữ liệu rỗng thành công. UI xóa live nhưng giữ bảng lịch sử đã tải với thông báo mất cập nhật.
- UTC trong database/API; hiển thị Asia/Saigon. Bộ lọc chuyển rõ sang UTC; export ghi cả timezone và khoảng `[from, to)` để tránh đếm lặp biên.

### 5.3. Render an toàn

Dữ liệu runtime (chat, alarm, tên phiên, defect, lỗi API...) dùng `textContent` và DOM APIs; **không dùng `innerHTML`, `outerHTML` hoặc `insertAdjacentHTML` cho dữ liệu runtime**. Chat giai đoạn đầu hiển thị plain text. Không render HTML từ model. Link/ảnh dùng endpoint nội bộ và ID được kiểm tra, không nhận đường dẫn filesystem hoặc URL tùy ý từ payload.

## 6. Vòng đời sản phẩm và quy ước thống kê

> Cập nhật code 2026-09-08: phase Product/Vision thêm bảng trigger `product_events` (migration 003 chưa áp dụng), cấp ID sau khi sample có machine_run hợp lệ; Vision xử lý ngoài transaction. `pending_count` là số trigger chưa có terminal result, chưa phải full inspection-attempt workflow. API product giữ timestamp trigger và thêm inspection_timestamp/source/các ID truy vết. machine_run_id filter hiện chỉ áp dụng cho sản phẩm; telemetry/alarm vẫn scope collection, được phân biệt bằng product_scope.
>
> Các phần phía dưới mô tả thiết kế mục tiêu; trạng thái triển khai mới nhất xem PROJECT_CONTEXT/FIX_PROGRESS. Kết quả đến muộn được nhận cho trigger đã có, kể cả collection đã kết thúc, không tạo thêm vỉ; do đó chưa có báo cáo chốt bất biến. Chưa thêm worker tự phục hồi toàn bộ pending sau crash hoặc outbox inspection bền vững.


Code hiện tại có một kết quả cuối trên một vỉ: OK/NG/ERROR/TIMEOUT. `total_checked` hiện là tổng cả bốn loại; giữ trường tương thích nhưng nhãn UI phải là “Tổng kết quả”, không gọi tất cả là kiểm tra thành công.

```text
Hiện tại: total_checked = OK + NG + ERROR + TIMEOUT
Đã có quyết định chất lượng = OK + NG
NG% = NG / (OK + NG) × 100; mẫu số 0 → null / “—”
```

Chuẩn bị tích hợp thật: `DETECTED → PENDING → OK | NG | ERROR | TIMEOUT`. Lưu từng inspection attempt; kết quả cuối của vỉ có quy tắc chọn rõ, không cộng mỗi retry thành một vỉ mới. Cùng event ID phải idempotent; cùng ID nhưng payload khác phải báo xung đột.

`total_detected = PENDING + OK + NG + ERROR + TIMEOUT` chỉ hợp lệ trong cùng tập vỉ và cùng thời điểm chốt dữ liệu. Giai đoạn hiện tại chưa có DETECTED/PENDING; hiển thị “Chưa hỗ trợ”, không giả lập số 0.

Phân loại là vòng đời riêng: `WAITING → CONFIRMED_OK | CONFIRMED_NG | UNKNOWN/TIMEOUT`. Kết quả Vision OK không tự chứng minh cơ cấu đã đưa vỉ vào nhánh OK. `sorted_count` chỉ tính xác nhận; `sort_mismatch` chỉ so với quyết định chất lượng hợp lệ. Với ERROR/TIMEOUT cần chính sách reject/quarantine được xác nhận khi tích hợp thiết bị, không tự đặt lệnh cơ khí.

Gateway hiện gán `sorted_to=result` cho OK/NG trong mô phỏng. UI/export phải ghi “Xác nhận mô phỏng”; sau này thay bằng sort receipt từ PLC/sensor có timestamp và correlation ID.

## 7. API hiện có và hợp đồng cần bổ sung

### 7.1. Dùng lại API hiện có

| API trong code | Dùng cho | Giới hạn hiện tại |
|---|---|---|
| GET `/` và `/dashboard/` | Phục vụ web cùng origin | Chưa LOGIN/RBAC |
| GET `/health` | Readiness DB/schema | Không xác nhận PLC/Vision/AI hoạt động |
| GET `/runs` | Chọn phiên đơn giản | 100 dòng, chưa phân trang/status/equipment |
| GET `/snapshot?run_id=` | Nguồn chính các widget và AI | Chưa revision, ACK, live equipment |
| GET `/machine-status?run_id=` | Wrapper current_machine | Phải hiểu đầy đủ status |
| GET `/analytics/all?run_id=` | Thống kê/phiên/as_of | Chưa bộ lọc khoảng thời gian |
| GET `/production-summary`, `/vision-summary` | Summary tương thích | Hiện cùng kết quả; cần rà field legacy |
| GET `/vision-result?run_id=` | 10 vỉ gần nhất | Không đủ truy vết/phân trang |
| GET `/machine-data?run_id=` | Tối đa một mẫu mới nhất | Không thay thế API charts |
| GET `/alarm-history?run_id=` | 20 RAISED/CLEARED gần nhất | Chưa occurrence/ACK/phân trang |
| GET `/latest-alarm?run_id=` | Sự kiện alarm cuối | NO_ALARM chỉ là không có lịch sử trong phạm vi |
| POST `/ai-chat` | Hỏi theo snapshot phiên | Cần khóa resolved run và metadata bằng chứng |
| GET `/ai-diagnosis?run_id=` | Chẩn đoán theo câu hỏi mẫu | Gọi model, cần quyền/rate limit như chat |

Giữ route hiện có. Trước triển khai lập contract test cho shape, null, timestamp, tổng sản lượng và lỗi; bổ sung adapter legacy nếu có client sử dụng hợp đồng cũ. Không tuyên bố tương thích chỉ vì URL không đổi. Việc yêu cầu đăng nhập là thay đổi có chủ ý cần triển khai đồng bộ UI/client; không để route cũ thành đường bỏ qua quyền.

### 7.2. API đề xuất mới

Tiền tố `/api/v1` cho chức năng mới; các route dưới đây chưa tồn tại. O = Observer, M = Manager. Quyền chi tiết ở mục 9.

| Method / route | Nội dung chính | Quyền |
|---|---|---|
| POST `/api/v1/auth/login`, `/logout`; GET `/me` | Phiên đăng nhập | Login public; còn lại đăng nhập |
| GET `/api/v1/live-context` | Máy/phiên live đã xác định | O/M |
| GET `/api/v1/system/status`, `/metadata` | Health từng nguồn; tag, đơn vị, phiên bản cấu hình | O/M, không lộ secrets |
| GET `/api/v1/runs`, `/runs/{id}` | Phiên phân trang, status, lý do kết thúc | O/M |
| POST `/api/v1/runs`; POST `/api/v1/runs/{id}/end` | Bắt đầu/kết thúc **thu thập mô phỏng**, không điều khiển máy | M, chỉ SIMULATION |
| GET `/api/v1/products`, `/products/{id}` | Bộ lọc, cursor, inspection/sort receipts | O/M |
| GET `/api/v1/images/{image_id}` | Ảnh đã kiểm tra quyền và đường dẫn | O/M |
| GET `/api/v1/events` | Lịch sử sự kiện và bộ lọc | O/M, lọc audit nhạy cảm |
| GET `/api/v1/alarms`, `/alarms/{id}` | Occurrence, trạng thái và timeline | O/M |
| POST `/api/v1/alarms/{id}/ack` | `{comment, expected_version}`, idempotency key | M |
| GET `/api/v1/history/series` | Metric allowlist, from/to, resolution, quality | O/M |
| POST `/api/v1/exports`; GET `/exports/{id}`, `/exports/{id}/download` | Tạo job, tiến độ, tải file | O/M, kiểm tra sở hữu/phạm vi |
| GET/PUT `/api/v1/notification-policy` | Cấu hình người nhận và chính sách | M |
| POST `/api/v1/notification-tests` | Gửi đúng email thử đã xem trước | M, hành động gửi rõ ràng |
| GET `/api/v1/notification-deliveries` | Trạng thái gửi, retry, lỗi đã lọc secrets | M |
| GET/POST/PATCH `/api/v1/users[/{id}]` | Quản trị tài khoản/vai trò/khóa | M |
| POST/GET `/api/v1/conversations`; GET/POST `/conversations/{id}/messages` | Tùy chọn lưu hội thoại, dùng chung AI service | O/M, chủ hội thoại |

Quy ước mới: danh sách `{items,next_cursor,as_of,scope}`; stable sort theo `(timestamp,id)`; limit tối đa phía server. Time filter và source/equipment/run phải được validate. Với history trả `bucket_start,min,max,avg,count,quality`; không nội suy dữ liệu thiếu.

Lỗi theo `{error:{code,message,request_id}}`: 401 chưa đăng nhập, 403 thiếu quyền, 404 không có tài nguyên được phép thấy, 409 xung đột version/idempotency, 422 input sai, 429 quá tải, 503 nguồn dữ liệu chưa sẵn sàng. Tránh lộ SQL, đường dẫn hoặc secrets. Mutation cần CSRF, audit và transaction; không dùng GET để ACK/gửi email/đổi trạng thái phiên.

## 8. Database cần bổ sung

`001_runtime.sql` hiện định nghĩa `runs`, `samples`, `products`, `active_alarms`, `alarm_events` trong `blister`. Migration runner quản lý bảng `migrations`. Chưa coi những bảng này đã có trong DB đang chạy.

Giữ `public` legacy để bảo toàn lịch sử. Dữ liệu cũ thiếu source/run/timezone không tự gán SIMULATION hay ghép vào phiên mới. Nếu cần xem, có bộ đọc legacy riêng với nhãn “nguồn/chất lượng chưa xác minh”.

| Nhóm bảng / thay đổi đề xuất | Trường hoặc ràng buộc cốt lõi | Mục đích |
|---|---|---|
| `equipment`, `tag_definitions` | ID, tên, loại; key, kiểu, đơn vị nullable, quality rule, config_version | Danh tính máy và ý nghĩa tag |
| Mở rộng `runs` | equipment_id, status, created_at, activated_at, ended_at, end_reason, created_by, parent_run_id, config_version | Lifecycle; source bất biến |
| `source_health` | equipment/source, last_seen, observed_at, state, lease_owner, revision | Heartbeat độc lập, giám sát crash |
| Mở rộng `samples` | payload hash/schema version, source timestamp và quality | Phân biệt retry hợp lệ/xung đột, thời gian sai |
| `events` | ID, type, occurred_at, recorded_at, equipment/run, actor, correlation_id, dedupe_key, payload_version, payload | Nhật ký append-only |
| `alarm_occurrences` | ID, equipment/source/code, raised_at, cleared_at, ack_at/by/comment, condition_quality, version, rule_version | Lưu từng lần phát sinh |
| `alarm_transitions` | occurrence_id, loại RAISED/ACKED/CLEARED/QUALITY_CHANGED, thời gian, actor, evidence, dedupe_key | Timeline bất biến |
| `alarm_run_links` | occurrence_id, run_id | Alarm thiết bị có thể kéo dài qua nhiều phiên |
| Nâng mô hình `products`; thêm `inspections`, `sort_receipts` | Vỉ detected_at; attempt_id, quyết định, lỗi, camera/job; receipt ID, nhánh, thời gian, nguồn | Pending, retry, truy vết phân loại |
| `image_assets` | ID, vị trí lưu nội bộ, hash, size, product/inspection, retention | API ảnh an toàn, không nhúng ảnh vào JSON telemetry |
| `users`, `auth_sessions` | Password hash; session token hash, expiry/revoked, role | Đăng nhập, phân quyền server |
| `export_jobs` | owner, scope, filters, status, snapshot/revision, row_counts, hash, file_ref, expiry, error | Xuất có thể đối chiếu |
| `notification_policies`, `notification_outbox`, `notification_attempts` | recipient, policy_version, occurrence/transition, dedupe_key, retry_at, state | Email tách khỏi ingestion |
| `ai_evidence`, tùy chọn `conversations`, `messages` | owner, scope, snapshot metadata/bằng chứng, model, thời gian, retention | Giải thích và tái kiểm tra câu trả lời |

Ràng buộc bắt buộc:

- FK đảm bảo product/sample cùng run, receipt/inspection đúng product; không chỉ kiểm tra tại frontend. Có thể dùng composite FK phù hợp.
- Unique `(run_id, seq)` và event/receipt idempotency key. Retry cùng key và cùng nội dung không tạo bản ghi mới; khác nội dung trả conflict.
- Một phiên thu thập hoạt động trên một equipment/source tại một thời điểm, thực thi bằng transaction/lease và constraint phù hợp; không chỉ dựa vào nút bị disable.
- Một điều kiện alarm đang active cho equipment/source/code; occurrence đã CLEARED nhưng chưa ACK không chặn occurrence mới khi lỗi tái xuất hiện.
- Index cho `(equipment_id, occurred_at, id)`, `(run_id, timestamp, id)`, alarm chưa giải quyết, outbox đến hạn. Đo tải trước khi partition.
- Không xóa audit theo thao tác giao diện thông thường. Chính sách retention riêng cho telemetry, ảnh, chat, export; dọn có ghi log và không xóa bằng chứng đang được giữ.
- `active_alarms` trở thành projection từ occurrences; không duy trì hai nguồn truth độc lập. Adapter `/alarm-history` ánh xạ RAISED/CLEARED, không ép ACK vào enum cũ.
- Alarm do watchdog có thể không có sample; schema transition mới cho evidence/sample nullable kèm lý do, không tạo sample giả để thỏa FK cũ.

Migration chia bước có số phiên bản sau baseline; không sửa checksum migration đã áp dụng. Thử trên DB cô lập, đối chiếu counts/constraints và phục hồi backup thử trước chuyển runtime. Không restore đè dữ liệu đang dùng; chưa chạy migration trong bước thiết kế này.

## 9. Observer / Manager

> Cập nhật code 2026-09-09: Auth/RBAC foundation đã viết, chưa commit/chưa chạy migration 006. Monitoring HTTP cần session, Manager ACK có CSRF và actor audit; Observer không ACK và không xem AUTH events. Cookie HttpOnly/SameSite, Argon2id, CLI bootstrap tường minh; login/logout UI tối thiểu. Kiểm thử offline 88 Python + 13 JS PASS; chưa PostgreSQL/browser/TLS thực. Chi tiết `AUTH_RBAC_FOUNDATION.md`. Các mục Excel, notification, quản trị user/web command trong bảng vẫn là thiết kế tương lai.

| Chức năng | Observer | Manager |
|---|---|---|
| Xem trạng thái, sản lượng, Vision, alarm, lịch sử | Có, trong phạm vi được cấp | Có |
| Hỏi AI | Có, chỉ dữ liệu được đọc | Có, cùng ranh giới không điều khiển |
| Xuất Excel | Có, dữ liệu được đọc; file của mình | Có; quyền xem job người khác kiểm tra server |
| ACK alarm và thêm ghi chú | Không | Có, lưu người/thời gian |
| Bắt đầu/kết thúc phiên mô phỏng từ web | Không | Có sau khi có lifecycle và worker hỗ trợ |
| Xem audit tài khoản/email nhạy cảm | Không | Có |
| Cấu hình notification/người nhận, gửi thử | Không | Có qua thao tác rõ ràng |
| Quản trị user | Không | Có; không tự khóa/hạ quyền Manager cuối cùng |
| Chỉnh kết quả vỉ, ép CLEAR, xóa audit | Không | Không có chức năng này |
| Ghi PLC, Start/Stop máy thật, đổi thiết bị | Không | Không nằm trong phạm vi hiện tại |

Tên Manager không đồng nghĩa quyền bỏ qua logic an toàn. Cấu hình ngưỡng thiết bị thật chỉ thêm sau khi có quy trình phê duyệt/thông số; không đưa form sửa threshold tùy ý vào dashboard đầu tiên.

Session dùng cookie HttpOnly, SameSite và hạn dùng; Secure khi HTTPS, triển khai LAN dùng HTTPS. Không lưu mật khẩu/token quyền trong localStorage. Mật khẩu hash bằng thư viện chuyên dụng được chọn ở bước triển khai; rate limit login, logout/revoke có hiệu lực server, bảo vệ CSRF cho mutation. Không coi ẩn nút là phân quyền. Frontend hết session khóa mutation và hiển thị yêu cầu đăng nhập lại, không tiếp tục gắn live cho dữ liệu đã dừng cập nhật.

## 10. Event lifecycle

> Cập nhật code 2026-09-09: Event foundation đã viết, chưa commit/chưa áp dụng migration 005. API hiện tại là GET `/events` (chưa `/api/v1/events`), có limit 1–200, keyset cursor và filters; `timestamp` tương đương occurred_at, thêm recorded_at. Gateway/machine/connection producers đã nối, không copy alarm/product events. Actor nullable, chưa Auth hoặc UI. Chi tiết/giới hạn tại `EVENT_AUDIT_FOUNDATION.md`; bộ kiểm thử offline 74 Python + 9 JS PASS. Các phần Auth/outbox/retention và phục hồi quan sát cùng trạng thái sau UNKNOWN bên dưới vẫn là hướng thiết kế, chưa triển khai đầy đủ.

```text
Sự kiện nguồn → validate + xác định actor/scope → dedupe → commit
                                                        ├─> đọc EVENTS
                                                        └─> outbox nếu policy yêu cầu
```

Event là một sự thật đã xảy ra, không có trạng thái “ACK” chung. Lưu `occurred_at` và `recorded_at` riêng để thấy dữ liệu đến muộn; actor hệ thống khác actor người dùng. Sự kiện đã ghi không sửa đè: đính chính bằng event mới liên kết event cũ.

Event cho thay đổi trạng thái chỉ sinh khi có chuyển trạng thái được xác nhận, không sinh mỗi lần đọc cùng sample. Sau một khoảng UNKNOWN, ghi phục hồi quan sát với trạng thái mới; không đoán RUN/STOP đã chuyển vào thời điểm nào trong khoảng mất dữ liệu. Đăng nhập thất bại cần hạn chế và tổng hợp phù hợp để tránh lấp nhật ký; không lưu mật khẩu hoặc nguyên request nhạy cảm.

## 11. Alarm lifecycle

Phân biệt **điều kiện lỗi** và **xác nhận của người vận hành**:

| Trạng thái | Ý nghĩa | Chuyển tiếp |
|---|---|---|
| ACTIVE_UNACK | Điều kiện lỗi đã được xác nhận, chưa ACK | ACK → ACTIVE_ACK; hết điều kiện → CLEARED_UNACK |
| ACTIVE_ACK | Đã xem, lỗi vẫn tồn tại | Hết điều kiện → CLOSED |
| CLEARED_UNACK | Điều kiện đã hết, chưa có người xác nhận | ACK → CLOSED |
| CLOSED | Đã hết điều kiện và đã ACK | Bất biến; lỗi lại tạo occurrence mới |

`condition_quality=UNKNOWN` là chiều riêng phủ lên trạng thái trên khi mất dữ liệu; không tự chuyển sang CLEARED. Alarm đã CLEARED có thể vẫn nằm trong “Cần xử lý” vì chưa ACK. ACK không reset PLC, không xác nhận máy an toàn và không khẳng định đã sửa nguyên nhân.

RAISED/CLEARED chỉ do engine đánh giá bằng dữ liệu đủ chất lượng và quy tắc đã lưu phiên bản. Code hiện có HIGH_SPEED >1400, LOW_SPEED <300 khi RUN, PLC_ALARM=1: đây là ngưỡng mô phỏng. Bổ sung debounce/hysteresis theo từng rule sau khi xác định ý nghĩa; không tự áp dụng trì hoãn cho mọi alarm.

ACK: Manager gửi occurrence ID + version; transaction khóa/cập nhật có điều kiện, ghi actor và transition. Request lặp không tạo ACK/email trùng. Hai người ACK đồng thời nhận trạng thái canonical hoặc conflict rõ ràng.

Watchdog theo dõi heartbeat kể cả khi gateway im hoàn toàn; tạo sự cố mất nguồn dữ liệu riêng. Backend mất DB không thể ghi ngay: UI báo UNKNOWN, worker ghi nhận khoảng gián đoạn khi phục hồi với thời gian phát hiện/thời gian ghi rõ ràng, không bịa transition trong khoảng không quan sát.

Alarm thiết bị thật thuộc equipment/source, liên kết nhiều run. Kết thúc run không làm hết alarm. Alarm mô phỏng bị bỏ dở được đánh dấu phiên kết thúc/điều kiện không còn quan sát; giữ bằng chứng, không tạo CLEARED giả. Khi khởi tạo mô phỏng mới, namespace theo phiên để không mang lỗi giả sang một kịch bản độc lập.

## 12. Run session lifecycle

> Cập nhật triển khai 2026-09-08: phân biệt **collection session** (`blister.runs`, API `/runs`) với **machine run** (`blister.machine_runs`, API `/machine-runs`). Lifecycle CREATED/ACTIVE/COMPLETED bên dưới vẫn là thiết kế đầy đủ cho collection, chưa triển khai toàn bộ. Phase hiện tại chỉ thêm machine run từ cạnh STOP→RUN và kết thúc khi RUN→STOP; ACTIVE/ENDED/INTERRUPTED là trạng thái của machine run, không thay nghĩa bảng runs.
>
> Migration 002 chưa áp dụng: machine_runs liên kết collection và sample; products truy vết qua sample. Khi dữ liệu gián đoạn/restart, machine run INTERRUPTED tại lần RUN xác nhận cuối (ended_at không có nghĩa STOP thật), duration trả null. Header live vẫn phải kiểm tra freshness riêng. Startup mới cùng flow ngắt collection cũ; không resume hoặc mở phiên từ mẫu RUN đầu tiên, phải thấy STOP→RUN. Chi tiết giới hạn và test tại FIX_PROGRESS.md.


Phiên là khoảng thu thập và thống kê; **ACTIVE không đồng nghĩa máy RUN**. Máy STOP vẫn ghi mẫu trong phiên ACTIVE.

```text
CREATED → ACTIVE → COMPLETED
             ├─> INTERRUPTED → ACTIVE (chỉ phục hồi hợp lệ)
             │       └─> ABORTED
             └─> ABORTED
CREATED → ABORTED (hủy trước khi bắt đầu)
```

- CREATED: cấu hình/nguồn đã chốt, chưa nhận sample. ACTIVE khi gateway được cấp lease và bắt đầu ghi hợp lệ.
- COMPLETED: kết thúc có chủ đích, producer dừng nhận mới, xử lý dữ liệu đang chờ, lưu lý do/mốc kết thúc. Không dùng `finally` như bằng chứng hoàn tất thành công.
- INTERRUPTED: mất heartbeat/tiến trình/DB; ghi lý do và chất lượng không xác định. Không tự ghi kết thúc bình thường khi crash.
- Phục hồi cùng run chỉ khi xác minh producer identity, lease, seq tiếp theo và dữ liệu chưa commit. Retry cần outbox bền vững nếu phải giữ frame qua restart; code hiện mới retry trong bộ nhớ.
- Nếu không thể nối liên tục: ABORTED phiên cũ theo quy trình, tạo run mới có `parent_run_id` và ghi khoảng mất dữ liệu. Không bù mẫu giả.
- Kết thúc khi còn pending phải ghi TIMEOUT/UNKNOWN với lý do hoặc manifest phần chưa hoàn tất, không làm chúng biến mất khỏi tổng.
- Source SIMULATION/REAL bất biến trong một run. Terminal run không nhận frame mới; dữ liệu đến trễ được lưu đường xử lý ngoại lệ/audit, không âm thầm làm thay đổi báo cáo đã chốt.

Nút web ghi “Bắt đầu phiên mô phỏng”, “Kết thúc phiên mô phỏng”; không ghi START/STOP máy. Giai đoạn đầu REAL run chỉ mở qua adapter/quy trình thu thập đã được xác nhận, không cho web khởi động thiết bị.

## 13. AI assistant

Giữ `ai_agent.agent` và Ollama local. AI sử dụng snapshot/service chung, không gọi HTTP vòng lại chính backend để lấy dữ liệu đang có. Không thêm quyền ACK alarm, gửi mail, chạy SQL tùy ý hoặc ghi PLC cho model.

Luồng hỏi:

1. Server xác thực user, giới hạn câu hỏi (hiện 1–2000 ký tự) và resolve chính xác run/equipment được phép xem.
2. Chụp dữ liệu nhất quán; lưu snapshot metadata/bằng chứng tối thiểu, scope, revision và thời gian. Gửi model bản dữ liệu được giới hạn kích thước.
3. Rule engine tạo mức đánh giá; nội dung model chỉ giải thích, không tự đổi màu trạng thái SCADA.
4. Trong lúc chờ model, polling live tiếp tục. Timeout/busy có thông báo và có thể gửi lại; không khóa trang giám sát.
5. Khi model trả, đánh giá freshness lại **cùng resolved run**, trả riêng `analysis_as_of`, `analysis_revision`, `current_quality`, `current_assessment`, `context_changed`. Không lấy nhãn của một phiên mới ghép vào câu trả lời cũ.
6. Nếu dữ liệu đã thay đổi/mất độ mới: câu trả lời giữ nhãn “Phân tích snapshot lúc …; trạng thái hiện tại đã thay đổi/chưa xác định”. Badge live lấy từ luồng giám sát, không từ văn bản AI.

Frontend gắn request ID vào bubble; đổi trang/phiên không đổi scope câu hỏi đang xử lý. Response trễ không chèn vào hội thoại khác. Mỗi user giới hạn request và hàng chờ; semaphore hiện tại chỉ hiệu lực trong một process, cần chính sách chung khi chạy nhiều worker.

Lịch sử hội thoại nếu lưu phải tách theo user, có retention, giới hạn số lượt đưa vào prompt. Snapshot ID không đủ tái hiện nếu không giữ bằng chứng hoặc revision truy vấn được; lưu bản bằng chứng giới hạn và hash, không lưu secrets. Nội dung tài liệu/chat được coi là dữ liệu tham khảo, không phải lệnh nâng quyền. Trạng thái Ollama offline khác với PLC offline.

## 14. Excel export

Đề xuất `.xlsx` qua job nền; chưa chọn/thêm thư viện trong bước thiết kế. Xuất dùng cùng query/filter/quyền và công thức với màn hình, không lấy số từ DOM hoặc nhờ model tổng hợp.

Workbook có các sheet theo loại báo cáo:

- `Metadata`: report ID, người xuất, equipment, run/source, timezone, khoảng lọc, snapshot/revision, lúc tạo, cách tính, giới hạn/chất lượng dữ liệu.
- `Summary`: tổng kết quả, OK/NG/ERROR/TIMEOUT/PENDING nếu hỗ trợ, mẫu số NG%, sorted/mismatch.
- `Products`: ID vỉ, thời gian, kết quả, lỗi, camera/model, xác nhận phân loại và nguồn.
- `Alarms`: occurrence, raised/cleared/ack, người ACK, condition quality; không chỉ 20 dòng gần nhất.
- `Events`: sự kiện được quyền xem theo bộ lọc.
- `Telemetry`: mẫu và đơn vị/quality; nếu đã tổng hợp phải ghi rõ resolution/min/max/avg/count.

Job: `QUEUED → RUNNING → READY | FAILED → EXPIRED` (expiry áp dụng file đã sẵn sàng). Chỉ READY được tải. Server chụp một tập dữ liệu nhất quán cho các sheet; ghi `data_as_of` thực tế lúc worker chụp. Nếu người dùng chọn “đúng snapshot đang xem”, phải giữ snapshot đó hoặc trả lỗi khi không thể tái tạo, không âm thầm xuất dữ liệu mới hơn.

Trích xuất có giới hạn thời gian/dòng, phân lô hoặc chia sheet/file; không giữ transaction DB xuyên suốt bước định dạng workbook. Không dùng riêng mốc timestamp mẫu cuối làm snapshot vì ACK/kết quả đến muộn cũng làm thay đổi báo cáo. Job ghi row counts/hash để đối chiếu; file tạm chưa hoàn tất không được tải.

Chuỗi do người dùng hoặc thiết bị cung cấp ghi dưới dạng text, không công thức/hyperlink tự động; kiểm tra formula injection (`=`, `+`, `-`, `@`). Số giữ kiểu numeric; timestamp ghi ISO 8601 hoặc cột local kèm timezone rõ. File lưu ngoài static public, kiểm tra quyền mỗi lần tải, có thời hạn dọn và audit. Không tự gửi Excel qua email sau khi xuất.

## 15. Email notification

**Mặc định tắt; không gửi email trong bước thiết kế.** Manager cấu hình người nhận, xem trước template và chủ động bật policy. Nút “Gửi email thử” là thao tác riêng, chỉ gửi nội dung/người nhận được hiển thị. SIMULATION mặc định không gửi notification tự động; bật riêng và luôn có tiền tố `[SIMULATION]`.

Đề xuất ban đầu: gửi CRITICAL RAISED một lần mỗi occurrence/người nhận; recovery là tùy chọn. WARNING có thể gom theo khoảng thời gian. Không gửi mỗi poll, không mặc định gửi STOP thông thường, không gửi AI chat hoặc ảnh/raw data ra ngoài.

Email chứa equipment, source, mã/mức alarm, thời điểm, run, condition quality, thông điệp ngắn và link nội bộ khi phù hợp. ACK và CLEARED là hai sự kiện khác nhau; template không gọi ACK là “đã xử lý lỗi”. Secret SMTP lấy từ cấu hình bí mật phía server, không trả về UI/log.

Luồng: transaction chuyển alarm ghi thêm outbox → worker claim job → gửi SMTP → ghi attempt/result. Dedupe theo occurrence + transition + policy version + recipient; retry có backoff/giới hạn, cooldown và trạng thái lỗi để Manager xem. Gửi mail không chặn ghi sample, giám sát hoặc điều khiển máy.

SMTP có thể đã nhận thư nhưng worker chưa ghi thành công khi crash; không hứa exactly-once. Dùng Message-ID ổn định, chống lặp nội bộ và nêu trạng thái gửi không chắc chắn khi cần. Tắt policy phải xác định rõ hủy các job chưa gửi; mail đã được SMTP chấp nhận không thể thu hồi. Lỗi email không làm CLEAR alarm.

## 16. Thứ tự triển khai đề xuất

| Bước | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 0 | Hoàn tất nền refactor đang dở, đồng bộ tests/API/schema trong môi trường cô lập | Luồng sample → product → alarm → snapshot có test DB và không ghi nhầm legacy |
| 1 | Khóa hợp đồng trạng thái/source/run, metadata đơn vị và thống kê | UNKNOWN/stale/ERROR/TIMEOUT được kiểm thử; UI/API thống nhất |
| 2 | Auth/RBAC và khung cố định; HOME/OVERVIEW | Đăng nhập, kiểm tra quyền server, header live độc lập lịch sử |
| 3 | PRODUCTION/VISION/HISTORY và truy vết | Tổng/bảng/biểu đồ cùng scope; không giả ảnh hoặc phân loại thật |
| 4 | Events, occurrence/ACK, watchdog và run lifecycle đầy đủ | Không mất alarm qua reconnect; không ACK/CLEAR sai; crash/retry nhất quán |
| 5 | AI ASSISTANT gắn snapshot/evidence | Chờ model không đóng băng SCADA; không ghép dữ liệu khác phiên |
| 6 | Excel rồi email opt-in | Đối chiếu export; kiểm thử outbox bằng SMTP giả trước gửi thử được yêu cầu |
| 7 | Nghiệm thu mô phỏng; mới chuẩn bị PLC/VisionPro | Xác minh mapping/đơn vị/nguồn thời gian/ack thiết bị riêng |

Các phần phụ thuộc phải làm cùng nhau: alarm UI đầy đủ phụ thuộc occurrence/ACK; nút phiên mô phỏng phụ thuộc lifecycle/worker; lịch sử sản phẩm pending phụ thuộc schema. Có thể đặt menu trước nhưng hiển thị “Chưa triển khai”, không làm nút giả thành chức năng đã có.

## 17. Kịch bản nghiệm thu bắt buộc khi triển khai

1. Fresh RUN, fresh STOP và máy STOP có CRITICAL hiển thị độc lập, dễ phân biệt.
2. Sample vượt stale ngay cả khi request treo hoặc tab vừa thức dậy; số live biến thành `—`.
3. API offline, gateway im, thiết bị disconnected, không có dữ liệu và timestamp sai không bị coi là STOP/NO ALARM.
4. Alarm active rồi mất dữ liệu vẫn được giữ với quality UNKNOWN; không phát CLEARED giả.
5. ACK trước/sau CLEARED, hai Manager ACK đồng thời, request ACK lặp và lỗi tái xuất hiện tạo lifecycle đúng.
6. Phiên lịch sử đang mở không đổi header live; đổi phiên nhanh không nhận response/ảnh/AI của phiên cũ.
7. ERROR/TIMEOUT không làm UI lỗi; NG% dùng OK+NG, mẫu số 0 hiện `—`; counter không thay tổng vỉ.
8. Retry cùng frame không đếm đôi; cùng ID khác payload báo conflict; inspection retry không tăng số vỉ.
9. Crash/restart/DB outage không đánh dấu COMPLETED giả; không có hai producer chiếm cùng phiên.
10. Gateway ngừng hẳn vẫn được watchdog phát hiện; alarm không phụ thuộc phải có sample mới.
11. Observer gọi trực tiếp API ACK/config/user vẫn bị từ chối; session hết hạn và CSRF được xử lý.
12. Chuỗi HTML/script trong chat/alarm/tên phiên hiển thị như text, không thực thi.
13. Ollama chậm/timeout/busy không chặn polling; kết quả trả trễ gắn đúng snapshot và cảnh báo thay đổi.
14. Bảng phân trang không lặp/mất dòng tại cùng timestamp; bộ lọc biên thời gian thống nhất.
15. Chart không nối qua khoảng mất dữ liệu; downsample vẫn giữ đỉnh min/max; asset chạy khi mất Internet.
16. Excel summary khớp chi tiết tại cùng snapshot, ACK đến trong lúc xuất không làm các sheet lệch nhau; chuỗi công thức không thực thi.
17. Export lỗi không có file READY; người khác không đoán ID để tải trái quyền; expiry thực thi.
18. Outbox retry/cooldown/recipient policy không spam; SMTP giả kiểm tra trước, simulation không tự gửi mail.
19. Layout ở 1920×1080, 1366×768, 1280×720; bảng dài/chat dài không đẩy mất header, nav, input hoặc alarm strip.
20. Dữ liệu legacy và SIMULATION/REAL không trộn ngầm; không xuất thông số mô phỏng như số đo thiết bị thật.

Đây là tiêu chí tương lai, **chưa phải các kiểm thử đã đạt**.

## 18. Các quyết định để xác nhận trước phần triển khai liên quan

- Giữ tám mục navigation là phương án hiện tại; chỉ gộp HOME/OVERVIEW hoặc PRODUCTION/VISION sau khi giải thích và thống nhất.
- Một máy, một camera là bố cục ban đầu; schema có equipment/camera ID để không khóa đường mở rộng.
- Observer được xuất dữ liệu mình có quyền đọc là đề xuất mặc định; cần thống nhất nếu muốn chỉ Manager xuất.
- Độ phân giải màn hình vận hành, thời hạn session/retention, SMTP/người nhận, đơn vị tag và ngưỡng thiết bị thật chưa được xác minh. Các giá trị này không cản việc duyệt kiến trúc nhưng phải chốt trước triển khai chức năng tương ứng.
- Thiết kế này không chứng minh hệ thống đã sẵn sàng vận hành máy thật. Trước hết cần hoàn tất nền code đang dở, sau đó nghiệm thu mô phỏng và tích hợp thiết bị theo từng bước.

## Cập nhật triển khai Frontend 1 — 2026-09-10

Theo yêu cầu phase mới đã được người dùng xác định: chỉ Login + shell + HOME; navigation HOME/OVERVIEW/PRODUCTION/VISION/EVENTS/ALARMS/HISTORY, AI panel trong HOME. Không gộp Production/Vision; chưa trang AI riêng, chưa chart hoặc ACK UI. Nguồn dữ liệu HOME và kiểm chứng thực tế xem SCADA_FRONTEND_1.md; các API /api/v1 và chức năng tương lai trong thiết kế phía trên vẫn là đề xuất, không được coi đã triển khai.
