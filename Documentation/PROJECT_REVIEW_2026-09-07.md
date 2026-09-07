# Rà soát Blister AI System — 2026-09-07

## Kết luận và phạm vi

Làm rõ sau rà soát: người dùng xác nhận đây là giai đoạn xây dựng nền phần mềm mô phỏng. PLC thật, VisionPro và thiết bị thật sẽ tích hợp khi nền ổn định. Việc chưa có driver/camera thật là phần chưa triển khai theo kế hoạch, không phải lỗi hiện tại. Các lỗi logic đã tái hiện vẫn cần sửa ngay trên mô phỏng; kiểm thử phần cứng thuộc giai đoạn sau.

Dự án có nền mô phỏng gồm gateway, PostgreSQL, FastAPI, dashboard và Ollama. Có thể giữ các thành phần này để sửa dần. Vấn đề lớn nhất là các module chưa thống nhất ý nghĩa dữ liệu, trạng thái máy và vòng đời từng vỉ; giao diện có thể báo bình thường khi dữ liệu lỗi hoặc đã cũ.

Đã đọc code ứng dụng trong backend, gateway, core, vision, ai_agent, dashboard; đối chiếu tài liệu và schema backup. Không kiểm tra mã thư viện trong venv. Chỉ tạo báo cáo và cập nhật context; không sửa code ứng dụng, ghi DB, chạy generator hoặc kết nối PLC.

### Bằng chứng kiểm chứng
- 32 file Python: phân tích cú pháp AST thành công, không import script có tác dụng phụ.
- `node --check dashboard/dashboard.js`: thành công.
- Tái hiện hàm Python bằng cách lấy định nghĩa từ AST, dùng dữ liệu/connection giả trong RAM; không thực thi SQL.
- Tái hiện JavaScript bằng Node VM với DOM, Chart và fetch giả. Đây là kiểm chứng logic JS, không phải thử giao diện trình duyệt thực.
- HTMLParser xác nhận ID chat trùng và thẻ đóng div dư.
- Kiểm tra local: 5432, 8000, 5500 không truy cập được; 11434 mở, Ollama `/api/tags` trả HTTP 200. Chưa thử sinh câu trả lời và chưa xác nhận model cấu hình đã được cài.
- Đọc schema PostgreSQL với chế độ transaction chỉ đọc và timeout ngắn không thành công (`OperationalError`). Do đó chưa biết schema/dữ liệu sống, không kết luận DB hỏng hay bị mất. Dịch vụ không truy cập được tại thời điểm kiểm tra không tự nó là lỗi code.
- Không chạy trực tiếp `vision/test_trigger.py` hoặc `ai_agent/test_agent.py`: chúng có lệnh thực thi ở cấp module, lần lượt ghi dữ liệu hoặc gọi AI khi import.

## Các vấn đề và hướng sửa

P1: cần sửa trước khi tin dữ liệu màn hình hoặc nối thiết bị. P2: độ bền vận hành, bảo trì và trải nghiệm. Thứ tự dưới đây dựa trên tác động, không phải thứ tự file.

### R01 — P1 — Trạng thái máy bị trình bày sai
- Nguồn: `dashboard/index.html:52,120,244`; `dashboard/dashboard.js:179,197,301,359`; `backend/main.py:414,431`.
- ONLINE, Servo NORMAL, Motor RUNNING, Production ACTIVE và alarm-status NORMAL là nội dung cố định. JS không cập nhật các nhãn đó từ PLC.
- Tốc độ hiển thị là AVG toàn lịch sử; đồ thị gắn giá trị trung bình đó với thời gian trình duyệt, không phải timestamp của mẫu máy.
- Không có timestamp mẫu cuối/tuổi dữ liệu để phát hiện gateway ngừng chạy. Lỗi fetch chỉ ghi console và giữ số cũ. Khi bảng rỗng, `Math.round(null)` còn có thể hiển thị 0 như một số đo thật.
- Hướng sửa: API trạng thái riêng chứa mẫu mới nhất, timestamp, nguồn simulation/real, trạng thái kết nối và độ mới dữ liệu. Tách thống kê theo khoảng thời gian khỏi trạng thái hiện tại. Không có tín hiệu Servo/Run thì hiển thị UNKNOWN/không có dữ liệu, không suy diễn NORMAL.

### R02 — P1 — Cảnh báo nghiêm trọng bị bỏ qua
- Nguồn: `gateway/alarm_manager.py:66`, `ai_agent/rule_engine.py:103`, `dashboard/dashboard.js:441`.
- Gateway tạo CRITICAL; hai nơi nhận chỉ so với HIGH/WARNING.
- Tái hiện: PLC alarm=1, speed=1000 → rule engine trả warnings/recommendations rỗng; JS vẽ border xanh cho CRITICAL.
- Hướng sửa: một bộ mức cảnh báo thống nhất; mức lạ phải thể hiện không xác định, không rơi vào màu xanh mặc định. Mức cảnh báo quyết định bằng code, không giao cho LLM tự chọn.

### R03 — P1 — Chưa có vòng đời alarm, các màn hình dùng hai nguồn khác nhau
- Nguồn: `gateway/main.py:39`, `gateway/alarm_manager.py:24,45,90`, `backend/main.py:431,613`, `dashboard/dashboard.js:386`.
- Mỗi vòng gateway gặp điều kiện sẽ ghi thêm một alarm, không có chuyển trạng thái active/cleared. API latest chỉ lấy sự kiện cuối nên lỗi đã hết vẫn có thể xuất hiện mãi.
- Counter alarm trên dashboard đếm `machine_data.alarm <> 0`, trong khi HIGH_SPEED nằm ở alarm_history. Với FakePLC alarm luôn 0, vùng máy có thể báo NORMAL cùng lúc vùng alarm báo HIGH_SPEED.
- Tốc độ 0 cũng tạo LOW_SPEED kể cả tình huống máy chủ động dừng, vì chưa có điều kiện RUN.
- API NO_ALARM không được JS xử lý; tái hiện trường code hiển thị undefined. Vùng có tên Alarm History chỉ hiển thị một bản ghi cuối.
- Hướng sửa: phân biệt trạng thái alarm hiện hành và lịch sử raised/cleared; lưu khi chuyển trạng thái, thiết kế chống rung theo điều kiện máy. Chỉ đánh giá LOW_SPEED khi tín hiệu chạy đã xác định. Tách mức độ nghiêm trọng khỏi trạng thái kết nối.

### R04 — P1 — Chưa có chuỗi theo dõi một vỉ từ đầu tới cuối
- Nguồn: `gateway/main.py`, `gateway/plc/fake_plc.py:14`, `core/product_manager.py:4`, `vision/vision_trigger.py:7`, `backend/main.py:207`.
- Mỗi lần đọc PLC sinh mã vỉ mới dù polling không có nghĩa là có sản phẩm mới. Counter lại ngẫu nhiên 1000–5000, không cùng quan hệ với mã vỉ.
- Hai ProductManager mới đều sinh BL000001. Có thêm ProductCounter khác chưa thấy được dùng.
- Gateway chưa trigger Vision; không thấy writer tự động cho production_data. Production summary và vision summary đếm hai bảng độc lập.
- Hướng sửa: tách telemetry theo thời gian khỏi sự kiện vỉ. Khi có sự kiện sản phẩm, tạo ID bền vững và gắn run/session/batch; giữ ID xuyên suốt inspection và xác nhận phân loại. Quy định xử lý retry/trùng kết quả, timeout và kết quả đến muộn. Không đồng nhất kết quả Vision với việc cơ cấu đã phân loại thành công.

### R05 — P1 — Đường chạy Vision lỗi thiếu product_id
- Nguồn: `vision/vision_batch_generator.py:28`, `vision/vision_simulator.py:68,93`, `vision/vision_logger.py:43`.
- Simulator không trả product_id; batch và đường main của simulator đưa thẳng vào logger yêu cầu khóa đó.
- Tái hiện với connection giả: KeyError 'product_id' trước khi SQL thực thi. Nếu DB chưa kết nối được thì lỗi kết nối có thể xuất hiện trước và che lỗi này.
- Hướng sửa: quy định ID là đầu vào bắt buộc của inspection, tất cả entrypoint dùng cùng một đường xử lý. Validate đầy đủ trước khi mở connection. Simulator chỉ sinh kết quả, phần orchestration quyết định lưu dữ liệu.

### R06 — P1 — Schema phục hồi không khớp code, chưa có migration
- Nguồn: `Database_Backup/blister_ai_backup.sql:67,141`, `gateway/database/logger.py:13`, `vision/vision_logger.py:14`, `backend/main.py:68`.
- Backup thiếu machine_data.product_id và metadata Vision mà logger ghi. Restore riêng backup này không đủ để chạy các INSERT hiện tại.
- Backup chỉ thể hiện primary key; chưa thấy ràng buộc nghiệp vụ ngăn ID/kết quả trùng hoặc status sai. Đây là nhận xét về backup, chưa xác nhận schema sống.
- API SELECT * rồi ánh xạ row theo vị trí: có nguy cơ trả sai trường nếu tạo lại bảng với thứ tự cột khác. Không khẳng định đã sai khi chỉ ALTER ADD cột ở cuối.
- Hướng sửa: đọc schema sống trước; tạo migration có phiên bản, bảo toàn dữ liệu, dùng SELECT cột rõ ràng. Chốt unique/check/foreign key theo mô hình sản phẩm và lần kiểm tra; không áp unique trên telemetry.product_id một cách máy móc vì một vỉ có thể có nhiều mẫu.

### R07 — P1 — Lỗi nguồn dữ liệu có thể thành “không có alarm” hoặc làm AI lỗi
- Nguồn: `ai_agent/analytics_client.py:10`, `ai_agent/context_builder.py:15,48`, `ai_agent/agent.py:148`.
- Không có timeout HTTP. Analytics non-200 trả dict error nhưng build_context truy cập machine_status trực tiếp → KeyError đã tái hiện.
- Mất kết nối latest alarm trả status NO_ALARM → đã tái hiện bằng HTTP giả. Không kiểm tra HTTP status trước khi lấy JSON ở nhiều nơi.
- Hướng sửa: timeout hữu hạn, phân biệt unavailable/empty/stale/ok, kiểm tra schema phản hồi, trả lỗi có cấu trúc cho UI. Dữ liệu thiếu không được biến thành số 0 hoặc NORMAL.

### R08 — P1 — Chèn nội dung chat và dữ liệu vào HTML không kiểm soát
- Nguồn: `dashboard/dashboard.js:269,406,563,625`.
- Câu hỏi, câu trả lời AI, tên lỗi và nội dung alarm được đưa vào innerHTML; có thể bị diễn giải thành HTML và chèn nội dung/script qua thuộc tính sự kiện.
- Hướng sửa: tạo DOM node và textContent, dùng CSS white-space để xuống dòng. Chỉ dùng định dạng HTML khi có nhu cầu rõ và cơ chế làm sạch phù hợp. Đây là đường chèn nội dung thấy trong code; chưa thử payload trên trình duyệt thật.

### R09 — P2 — Lỗi cấu trúc và CSS chắp vá
- Nguồn: `dashboard/index.html:404,434,447`, `dashboard/style.css:133,180,589,775,1034`.
- Có 2 textarea cùng ID aiQuestion (thẻ bắt đầu dòng 407,450), 3 thẻ đóng div không có thẻ mở tương ứng (442,471,475). Hàm lấy ID luôn nhắm ô đầu, không thể phân biệt ô thứ hai.
- `.dashboard` lồng thêm `.dashboard`, `.panel` lồng thêm `.panel`, khiến min-height bên trong không nhắm chính phần tử mong muốn. Nhiều định nghĩa chat trùng và height ghi đè 0/260/180px; canvas cố định 220px, body overflow hidden làm tăng nguy cơ bị cắt ở màn hình thấp.
- Hướng sửa: giữ một chatbot, cân bằng HTML, gom mỗi nhóm selector về một nơi; grid/flex co giãn theo vùng thực tế. Kiểm tra kích thước laptop và mức zoom của người dùng. Chưa đánh giá pixel/layout bằng browser trong lượt này.

### R10 — P2 — CDN và localhost khiến “local” chưa hoạt động độc lập
- Nguồn: `dashboard/index.html:15`, `dashboard/dashboard.js:42,162,394,591`.
- Chart.js tải từ CDN không cố định version. Nếu thiếu Chart, JS lỗi ngay trước khi đăng ký cập nhật dashboard/chat. Tái hiện trong VM: ReferenceError Chart is not defined.
- URL API 127.0.0.1 gắn cố định: khi mở frontend từ một máy khác, nó trỏ về máy người xem.
- Hướng sửa: đóng gói Chart.js local có phiên bản; biểu đồ lỗi không làm mất phần giám sát. Có thể phục vụ frontend và API cùng FastAPI để dùng URL tương đối và giảm số terminal; giữ đường `/` hoặc đổi route có chủ đích để tránh phá client cũ. Chốt phạm vi local/LAN trước khi mở truy cập.

### R11 — P2 — Kết nối DB và lỗi tiến trình chưa được quản lý
- Nguồn: `backend/database.py`, `gateway/database/connection.py`, `gateway/db_connection.py`, các logger và `gateway/main.py`.
- Ba nơi định nghĩa kết nối với credential gắn trực tiếp trong code; mỗi tác vụ mở connection riêng. Không có try/finally bảo đảm đóng cursor/connection khi lỗi, rollback rõ ràng, hoặc retry có giới hạn. Gateway lỗi DB sẽ thoát vòng lặp.
- Hướng sửa: cấu hình chung từ môi trường, một lớp truy cập DB dùng lại, quản lý đóng/rollback khi lỗi. Với runtime lâu dài cần reconnect/backoff và trạng thái mất dữ liệu rõ ràng; retry ghi phải đi cùng chống trùng. Chọn pool phù hợp sau khi đo tải. Không đổi credential sống trước khi cập nhật đủ nơi dùng.

### R12 — P2 — Thống kê chưa có phạm vi hoặc ảnh chụp dữ liệu nhất quán
- Nguồn: `backend/main.py:207,290,402`.
- Tổng/OK/NG truy vấn riêng; khi dữ liệu mới tới giữa các truy vấn, số trả về có thể không khớp trong cấu hình isolation mặc định. Không có ca, lô, khoảng thời gian, nguồn dữ liệu hoặc loại kết quả chưa hoàn thành.
- Tất cả dữ liệu lịch sử bị tổng hợp lại theo polling; chi phí tăng theo bảng. Có nguy cơ đếm số lần inspection thành số vỉ nếu kiểm tra lại.
- Hướng sửa: một truy vấn tổng hợp theo cùng snapshot và bộ lọc; định nghĩa inspected/OK/NG/pending/error/sorted, phân biệt vỉ và lần kiểm tra. Thêm index theo truy vấn thực tế, chính sách lưu telemetry sau khi có số đo tải.

### R13 — P2 — AI có luồng phụ thuộc vòng và thiếu căn cứ chẩn đoán
- Nguồn: `backend/main.py:568`, `ai_agent/config.py`, `ai_agent/agent.py:43`, `ai_agent/rule_engine.py:31`.
- Backend nhận chat rồi agent gọi HTTP ngược vào chính backend để lấy dữ liệu. Không phải deadlock chắc chắn ở một request, nhưng thêm điểm lỗi, timeout và nguy cơ tranh chấp worker khi nhiều chat đồng thời.
- Context thiếu nguồn/thời gian/độ mới dữ liệu, ca/lô và tài liệu kỹ thuật. LLM trả mức độ bằng văn bản không được validate; ngưỡng NG 20% và tỷ lệ lỗi 35% chưa có căn cứ nghiệm thu trong dự án.
- Prompt/rule nói tới máy đóng gói, tạo hình/cấp thuốc, trong khi mục tiêu là kiểm tra/phân loại vỉ; cần xác định công đoạn thật trước khi đưa khuyến nghị nguyên nhân.
- Không có lịch sử hội thoại gửi model, UI không có trạng thái đang trả lời/giới hạn gửi đồng thời, API chỉ yêu cầu question là string (chưa chặn rỗng/quá dài).
- Hướng sửa: backend và agent dùng chung service lấy snapshot; rule xác định dữ kiện/mức độ, LLM diễn giải và nêu giới hạn. Có timeout/giới hạn tải, kiểm tra đầu vào, nguồn bằng chứng; chỉ thêm memory/RAG sau khi dữ liệu cơ bản đúng.

### R14 — P2 — Khả năng dựng lại và kiểm thử còn thiếu
- Chưa thấy requirements/pyproject/lockfile, Docker Compose hay migration trong cây project đã rà soát. Thư mục gốc không có `.git` tại thời điểm kiểm tra; chưa xác minh repository ở thư mục cha.
- `Database_Backup/RESTORE_GUIDE.md` chỉ có phần tạo database và code fence chưa đóng; chưa có quy trình restore/verify đầy đủ.
- Hai file tên test thực chất là script gọi dịch vụ ở cấp module; tự động collect test có thể ghi DB/gọi AI. Gateway và CLI chat cũng chạy vòng lặp ngay khi import.
- Hướng sửa: main guard, tách kiểm thử unit khỏi integration, dependency manifest kiểm chứng trên môi trường sạch, quy trình start/stop/backup/restore. Đưa code vào quản lý phiên bản và backup DB riêng; không đưa venv/credential vào Git.

## Mô hình mục tiêu đề xuất

Giữ Python + FastAPI + PostgreSQL + HTML/CSS/JS + Ollama. Chưa cần thêm n8n, vector database hoặc viết lại bằng framework khác để sửa các lỗi trên.

1. **Telemetry:** mẫu trạng thái máy có timestamp/nguồn/đơn vị/độ mới; không tự tạo một vỉ mỗi lần đọc PLC.
2. **Product event:** sự kiện phát hiện vỉ tạo ID bền vững; gắn session/batch/source.
3. **Inspection:** tham chiếu ID vỉ, có trạng thái pending/completed/error/timeout; giữ kết quả mô phỏng riêng với thật.
4. **Sorting:** lưu xác nhận cơ cấu nếu có; Vision NG không đồng nghĩa máy đã loại bỏ thành công. PLC vẫn giữ trình tự điều khiển.
5. **Alarms:** một nguồn active state và lịch sử chuyển trạng thái; dashboard và AI đọc cùng snapshot.
6. **Analytics:** thống kê cùng phạm vi thời gian/ca/lô, tách khỏi telemetry mới nhất.
7. **AI:** dùng service dữ liệu chung và luật đã cấu hình; phân tích có bằng chứng, không tự quyết định điều khiển.

Đây là mô hình logic đề xuất, chưa phải schema đã chốt hoặc code đã triển khai.

## Lộ trình sửa và điều kiện hoàn thành

| Đợt | Công việc | Điều kiện kiểm chứng |
|---|---|---|
| 0 — Chốt nền | Đọc schema sống khi DB sẵn sàng; ghi baseline, backup có kiểm tra, dependency/config và phiên bản code | Có thể xác định đúng dữ liệu/schema đang dùng; không ghi đè dữ liệu hiện có |
| 1 — Hiển thị trung thực | R01–R03, R05, R07–R09: trạng thái mới/cũ/mất kết nối, severity, alarm active/history, Vision entrypoint, HTML/chat | CRITICAL đỏ và rule nhận; DB/API/gateway mất dữ liệu hiện UNKNOWN/OFFLINE/STALE; không alarm không undefined; một ô chat, text không thành HTML |
| 2 — Đồng bộ nghiệp vụ | R04, R06, R12: ID/session, schema có migration, telemetry tách product, inspection/sorting/production nhất quán | Batch mô phỏng có total đúng định nghĩa; restart không trùng ID; retry không đếm đôi; timeout không bị coi OK; thống kê cùng phạm vi khớp |
| 3 — Độ bền chạy local | R10–R14: kết nối/retry, service chung cho AI, asset local, quy trình chạy/test/restore | Không Internet vẫn giám sát; Ollama lỗi không làm hỏng API máy; DB ngắt rồi phục hồi không ghi trùng; khôi phục thử vào DB riêng thành công |
| 4 — Thiết bị thật | Mapping được xác minh, driver PLC chỉ đọc, Vision thật và đồng bộ thời gian | So sánh giá trị với GX Works2; kiểm tra mất kết nối, kiểu/độ rộng/đơn vị; đo độ trễ/độ chính xác/năng suất trên máy |

Mỗi đợt làm theo thay đổi nhỏ với kiểm chứng; migration active/history ở đợt 1 cần dựa trên baseline schema đợt 0. Có thể sửa unit logic/HTML độc lập trong lúc chờ DB, nhưng chưa coi end-to-end hoàn tất. Sau từng đợt cập nhật PROJECT_CONTEXT.md và kết quả kiểm thử.

## Những thông tin cần chốt trước các bước phụ thuộc
- Schema/data sống khi PostgreSQL sẵn sàng; hiện tại chỉ có backup lịch sử để đối chiếu.
- Web dùng trên chính laptop hay thêm máy trong LAN.
- Sự kiện đánh dấu một vỉ, tín hiệu RUN/STOP/servo, mapping và đơn vị đo thực tế.
- Một vỉ kiểm tra mấy lần/camera; có phản hồi phân loại hay chỉ có kết quả Vision; năng suất mục tiêu và ngưỡng chất lượng.
- Không cần có đủ các thông tin phần cứng trên mới sửa được lỗi severity, HTML hay lỗi HTTP đã xác nhận.
