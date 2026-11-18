import os
import sys
import base64
import subprocess
from pathlib import Path

ROOT = Path('d:/Blister_AI_System')

# Read icon base64
icon_path = ROOT / 'assets' / 'app_icon.png'
icon_b64 = ""
if icon_path.exists():
    icon_b64 = base64.b64encode(icon_path.read_bytes()).decode('utf-8')

html_content = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG DỰ ÁN HỆ THỐNG PHÂN LOẠI VỈ THUỐC HIGHSPEED</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 14mm 14mm;
    @bottom-right {{
      content: counter(page) "/" counter(pages);
      font-size: 9pt;
      color: #718096;
    }}
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: #1a202c;
    line-height: 1.5;
    font-size: 10pt;
    margin: 0;
    padding: 0;
  }}
  
  /* Header styling */
  .header-box {{
    display: flex;
    align-items: center;
    border-bottom: 2.5px solid #075b9e;
    padding-bottom: 12px;
    margin-bottom: 18px;
  }}
  .header-logo {{
    width: 68px;
    height: 68px;
    margin-right: 18px;
    flex-shrink: 0;
    border-radius: 12px;
  }}
  .header-text {{
    flex-grow: 1;
  }}
  .header-title {{
    font-size: 15.5pt;
    font-weight: 800;
    color: #075b9e;
    text-transform: uppercase;
    margin: 0 0 4px 0;
    letter-spacing: -0.3px;
  }}
  .header-subtitle {{
    font-size: 9.5pt;
    font-weight: 600;
    color: #2b6cb0;
    margin: 0 0 3px 0;
  }}
  .header-meta {{
    font-size: 8.5pt;
    color: #4a5568;
    margin: 0;
  }}

  /* Headings */
  h1, h2, h3 {{
    color: #0d3880;
    margin-top: 14px;
    margin-bottom: 6px;
    font-weight: 700;
    page-break-after: avoid;
  }}
  h2 {{
    font-size: 12pt;
    border-left: 4px solid #0878c5;
    padding-left: 8px;
    background: #f0f7fd;
    padding-top: 4px;
    padding-bottom: 4px;
    margin-top: 18px;
  }}
  h3 {{
    font-size: 10.5pt;
    color: #1a365d;
    margin-top: 10px;
  }}

  p, ul, ol {{
    margin: 4px 0 8px 0;
  }}
  ul, ol {{
    padding-left: 20px;
  }}
  li {{
    margin-bottom: 3px;
  }}

  /* Code block */
  code {{
    font-family: Consolas, "Courier New", monospace;
    background-color: #edf2f7;
    color: #c53030;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 9pt;
  }}
  pre {{
    font-family: Consolas, "Courier New", monospace;
    background: #1a202c;
    color: #edf2f7;
    padding: 10px 14px;
    border-radius: 6px;
    font-size: 8.8pt;
    overflow-x: auto;
    margin: 6px 0 10px 0;
    line-height: 1.4;
    page-break-inside: avoid;
  }}
  pre code {{
    background: transparent;
    color: #edf2f7;
    padding: 0;
  }}

  /* Callout boxes */
  .callout {{
    padding: 10px 14px;
    border-radius: 6px;
    margin: 8px 0 12px 0;
    font-size: 9.3pt;
    page-break-inside: avoid;
  }}
  .callout-info {{
    background: #ebf8ff;
    border-left: 4px solid #3182ce;
    color: #2b6cb0;
  }}
  .callout-success {{
    background: #f0fff4;
    border-left: 4px solid #38a169;
    color: #276749;
  }}
  .callout-warning {{
    background: #fffaf0;
    border-left: 4px solid #dd6b20;
    color: #c05621;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 9pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e0;
    padding: 6px 9px;
    text-align: left;
  }}
  th {{
    background-color: #e2e8f0;
    color: #2d3748;
    font-weight: 700;
  }}
  tr:nth-child(even) {{
    background-color: #f7fafc;
  }}

  /* Badges */
  .badge {{
    display: inline-block;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 8pt;
    font-weight: bold;
    color: #fff;
  }}
  .badge-blue {{ background: #2b6cb0; }}
  .badge-green {{ background: #38a169; }}
  .badge-orange {{ background: #dd6b20; }}

  /* Page break helpers */
  .page-break {{
    page-break-before: always;
  }}
  .no-break {{
    page-break-inside: avoid;
  }}
</style>
</head>
<body>

  <!-- HEADER -->
  <div class="header-box">
    {'<img src="data:image/png;base64,' + icon_b64 + '" class="header-logo" alt="Logo"/>' if icon_b64 else ''}
    <div class="header-text">
      <div class="header-title">HƯỚNG DẪN CÀI ĐẶT & SỬ DỤNG DỰ ÁN</div>
      <div class="header-subtitle">HỆ THỐNG PHÂN LOẠI VỈ THUỐC HIGHSPEED (MACHINE VISION & ROBOT DESCARTES - PLC MITSUBISHI)</div>
      <div class="header-meta">
        <strong>Tác giả:</strong> Nguyễn Văn Hiếu (22142015) & Trần Nguyễn Tiến Thành (22142044) • <strong>HCMUTE</strong> • Phiên bản 2.0 (11/2026)
      </div>
    </div>
  </div>

  <div class="callout callout-info">
    <strong>Mục đích tài liệu:</strong> Hướng dẫn chi tiết từng bước để sinh viên trong nhóm, giảng viên hoặc kỹ thuật viên có thể tải mã nguồn từ GitHub hoặc sao chép qua USB để mở, cấu hình và vận hành hoàn chỉnh hệ thống Blister AI System trên máy tính mới một cách nhanh chóng, chính xác 100%.
  </div>

  <h2>1. TỔNG QUAN HỆ THỐNG & CẤU TRÚC PHẦN CỨNG</h2>
  <p>Hệ thống là giải pháp tích hợp hoàn chỉnh giữa <strong>Tự động hóa công nghiệp (OT)</strong> và <strong>Công nghệ thông tin / Trí tuệ nhân tạo (IT/AI)</strong>:</p>
  <ul>
    <li><strong>Bộ điều khiển trung tâm:</strong> PLC Mitsubishi MELSEC-Q CPU Q04UDEH kết nối Ethernet MC Protocol UDP (192.168.0.10:5040). Quản lý chu trình an toàn (Safety, E-Stop, Interlock).</li>
    <li><strong>Điều khiển chuyển động (Motion):</strong> Module vị trí QD75MH4 truyền thông quang SSCNET III điều khiển Servo MR-J4-B. Encoder băng tải hồi tiếp vị trí thực tế vào thanh ghi PLC D400-D401.</li>
    <li><strong>Cơ cấu gắp động (Fly-Pick):</strong> Robot Descartes 3 trục XYZ đón đầu vỉ lỗi tại Point 5 đồng tốc với băng tải, kích hoạt giác hút van điện từ Y0.</li>
    <li><strong>Thị giác máy (Machine Vision):</strong> Camera công nghiệp Basler GigE acA1920-40uc (31.8 FPS) kết hợp mô hình AI YOLOv26 kiểm tra vỉ 10 viên (Box 0: Đạt trôi thẳng; Box 1: Thiếu viên; Box 2: Sai mẫu; Box 3: Bể/Rỗng).</li>
    <li><strong>Giám sát & Điều khiển (Web SCADA):</strong> Dashboard Web SCADA HTML5/FastAPI tích hợp Trợ lý kỹ thuật AI Assistant Hybrid (Google Gemini Cloud + Ollama Offline).</li>
  </ul>

  <h2>2. PHƯƠNG ÁN 1: MỞ VÀ CHẠY DỰ ÁN QUA GITHUB (DÀNH CHO BẠN TRONG NHÓM)</h2>
  
  <h3>Bước 1: Kéo mã nguồn từ GitHub về máy tính</h3>
  <p>Mở <strong>PowerShell</strong> hoặc <strong>Command Prompt</strong> trên máy tính mới và chạy lệnh clone vào thư mục chuẩn <code>D:\Blister_AI_System</code>:</p>
  <pre><code>git clone https://github.com/muonmuativi-byte/Blister_AI_System.git D:\Blister_AI_System
cd D:\Blister_AI_System</code></pre>

  <div class="callout callout-warning">
    <strong>Lưu ý quan trọng về các file không có trên Git:</strong><br/>
    Vì lý do bảo mật và tránh quá tải dung lượng, file <code>.gitignore</code> đã loại trừ file mật khẩu và các thư mục nặng. Bạn cần chép thêm <strong>3 thành phần bắt buộc</strong> sau từ máy của bạn mình sang:
    <ol>
      <li><strong>File <code>.env</code>:</strong> Chép dán vào <code>D:\Blister_AI_System\.env</code> (Chứa khóa Google Gemini API miễn phí và cấu hình kết nối).</li>
      <li><strong>File mô hình AI <code>best.pt</code>:</strong> Chép dán vào <code>D:\Blister_AI_System\models\best.pt</code> (Mô hình YOLOv26 kiểm tra 10 viên).</li>
      <li><strong>Thư mục môi trường AI <code>yolo_basler_env</code>:</strong> Chép dán vào <code>D:\Blister_AI_System\yolo_basler_env</code> (Chứa sẵn PyTorch GPU/CPU, Ultralytics, Pypylon, OpenCV dung lượng ~5.7 GB để không phải tải lại từ mạng).</li>
    </ol>
  </div>

  <h3>Bước 2: Cài đặt môi trường Backend SCADA</h3>
  <p>Cài đặt Python 3.10 hoặc 3.14 (tích chọn <em>Add python.exe to PATH</em> khi cài). Sau đó khởi tạo môi trường ảo cho Backend:</p>
  <pre><code>python -m venv venv
.\venv\Scripts\pip install -r requirements.txt</code></pre>

  <h3>Bước 3: Khởi tạo Cơ sở dữ liệu PostgreSQL (Docker)</h3>
  <p>Cài đặt <strong>Docker Desktop</strong> trên máy mới và bật lên. Sau đó chạy lệnh tạo container database chuẩn:</p>
  <pre><code>docker run -d --name blister-postgres -p 5432:5432 -e POSTGRES_USER=admin -e POSTGRES_PASSWORD=123456 -e POSTGRES_DB=blister_ai --restart always postgres</code></pre>
  <p>Khởi tạo cấu trúc bảng dữ liệu và quyền truy cập SCADA:</p>
  <pre><code>.\venv\Scripts\python.exe -m database.manage init</code></pre>

  <h3>Bước 4: Khởi động hệ thống</h3>
  <p>Click đúp vào file <code>CHAY_HE_THONG.bat</code> trong thư mục gốc để mở giao diện <strong>BLISTER AI SYSTEM</strong>.</p>

  <div class="page-break"></div>

  <h2>3. PHƯƠNG ÁN 2: CHÉP TRỌN GÓI QUA USB / Ổ CỨNG NGOÀI (NHANH NHẤT — 1 CÚ CLICK)</h2>
  <p>Đây là phương án tối ưu nhất khi đi báo cáo, bảo vệ đồ án hoặc cài đặt cho máy tính thực hành tại xưởng:</p>
  
  <h3>Các bước thực hiện siêu tốc:</h3>
  <ol>
    <li>Cắm USB và copy trọn vẹn thư mục <code>Blister_AI_System</code> dán vào máy mới (ví dụ tại <code>C:\Blister_AI_System</code> hoặc <code>D:\Blister_AI_System</code>).</li>
    <li>Cài đặt <strong>Docker Desktop</strong> (và phần mềm <strong>Basler Pylon</strong> nếu cắm Camera thật).</li>
    <li>Mở thư mục <code>scripts\</code>, click đúp chuột chạy file tự động:
      <pre><code>D:\Blister_AI_System\scripts\setup_new_machine.bat</code></pre>
    </li>
  </ol>
  
  <div class="callout callout-success">
    <strong>Script <code>setup_new_machine.bat</code> tự động xử lý mọi thứ:</strong><br/>
    ✓ <strong>Tự động gán ổ đĩa ảo <code>D:</code></strong> (bằng lệnh <code>subst D:</code>) nếu máy tính mới chỉ có ổ C. Không cần phân vùng ổ cứng, giữ nguyên 100% đường dẫn chuẩn của dự án.<br/>
    ✓ <strong>Tự động khởi tạo Database Docker</strong> <code>blister-postgres</code> và chạy migration các bảng SCADA.<br/>
    ✓ <strong>Tự động tạo biểu tượng Desktop</strong> <code>BLISTER AI SYSTEM</code> có logo vỉ thuốc xanh đẹp mắt ngoài màn hình chính.
  </div>

  <h2>4. HƯỚNG DẪN VẬN HÀNH 3 CHẾ ĐỘ (OPERATING MODES)</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 22%;">Chế độ (Mode)</th>
        <th style="width: 38%;">Mục đích & Điều kiện</th>
        <th style="width: 40%;">Thao tác khởi động</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>LOCAL_OFFLINE</strong><br/><span class="badge badge-green">Mô phỏng Demo</span></td>
        <td>Dùng khi <strong>thuyết trình, báo cáo, chấm điểm</strong> mà không có PLC thật hay Camera thật. Hệ thống phát lại dữ liệu thực tế, giám sát SCADA và hỏi đáp AI Chatbot tiếng Việt.</td>
        <td>1. Mở Launcher.<br/>2. Chọn Mode: <code>LOCAL_OFFLINE</code>.<br/>3. Bấm <strong>START SYSTEM</strong>.<br/>4. Bấm <strong>Open Web SCADA</strong>.</td>
      </tr>
      <tr>
        <td><strong>LOCAL_REAL</strong><br/><span class="badge badge-blue">Chạy xưởng thật</span></td>
        <td>Dùng khi <strong>kết nối phần cứng thật</strong> tại phòng Lab (PLC Mitsubishi Q04UDEH + Camera Basler GigE + Băng tải + Robot Fly-Pick).</td>
        <td>1. Cắm cáp mạng vào Switch PLC.<br/>2. Đặt IP card mạng: <code>192.168.0.20</code>.<br/>3. Tích chọn xác nhận camera.<br/>4. Chọn Mode: <code>LOCAL_REAL</code>.<br/>5. Bấm <strong>START SYSTEM</strong>.</td>
      </tr>
      <tr>
        <td><strong>REMOTE_REAL</strong><br/><span class="badge badge-orange">Truy cập từ xa</span></td>
        <td>Dùng khi muốn <strong>chia sẻ link Web SCADA qua Internet</strong> để giáo viên hoặc người quản lý theo dõi từ xa trên điện thoại / máy tính khác mọi lúc mọi nơi.</td>
        <td>1. Bật Docker Desktop.<br/>2. Chọn Mode: <code>REMOTE_REAL</code>.<br/>3. Bấm <strong>START SYSTEM</strong>.<br/>4. Đợi 5s nhận link Cloudflare.<br/>5. Bấm nút <strong>Sao chép Link</strong> để gửi qua Zalo/Facebook hoặc mở trên điện thoại.</td>
      </tr>
    </tbody>
  </table>

  <h2>5. HƯỚNG DẪN CẤU HÌNH IP MẠNG CÔNG NGHIỆP NỐI PLC (KHI CHẠY THẬT)</h2>
  <p>Khi cắm cáp LAN nối từ card mạng máy tính vào Switch công nghiệp phòng Lab:</p>
  <ul>
    <li>Vào <strong>Control Panel</strong> &rarr; <strong>Network and Sharing Center</strong> &rarr; <strong>Change adapter settings</strong>.</li>
    <li>Click chuột phải vào card mạng Ethernet &rarr; Chọn <strong>Properties</strong> &rarr; Chọn <strong>Internet Protocol Version 4 (TCP/IPv4)</strong>.</li>
    <li>Thiết lập IP tĩnh như sau:
      <ul>
        <li><strong>IP address:</strong> <code>192.168.0.20</code></li>
        <li><strong>Subnet mask:</strong> <code>255.255.255.0</code></li>
        <li><strong>Default gateway:</strong> (Để trống)</li>
      </ul>
    </li>
    <li>Kiểm tra thông tuyến bằng lệnh: <code>ping 192.168.0.10</code> (Nếu nhận phản hồi <em>Reply from 192.168.0.10</em> là thành công 100%).</li>
  </ul>

  <div class="page-break"></div>

  <h2>6. HƯỚNG DẪN THAO TÁC CÁC CHỨC NĂNG CHÍNH TRÊN WEB SCADA</h2>
  <ul>
    <li><strong>Đăng nhập hệ thống:</strong> Truy cập <code>http://127.0.0.1:8000/dashboard/</code> (hoặc link Cloudflare). Đăng nhập bằng tài khoản Quản lý:
      <ul>
        <li>Tài khoản: <code>nguyenvanhieu</code> hoặc <code>trannguyentienthanh</code></li>
        <li>Mật khẩu: <code>123456</code> (Quyền Quản lý MANAGER cấp cao).</li>
      </ul>
    </li>
    <li><strong>Điều khiển Auto:</strong> Tại khung <em>AUTO SYSTEM CONTROL 03</em> ở trang HOME:
      <ul>
        <li>Bấm nút <strong>BẬT AUTO</strong>: Kích hoạt bit PLC M500, băng tải và cụm Fly-Pick bắt đầu tự động vận hành.</li>
        <li>Bấm nút <strong>DỪNG AUTO</strong>: Kích hoạt bit PLC M501, dừng an toàn toàn bộ dây chuyền.</li>
        <li>Bấm nút <strong>RESET TRACK ID</strong>: Đặt lại toàn bộ mã nhận diện vỉ thuốc bắt đầu lại từ mã <code>T00001</code> và xóa dữ liệu hàng đợi cũ.</li>
      </ul>
    </li>
    <li><strong>Giám sát thị giác máy (Trang VISION):</strong> Quan sát trực tiếp luồng camera Basler công nghiệp, thông số FPS thời gian thực (~31.8 FPS), độ trễ suy luận AI (~14 ms) và chi tiết từng túi thuốc (Đủ, Trống, Sai mẫu).</li>
    <li><strong>Lịch sử & Phân tích số liệu (Trang HISTORY):</strong> Xem bảng chi tiết 500 vỉ thuốc gần nhất và 2 biểu đồ học thuật chuyên sâu:
      <ul>
        <li><em>Biểu đồ phân bố 4 hướng phân loại:</em> Thống kê trực quan số lượng và tỷ lệ % vỉ vào Box 0, Box 1, Box 2, Box 3.</li>
        <li><em>Biểu đồ độ trễ suy luận AI:</em> Thể hiện khả năng đáp ứng chuẩn thời gian thực Hard Real-time dưới ngưỡng giới hạn 33.3 ms.</li>
      </ul>
    </li>
    <li><strong>Trợ lý kỹ thuật AI Assistant:</strong> Cửa sổ hội thoại trực tiếp ở góc phải trang HOME. Am hiểu sâu sắc toàn bộ kiến thức đồ án (tốc độ chuẩn 2000 mm/min, giới hạn 3500 mm/min, chu kỳ Z 1.37s-1.51s, van hút Y0, Point 5 đón đầu Fly-Pick).
      <ul>
        <li>Khi có mạng Internet: Tự động dùng siêu trí tuệ <strong>Google Gemini Flash Lite</strong> phản hồi siêu tốc.</li>
        <li>Khi mất mạng Wifi: Tự động chuyển đổi mượt mà sang mô hình cục bộ <strong>Ollama (qwen2.5:1.5b)</strong>.</li>
      </ul>
    </li>
  </ul>

  <h2>7. BẢNG XỬ LÝ SỰ CỐ NHANH (TROUBLESHOOTING)</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 25%;">Hiện tượng</th>
        <th style="width: 35%;">Nguyên nhân</th>
        <th style="width: 40%;">Cách khắc phục</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Báo lỗi Database (PostgreSQL DOWN)</strong></td>
        <td>Chưa khởi động Docker Desktop hoặc container chưa chạy.</td>
        <td>Bật ứng dụng <strong>Docker Desktop</strong> ngoài màn hình, sau đó bấm lại nút <em>START SYSTEM</em> trên Launcher.</td>
      </tr>
      <tr>
        <td><strong>PLC Connection: MẤT KẾT NỐI</strong></td>
        <td>Cáp mạng lỏng hoặc card mạng máy tính chưa đặt IP <code>192.168.0.20</code>.</td>
        <td>Cắm chặt cáp LAN vào Switch PLC và đặt lại IP tĩnh card mạng theo hướng dẫn ở Mục 5.</td>
      </tr>
      <tr>
        <td><strong>Camera Basler không stream ảnh</strong></td>
        <td>Một phần mềm khác (như Pylon Viewer) đang giữ camera.</td>
        <td>Tắt hoàn toàn phần mềm Pylon Viewer trước khi bấm <em>START SYSTEM</em> hoặc <em>Mở Camera GUI</em>.</td>
      </tr>
      <tr>
        <td><strong>Màn hình Launcher bị mất chữ ở chân bảng</strong></td>
        <td>Màn hình có độ phóng đại DPI Scaling cao (125% - 150%).</td>
        <td>Dùng con lăn chuột cuộn xuống hoặc kéo thanh trượt dọc bên phải màn hình Launcher.</td>
      </tr>
    </tbody>
  </table>

  <div style="margin-top: 25px; padding-top: 10px; border-top: 1px solid #cbd5e0; text-align: center; font-size: 8.5pt; color: #718096;">
    ĐỒ ÁN TỐT NGHIỆP: THIẾT KẾ VÀ ĐIỀU KHIỂN HỆ THỐNG PHÂN LOẠI VỈ THUỐC TỐC ĐỘ CAO (MACHINE VISION & ROBOT DESCARTES - PLC MITSUBISHI)<br/>
    Khoa Cơ khí Chế tạo máy / Bộ môn Cơ điện tử — Trường Đại học Sư phạm Kỹ thuật TP. Hồ Chí Minh (HCMUTE)
  </div>

</body>
</html>
"""

# Write HTML file
temp_html = ROOT / 'scripts' / 'guide_temp.html'
temp_html.write_text(html_content, encoding='utf-8')

# Output PDF path
pdf_path = ROOT / 'HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG DỰ ÁN HỆ THỐNG PHÂN LOẠI VỈ THUỐC HIGHSPEED.pdf'

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
cmd = [
    chrome_path,
    '--headless',
    '--disable-gpu',
    '--no-pdf-header-footer',
    f'--print-to-pdf={pdf_path}',
    str(temp_html)
]

print('Generating PDF via Chrome Headless...')
res = subprocess.run(cmd, capture_output=True, text=True)
if pdf_path.exists() and pdf_path.stat().st_size > 1000:
    print(f'PDF created successfully! Size: {pdf_path.stat().st_size} bytes')
    print(f'Saved at: {pdf_path}')
else:
    print('Error generating PDF:', res.stderr)

# Clean up temporary html
if temp_html.exists():
    temp_html.unlink()
