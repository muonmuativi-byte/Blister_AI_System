# Tiến độ sửa — các đợt 1 và 2

> Bổ sung ràng buộc simulation-first: đã cập nhật AGENTS.md, PROJECT_CONTEXT.md và mục 2.1–2.3 của SCADA_DASHBOARD_DESIGN.md về adapter/normalized contracts, độc lập PLC addresses, source/quality và supervisory control. Đã đối chiếu PLCInterface, VisionInterface, Machine/Inspection: PLC return type và quality model còn cần hoàn thiện. Chỉ cập nhật tài liệu, chưa sửa code hoặc kiểm thử thiết bị.

> Cập nhật sau refactor dở, 2026-09-07: kết quả test bên dưới là mốc lịch sử, không xác nhận phiên bản hiện tại. Backend/gateway đã chuyển một phần sang schema `blister`, nhưng dashboard/tests/migration runtime chưa đồng bộ. Xem phần trạng thái ưu tiên trong `PROJECT_CONTEXT.md`.
>
> Đã tạo `Documentation/SCADA_DASHBOARD_DESIGN.md` theo yêu cầu thiết kế Web SCADA: layout, nguồn dữ liệu/API, schema đề xuất, quyền, event/alarm/run lifecycle, Excel/email/AI và lộ trình kiểm chứng. Lần này chỉ cập nhật tài liệu; chưa triển khai các chức năng đề xuất, chưa chạy migration hoặc kiểm thử ứng dụng.

Mốc: 2026-09-07. Tham chiếu 14 nhóm R01–R14 trong PROJECT_REVIEW_2026-09-07.md.

Các mục đầu ghi kết quả đợt 1; cập nhật đợt 2 ở cuối tài liệu thay thế những nhận xét cũ về mẫu máy mới nhất.

## Hoàn thành trong code và kiểm thử cô lập

| Nhóm | Kết quả |
|---|---|
| R02 | CRITICAL không bị rule bỏ qua và không bị tô xanh; tương thích HIGH trong bản ghi cũ; mức lạ hiển thị chưa xác định |
| R05 | Simulator có ID, trigger giữ ID vỉ, logger kiểm tra dữ liệu trước mở connection; batch không còn thiếu product_id |
| R07 | HTTP timeout/status/JSON và cấu trúc dữ liệu được kiểm tra; offline là lỗi, không NO_ALARM; API AI trả mã lỗi có cấu trúc |
| R08 | Bỏ innerHTML cho dữ liệu/AI/câu hỏi; tạo DOM và textContent, giữ xuống dòng bằng CSS |

“Hoàn thành” ở đây là phạm vi code và kiểm thử cô lập, chưa phải nghiệm thu trên môi trường chạy đầy đủ.

## Sửa một phần
- R01: bỏ trạng thái máy ghi cố định, ghi rõ số liệu lịch sử, xóa số khi fetch lỗi. Chưa có endpoint trạng thái mới nhất/heartbeat/stale.
- R03: phân biệt chưa có bản ghi với lỗi đọc, đánh dấu bản ghi cuối là lịch sử. Chưa có active/cleared/chống lặp/điều kiện máy RUN.
- R04: ProductManager sinh BL + UUID thay bộ đếm làm ID, vẫn nằm trong VARCHAR(50). Chưa nối polling với sự kiện vỉ, chưa ghi sản lượng tự động hay chống ghi trùng khi retry.
- R09: bỏ chatbot trùng, thẻ div dư, selector lồng nhầm và các block chat CSS ghi đè. Chưa nghiệm thu layout ở kích thước màn hình/zoom thật; canvas vẫn có chiều cao cố định.
- R10: Chart không tải không làm dừng số liệu và chat. Chưa đóng gói Chart local, URL API vẫn localhost.
- R13: giới hạn câu hỏi, chặn gửi đồng thời trong UI, trạng thái đang phân tích, timeout Ollama, nêu phạm vi lịch sử trong prompt/rule. Chưa bỏ HTTP gọi về backend, chưa có lịch sử hội thoại/RAG, chưa validate mức độ do LLM viết ra. Không dùng kết luận LLM làm tín hiệu điều khiển.
- R06/R11/R12/R14 chưa triển khai sửa nền database/vận hành trong đợt này.

## Kiểm chứng
- 16 unittest Python trong `tests/test_regressions.py`: cú pháp; alarm CRITICAL/HIGH/mức lạ; lỗi/offline/timeout/JSON/schema; handler API; ID và batch Vision, validate trước kết nối.
- 5 test Node trong `tests/dashboard.test.cjs`: màu alarm, empty/offline, thiếu Chart, xóa số cũ, chat văn bản và khóa gửi đồng thời, HTML ID/div và selector CSS.
- Test Python mock `requests.request` và `psycopg2.connect` để chặn kết nối thật. Test Node dùng DOM/fetch giả; không phải browser thực.
- Không khởi động PLC, PostgreSQL, gateway hoặc generator thật; không ghi database. Chưa gọi model Ollama để thử câu trả lời.

Chạy từ `D:\Blister_AI_System` trong PowerShell:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/dashboard.test.cjs
node --check dashboard/dashboard.js
```

Chỉ discover trong `tests`: các file test cũ trong vision/ai_agent vẫn có tác dụng phụ khi import, cần xử lý ở R14.

## Thay đổi hành vi cần biết
- ID mô phỏng mới dạng BL + 32 ký tự UUID, không còn số thứ tự BL000001. ID đã có trong DB không bị sửa. Không suy ra sản lượng từ ID.
- `python -m vision.vision_simulator` chỉ in preview. Muốn ghi batch phải chạy rõ module batch generator (chưa chạy trong đợt sửa).
- Chat không thể lấy đủ dữ liệu sẽ trả lỗi cho người dùng thay vì gửi dữ liệu thiếu vào model.
- Dashboard vẫn hiển thị thống kê toàn lịch sử theo API cũ, đã đổi nhãn để tránh nhầm với trạng thái hiện tại.

## Bước kế tiếp
Đọc schema database đang dùng khi dịch vụ sẵn sàng, chuẩn bị migration bảo toàn dữ liệu và luồng trạng thái/alarms nhất quán. Các kiểm thử đợt 1 cần giữ lại để chống tái phát lỗi khi làm đợt 2.

## Đợt 2 — mẫu máy mới nhất và đánh giá cảnh báo theo mẫu

### Đã làm và thay đổi hành vi
1. Thêm GET `/machine-status` trong `backend/main.py`, service tại `backend/machine_status.py`. Đọc một mẫu mới nhất bằng SELECT cột rõ ràng, tách khỏi AVG lịch sử. Trả FRESH/STALE/NO_DATA/INVALID_TIMESTAMP/INVALID_DATA, timestamp, tuổi mẫu và ngưỡng 5 giây. Giữ mẫu cũ như bằng chứng nhưng không đánh giá alarm hiện tại từ mẫu đó.
2. Dashboard thêm tốc độ mẫu mới nhất, thời gian/tuổi mẫu, luật cảnh báo trên mẫu. AVG lịch sử vẫn được ghi riêng. Poll mẫu mỗi 2 giây, tự kiểm tra tuổi mỗi 0,5 giây bằng đồng hồ monotonic của trình duyệt; tính thêm thời gian request một cách bảo thủ. Quá hạn hoặc lỗi thì xóa số tốc độ hiện tại. Đồ thị tốc độ lấy timestamp/giá trị mẫu, không vẽ lại cùng ID/timestamp mỗi lần polling.
3. Chuyển `check_alarm` sang `core/alarms.py` để gateway và backend dùng chung luật. LOW_SPEED chỉ khi `running is True`; máy dừng hoặc thiếu RUN không bị coi là thấp tốc. HIGH_SPEED/PLC_ALARM vẫn đánh giá từ mẫu mới nhất. Ngưỡng tốc độ là ngưỡng mô phỏng, chưa nghiệm thu với máy thật.
4. AI context thêm current_machine từ endpoint mới, phân biệt với machine_status/vision_status thống kê và latest_alarm lịch sử. Rule đánh dấu mẫu cũ/không hợp lệ và nhận diện alarm của mẫu mới. Không suy diễn FRESH thành PLC kết nối hay máy an toàn; chưa có kiểm tra độ mới lần nữa sau khi LLM trả lời lâu.
5. Backend DB đặt connect timeout 3 giây, statement timeout 5 giây. Service mới luôn đóng cursor/connection cả khi query lỗi; endpoint trả 503 có mã lỗi khi PostgreSQL báo lỗi. Chưa refactor toàn bộ logger/endpoint cũ.
6. Ghi yêu cầu người dùng về giải thích từng đợt sửa vào AGENTS.md.

### Kiểm chứng
- Đọc schema sống bằng transaction read-only, connect/statement timeout 3 giây: chưa kết nối được (`OperationalError`). Không khởi động hoặc phục hồi DB, không chạy migration, không ghi dữ liệu.
- **27 test Python + 8 test JavaScript đạt**, gồm 21 test cũ và 14 test mới. Kiểm tra cú pháp Python/JS đạt.
- Test mới: mẫu rỗng/cũ/mốc 5 giây/thời gian âm, số liệu sai, LOW_SPEED có RUN, trả 503 và đóng kết nối, AI phân biệt hiện tại/lịch sử, UI hết hạn khi chưa có request mới và phục hồi sau lỗi.
- SQL mới được kiểm tra bằng mock về query/tham số/kết quả/cleanup. Chưa thực thi SQL trên PostgreSQL thật; chưa thử UI trong browser thực hoặc sinh câu trả lời bằng Ollama.

### Giới hạn và phần tiếp theo
- Chưa hoàn tất toàn bộ R01/R03: đây là độ mới của mẫu DB và cảnh báo suy ra từ mẫu, không phải heartbeat/kết nối PLC hoặc vòng đời alarm persisted.
- Bảng legacy theo backup dùng timestamp không có timezone; SQL diễn giải theo TimeZone của session PostgreSQL. Cần xác minh timezone/schema sống trước khi chạy thực tế; bản ghi từng tạo ở timezone khác có thể bị hiểu sai. Timestamp tương lai bị trả INVALID_TIMESTAMP.
- Bảng chưa lưu source/RUN/servo; API trả UNKNOWN/null. Không gắn nhãn SIMULATION cho dữ liệu lịch sử chưa có chứng cứ nguồn. Đây là trường cần bổ sung qua migration ở bước sau.
- Chưa sửa việc gateway ghi alarm lặp, chưa lưu raised/cleared, chưa nối telemetry → sự kiện vỉ → Vision → sản lượng.
- AI hiện gọi thêm `/machine-status`; backend và AI cần được cập nhật cùng phiên bản. Các API cũ được giữ nguyên. Không tự đổi schema để ép code chạy khi chưa đọc được DB.
- Bước sau: khôi phục khả năng truy cập môi trường PostgreSQL, đối chiếu schema/timezone/backup bằng thao tác đọc; sau đó thiết kế và kiểm thử migration cùng vòng đời alarm. Có thể tiếp tục xử lý cấu hình/entrypoint/test độc lập trong lúc DB chưa sẵn sàng.


## Thiết lập Git baseline trước SCADA
- Khởi tạo Git và bổ sung ignore cho môi trường, secret, cache, runtime, backup dữ liệu; source, Documentation, migrations và tests vẫn được theo dõi khi stage.
- Người dùng cho phép baseline sau rà staged; giữ .env local ngoài Git. Không sửa source/dependency hoặc chạy migration/ghi database. Git log là căn cứ xác nhận commit đã hoàn tất; baseline không đồng nghĩa các lỗi refactor đã được sửa.
